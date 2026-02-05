# app/saga/sagas/create_reservation_saga.py
"""
CreateReservationSaga - Saga implementation for reservation creation
Handles room validation, pricing, booking, and confirmation with full compensation support
"""

import logging
from typing import Dict, Any, List
from ..core.saga_orchestrator import SagaDefinition
from ..compensations.reservation_compensations import (
    ReleaseRoomHoldCompensation,
    CancelBookingCompensation,
    RefundPaymentCompensation,
    SendCancellationNotificationCompensation
)
from ..compensations.base_compensation import NoOpCompensation
from services.base.service_registry import get_pricing_service

logger = logging.getLogger(__name__)

class ERPStubAdapter:
    """Stub ERP adapter for saga compatibility"""
    async def search_available_rooms(self, *args, **kwargs):
        return []
    async def create_hotel_reservation(self, *args, **kwargs):
        return {"success": False, "message": "ERP integration removed"}
    async def update(self, *args, **kwargs):
        return {"success": False, "message": "ERP integration removed"}
    async def read(self, *args, **kwargs):
        return None


class CreateReservationSaga(SagaDefinition):
    """Saga for creating hotel reservations with full compensation support"""
    
    def __init__(self, erp_adapter=None, pricing_service=None, notification_service=None, payment_service=None):
        super().__init__("create_reservation")
        self.erp_adapter = erp_adapter or ERPStubAdapter()
        self.pricing_service = pricing_service
        self.notification_service = notification_service
        self.payment_service = payment_service
        self.timeout_seconds = 300  # 5 minutes
    
    def get_steps(self) -> List[Dict[str, Any]]:
        """Get all steps for reservation creation"""
        return [
            {
                "name": "validate_availability",
                "execute": self._validate_availability,
                "required": True,
                "timeout_seconds": 30
            },
            {
                "name": "hold_room",
                "execute": self._hold_room,
                "required": True,
                "timeout_seconds": 30,
                "depends_on": ["validate_availability"]
            },
            {
                "name": "calculate_pricing",
                "execute": self._calculate_pricing,
                "required": True,
                "timeout_seconds": 20,
                "depends_on": ["validate_availability"]
            },
            {
                "name": "create_booking",
                "execute": self._create_booking,
                "required": True,
                "timeout_seconds": 45,
                "depends_on": ["hold_room", "calculate_pricing"]
            },
            {
                "name": "process_payment",
                "execute": self._process_payment,
                "required": False,  # Optional step
                "timeout_seconds": 60,
                "depends_on": ["create_booking"]
            },
            {
                "name": "confirm_reservation",
                "execute": self._confirm_reservation,
                "required": True,
                "timeout_seconds": 30,
                "depends_on": ["create_booking"]
            },
            {
                "name": "send_confirmation_notification",
                "execute": self._send_confirmation_notification,
                "required": False,  # Optional step
                "timeout_seconds": 30,
                "depends_on": ["confirm_reservation"]
            }
        ]
    
    def get_compensation_actions(self) -> Dict[str, str]:
        """Get compensation actions for each step"""
        return {
            "hold_room": "release_room_hold",
            "create_booking": "cancel_booking",
            "process_payment": "refund_payment",
            "confirm_reservation": "cancel_booking",
            "send_confirmation_notification": "send_cancellation_notification",
            "validate_availability": "noop_compensation",
            "calculate_pricing": "noop_compensation"
        }
    
    # Step execution methods
    
    async def _validate_availability(self, step_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate room availability for requested dates"""
        try:
            initial_data = step_data["initial_data"]
            checkin_date = initial_data["checkin_date"]
            checkout_date = initial_data["checkout_date"]
            room_type = initial_data["room_type"]
            occupancy = initial_data.get("adults", 2) + initial_data.get("children", 0)
            
            logger.info(f"Validating availability for {room_type} from {checkin_date} to {checkout_date}")
            
            # Search for available rooms
            available_rooms = await self.erp_adapter.search_available_rooms(
                checkin_date=checkin_date,
                checkout_date=checkout_date,
                room_type=room_type,
                limit=5
            )
            
            if not available_rooms:
                raise ValueError(f"No {room_type} rooms available for selected dates")
            
            # Validate occupancy against room capacity
            suitable_rooms = []
            for room in available_rooms:
                room_capacity = self._get_room_capacity(room.get("room_type", room_type))
                if occupancy <= room_capacity:
                    suitable_rooms.append(room)
            
            if not suitable_rooms:
                raise ValueError(f"Available rooms cannot accommodate {occupancy} guests")
            
            logger.info(f"Found {len(suitable_rooms)} suitable rooms for {occupancy} guests")
            
            return {
                "success": True,
                "available_rooms": suitable_rooms[:3],  # Return top 3 options
                "validation_timestamp": step_data["saga_state"].updated_at.isoformat(),
                "validation_result": "available"
            }
            
        except Exception as e:
            logger.error(f"Availability validation failed: {str(e)}")
            raise
    
    async def _hold_room(self, step_data: Dict[str, Any]) -> Dict[str, Any]:
        """Hold a room for the reservation"""
        try:
            saga_state = step_data["saga_state"]
            initial_data = step_data["initial_data"]
            
            # Get preferred room from validation step
            available_rooms = saga_state.context.get("available_rooms", [])
            if not available_rooms:
                raise ValueError("No available rooms from validation step")
            
            # Select first available room (could implement room selection logic)
            selected_room = available_rooms[0]
            room_id = selected_room.get("name") or selected_room.get("room_number")
            
            if not room_id:
                raise ValueError("No valid room ID found")
            
            # Hold the room (update status to reserved/on-hold)
            hold_result = await self.erp_adapter.update(
                "Hotel Room",
                room_id,
                {
                    "status": "reserved",
                    "hold_placed_at": saga_state.updated_at.isoformat(),
                    "hold_transaction_id": saga_state.transaction_id,
                    "reservation_data": initial_data
                }
            )
            
            logger.info(f"Room held: {room_id} for transaction {saga_state.transaction_id}")
            
            return {
                "success": True,
                "room_id": room_id,
                "room_details": selected_room,
                "hold_timestamp": saga_state.updated_at.isoformat(),
                "hold_transaction_id": saga_state.transaction_id
            }
            
        except Exception as e:
            logger.error(f"Room hold failed: {str(e)}")
            raise
    
    async def _calculate_pricing(self, step_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate pricing for the reservation"""
        try:
            initial_data = step_data["initial_data"]
            saga_state = step_data["saga_state"]
            
            room_id = saga_state.context.get("room_id")
            if not room_id:
                raise ValueError("No room ID available for pricing calculation")
            
            # Get room type from held room
            room_details = await self.erp_adapter.read("Hotel Room", room_id)
            room_type = room_details.get("room_type")
            
            # Use enhanced pricing service
            pricing_service = self.pricing_service or await get_pricing_service()
            
            pricing_result = await pricing_service.calculate_room_price(
                room_type=room_type,
                checkin_date=initial_data["checkin_date"],
                checkout_date=initial_data["checkout_date"],
                occupancy=initial_data.get("adults", 2) + initial_data.get("children", 0),
                promotional_code=initial_data.get("promotional_code")
            )
            
            logger.info(f"Pricing calculated: {pricing_result['total_amount']} {pricing_result['currency']}")
            
            return {
                "success": True,
                "pricing": pricing_result,
                "room_id": room_id,
                "room_type": room_type,
                "calculated_at": step_data["saga_state"].updated_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Pricing calculation failed: {str(e)}")
            raise
    
    async def _create_booking(self, step_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create the booking in ERP"""
        try:
            initial_data = step_data["initial_data"]
            saga_state = step_data["saga_state"]
            
            # Get room and pricing info from context
            room_id = saga_state.context.get("room_id")
            pricing_result = saga_state.context.get("pricing", {})
            
            if not room_id or not pricing_result:
                raise ValueError("Missing room or pricing information for booking creation")
            
            # Prepare booking data for ERP
            booking_data = {
                "guest_name": initial_data["guest_name"],
                "guest_email": initial_data.get("guest_email"),
                "guest_phone": initial_data.get("guest_phone"),
                "room_type": pricing_result.get("room_type"),
                "checkin_date": initial_data["checkin_date"],
                "checkout_date": initial_data["checkout_date"],
                "adults": initial_data.get("adults", 2),
                "children": initial_data.get("children", 0),
                "special_requests": initial_data.get("special_requests"),
                "total_amount": pricing_result.get("total_amount"),
                "currency": pricing_result.get("currency"),
                "rate_per_night": pricing_result.get("average_rate"),
                "room": room_id,
                "status": "confirmed",
                "created_via": "saga_workflow",
                "saga_transaction_id": saga_state.transaction_id
            }
            
            # Create booking in ERP
            booking_result = await self.erp_adapter.create_hotel_reservation(booking_data)
            
            logger.info(f"Booking created: {booking_result.get('name')} for transaction {saga_state.transaction_id}")
            
            return {
                "success": True,
                "booking_id": booking_result.get("name"),
                "reservation_id": booking_result.get("name"),
                "booking_details": booking_result,
                "room_id": room_id,
                "pricing_applied": pricing_result,
                "created_at": step_data["saga_state"].updated_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Booking creation failed: {str(e)}")
            raise
    
    async def _process_payment(self, step_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process payment (if required)"""
        try:
            saga_state = step_data["saga_state"]
            initial_data = step_data["initial_data"]
            pricing_result = saga_state.context.get("pricing", {})
            
            # Check if payment is required
            if not self._is_payment_required(initial_data, pricing_result):
                logger.info("No payment required for this booking")
                return {
                    "success": True,
                    "payment_required": False,
                    "message": "No payment required"
                }
            
            # Process payment (mock implementation)
            total_amount = pricing_result.get("total_amount", 0)
            payment_result = await self._process_reservation_payment(
                initial_data, pricing_result, saga_state.transaction_id
            )
            
            logger.info(f"Payment processed: {payment_result.get('payment_id')} amount: {total_amount}")
            
            return {
                "success": True,
                "payment_required": True,
                "payment_id": payment_result.get("payment_id"),
                "payment_amount": total_amount,
                "payment_status": payment_result.get("status"),
                "payment_details": payment_result
            }
            
        except Exception as e:
            logger.error(f"Payment processing failed: {str(e)}")
            raise
    
    async def _confirm_reservation(self, step_data: Dict[str, Any]) -> Dict[str, Any]:
        """Finalize reservation confirmation"""
        try:
            saga_state = step_data["saga_state"]
            booking_id = saga_state.context.get("booking_id")
            
            if not booking_id:
                raise ValueError("No booking ID available for confirmation")
            
            # Final confirmation in ERP
            confirmation_data = {
                "status": "confirmed",
                "confirmed_at": step_data["saga_state"].updated_at.isoformat(),
                "saga_transaction_id": saga_state.transaction_id
            }
            
            confirmation_result = await self.erp_adapter.update(
                "Hotel Reservation",
                booking_id,
                confirmation_data
            )
            
            logger.info(f"Reservation confirmed: {booking_id}")
            
            return {
                "success": True,
                "booking_id": booking_id,
                "confirmation_details": confirmation_result,
                "confirmed_at": step_data["saga_state"].updated_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Reservation confirmation failed: {str(e)}")
            raise
    
    async def _send_confirmation_notification(self, step_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send booking confirmation notification"""
        try:
            saga_state = step_data["saga_state"]
            initial_data = step_data["initial_data"]
            booking_id = saga_state.context.get("booking_id")
            pricing_result = saga_state.context.get("pricing", {})
            
            if not booking_id:
                logger.warning("No booking ID for notification, skipping")
                return {
                    "success": True,
                    "skipped": True,
                    "reason": "No booking ID available"
                }
            
            # Build notification data
            notification_data = {
                "type": "booking_confirmation",
                "guest_email": initial_data.get("guest_email"),
                "guest_name": initial_data.get("guest_name"),
                "booking_id": booking_id,
                "checkin_date": initial_data["checkin_date"],
                "checkout_date": initial_data["checkout_date"],
                "total_amount": pricing_result.get("total_amount"),
                "currency": pricing_result.get("currency"),
                "room_type": pricing_result.get("room_type"),
                "special_requests": initial_data.get("special_requests"),
                "saga_transaction_id": saga_state.transaction_id
            }
            
            # Send notification (mock implementation)
            if self.notification_service:
                await self.notification_service.send_notification(notification_data)
            
            logger.info(f"Confirmation notification sent for booking: {booking_id}")
            
            return {
                "success": True,
                "notification_sent": True,
                "notification_data": notification_data,
                "sent_at": step_data["saga_state"].updated_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Confirmation notification failed: {str(e)}")
            # Notification failure should not fail the saga
            return {
                "success": True,
                "notification_sent": False,
                "error": str(e)
            }
    
    # Helper methods
    
    def _get_room_capacity(self, room_type: str) -> int:
        """Get maximum occupancy for room type"""
        capacity_map = {
            "standard": 2,
            "deluxe": 3,
            "suite": 4,
            "family": 5,
            "economy": 2
        }
        return capacity_map.get(room_type, 2)
    
    def _is_payment_required(self, initial_data: Dict[str, Any], pricing_result: Dict[str, Any]) -> bool:
        """Check if payment is required for this booking"""
        # Payment is required if amount > 0 and not prepaid/loyalty program
        total_amount = pricing_result.get("total_amount", 0)
        is_prepaid = initial_data.get("is_prepaid", False)
        has_loyalty_credit = initial_data.get("loyalty_credit", 0) > 0
        
        return total_amount > 0 and not is_prepaid and not has_loyalty_credit
    
    async def _process_reservation_payment(
        self,
        initial_data: Dict[str, Any],
        pricing_result: Dict[str, Any],
        transaction_id: str
    ) -> Dict[str, Any]:
        """Process payment for reservation (mock implementation)"""
        if not self.payment_service:
            # Mock payment processing
            return {
                "payment_id": f"PAY-{transaction_id}",
                "status": "completed",
                "amount": pricing_result.get("total_amount"),
                "currency": pricing_result.get("currency"),
                "method": "mock_payment"
            }
        
        # Real payment service integration
        return await self.payment_service.process_payment({
            "transaction_id": transaction_id,
            "amount": pricing_result.get("total_amount"),
            "currency": pricing_result.get("currency"),
            "guest_info": {
                "name": initial_data.get("guest_name"),
                "email": initial_data.get("guest_email"),
                "phone": initial_data.get("guest_phone")
            },
            "reservation_id": initial_data.get("reservation_id")
        })
    
    def register_compensation_actions(self, orchestrator):
        """Register all compensation actions with the orchestrator"""
        orchestrator.register_compensation_action(
            "release_room_hold",
            ReleaseRoomHoldCompensation(self.erp_adapter)
        )
        
        orchestrator.register_compensation_action(
            "cancel_booking",
            CancelBookingCompensation(self.erp_adapter)
        )
        
        orchestrator.register_compensation_action(
            "refund_payment",
            RefundPaymentCompensation(self.erp_adapter, self.payment_service)
        )
        
        orchestrator.register_compensation_action(
            "send_cancellation_notification",
            SendCancellationNotificationCompensation(self.notification_service)
        )
        
        orchestrator.register_compensation_action(
            "noop_compensation",
            NoOpCompensation("noop_compensation")
        )
        
        logger.info("All compensation actions registered for CreateReservationSaga")