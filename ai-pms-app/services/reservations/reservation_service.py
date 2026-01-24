# app/services/reservations/reservation_service.py
"""
ReservationService - Enhanced reservation management with business process inheritance and pricing
Handles all reservation operations with integrated pricing calculations and workflow management
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from dataclasses import dataclass

from services.base.base_business_service import BaseBusinessService
from services.pricing.pricing_service import PricingService

logger = logging.getLogger(__name__)

class ReservationStatus(Enum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    CHECKED_OUT = "checked_out"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"

class PaymentStatus(Enum):
    PENDING = "pending"
    PARTIAL = "partial"
    PAID = "paid"
    REFUNDED = "refunded"

@dataclass
class ReservationRequest:
    """Reservation request data structure"""
    guest_name: str
    guest_email: Optional[str]
    guest_phone: Optional[str]
    room_type: str
    checkin_date: str
    checkout_date: str
    adults: int = 2
    children: int = 0
    special_requests: Optional[str] = None
    promotional_code: Optional[str] = None
    source: str = "direct"  # direct, phone, website, travel_agent

class ReservationService(BaseBusinessService):
    """Enhanced reservation service with pricing and business process integration"""

    def __init__(
        self, 
        pricing_service: Optional[PricingService] = None, 
        saga_orchestrator = None  # NEW! Type handled with forward reference
    ):
        super().__init__("reservations")
        self.pricing_service = pricing_service or PricingService()
        self._saga_orchestrator = saga_orchestrator  # NEW! Enables saga detection
        self.cancellation_policies = self._load_cancellation_policies()

    async def get_service_config(self) -> Dict[str, Any]:
        """Get reservation service configuration"""
        return {
            "auto_confirmation": True,
            "require_payment_confirmation": False,
            "cancellation_deadline_hours": 24,
            "no_show_penalty_percent": 100,
            "modification_allowed_hours": 48,
            "max_nights_per_reservation": 30,
            "max_occupancy_per_room": 4
        }

    async def validate_business_rules(self, operation: str, data: Dict) -> tuple[bool, Optional[str]]:
        """Validate reservation business rules"""
        if operation == "create_reservation":
            # Validate dates
            try:
                checkin = datetime.strptime(data["checkin_date"], "%Y-%m-%d")
                checkout = datetime.strptime(data["checkout_date"], "%Y-%m-%d")
                
                if checkout <= checkin:
                    return False, "Check-out date must be after check-in date"
                
                if checkin < datetime.now().replace(hour=0, minute=0, second=0, microsecond=0):
                    return False, "Check-in date cannot be in the past"
                    
                if (checkout - checkin).days > 30:
                    return False, "Maximum stay is 30 nights"
                    
            except ValueError:
                return False, "Invalid date format. Use YYYY-MM-DD"

            # Validate occupancy
            total_guests = data.get("adults", 0) + data.get("children", 0)
            if total_guests > 4:
                return False, "Maximum 4 guests allowed per room"
            if total_guests < 1:
                return False, "At least 1 guest required"

            # Validate guest information
            if not data.get("guest_name"):
                return False, "Guest name is required"
            
            if not data.get("guest_email") and not data.get("guest_phone"):
                return False, "Either guest email or phone number is required"

        elif operation == "modify_reservation":
            # Check if modification is allowed
            reservation_id = data.get("reservation_id")
            if not reservation_id:
                return False, "Reservation ID is required for modification"

        elif operation == "cancel_reservation":
            # Check cancellation policy
            reservation_id = data.get("reservation_id")
            if not reservation_id:
                return False, "Reservation ID is required for cancellation"

        return True, None

    async def create_reservation(self, request: ReservationRequest) -> Dict[str, Any]:
        """Create a new reservation with pricing and business process execution"""
        
        try:
            # Convert request to dict for business process execution
            reservation_data = {
                "guest_name": request.guest_name,
                "guest_email": request.guest_email,
                "guest_phone": request.guest_phone,
                "room_type": request.room_type,
                "checkin_date": request.checkin_date,
                "checkout_date": request.checkout_date,
                "adults": request.adults,
                "children": request.children,
                "special_requests": request.special_requests,
                "promotional_code": request.promotional_code,
                "source": request.source
            }

            # Execute business process
            process_result = await self.execute_business_process(
                "create_reservation",
                reservation_data,
                {"source": request.source}
            )

            # Create reservation in ERP
            erp_data = {
                "guest_name": request.guest_name,
                "guest_email": request.guest_email,
                "guest_phone": request.guest_phone,
                "room_type": request.room_type,
                "checkin_date": request.checkin_date,
                "checkout_date": request.checkout_date,
                "adults": request.adults,
                "children": request.children,
                "special_requests": request.special_requests,
                "status": ReservationStatus.DRAFT.value
            }

            reservation = await self.adapter.create_hotel_reservation(erp_data)

            # Calculate pricing
            pricing_result = await self.pricing_service.calculate_room_price(
                request.room_type,
                request.checkin_date,
                request.checkout_date,
                request.adults + request.children,
                request.promotional_code
            )

            # Update reservation with pricing and confirm
            update_data = {
                "total_amount": pricing_result["total_amount"],
                "currency": pricing_result["currency"],
                "rate_per_night": pricing_result["average_rate"],
                "status": ReservationStatus.CONFIRMED.value,
                "pricing_details": pricing_result
            }

            confirmed_reservation = await self.adapter.update(
                "Hotel Reservation", 
                reservation["name"], 
                update_data
            )

            return {
                "reservation": confirmed_reservation,
                "pricing": pricing_result,
                "process_result": process_result,
                "status": ReservationStatus.CONFIRMED.value,
                "payment_status": PaymentStatus.PENDING.value,
                "created_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to create reservation: {str(e)}")
            raise

    async def modify_reservation(
        self,
        reservation_id: str,
        modifications: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Modify an existing reservation"""
        
        try:
            # Get current reservation
            current = await self.adapter.read("Hotel Reservation", reservation_id)
            
            if not current:
                raise ValueError(f"Reservation {reservation_id} not found")

            # Check if modification is allowed
            if not await self._is_modification_allowed(current):
                raise ValueError("Modification not allowed for this reservation")

            # Apply modifications with business process
            modification_data = {
                "reservation_id": reservation_id,
                "current_reservation": current,
                "modifications": modifications
            }

            process_result = await self.execute_business_process(
                "modify_reservation",
                modification_data
            )

            # If dates or room type changed, recalculate pricing
            if any(key in modifications for key in ["checkin_date", "checkout_date", "room_type"]):
                new_pricing = await self._recalculate_reservation_pricing(
                    current, modifications
                )
                modifications.update(new_pricing)

            # Update reservation
            updated_reservation = await self.adapter.update(
                "Hotel Reservation", 
                reservation_id, 
                modifications
            )

            return {
                "reservation": updated_reservation,
                "modifications": modifications,
                "process_result": process_result,
                "updated_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to modify reservation {reservation_id}: {str(e)}")
            raise

    async def cancel_reservation(
        self,
        reservation_id: str,
        reason: Optional[str] = None,
        refund_percentage: Optional[float] = None
    ) -> Dict[str, Any]:
        """Cancel a reservation with policy enforcement"""
        
        try:
            # Get current reservation
            current = await self.adapter.read("Hotel Reservation", reservation_id)
            
            if not current:
                raise ValueError(f"Reservation {reservation_id} not found")

            if current["status"] in [ReservationStatus.CHECKED_OUT.value, ReservationStatus.CANCELLED.value]:
                raise ValueError("Cannot cancel a checked-out or already cancelled reservation")

            # Calculate cancellation charges
            cancellation_result = await self._calculate_cancellation_charges(
                current, refund_percentage
            )

            # Execute cancellation business process
            cancellation_data = {
                "reservation_id": reservation_id,
                "reason": reason,
                "current_reservation": current,
                "cancellation_charges": cancellation_result
            }

            process_result = await self.execute_business_process(
                "cancel_reservation",
                cancellation_data
            )

            # Update reservation status
            update_data = {
                "status": ReservationStatus.CANCELLED.value,
                "cancelled_at": datetime.utcnow().isoformat(),
                "cancellation_reason": reason,
                "cancellation_charges": cancellation_result
            }

            cancelled_reservation = await self.adapter.update(
                "Hotel Reservation", 
                reservation_id, 
                update_data
            )

            return {
                "reservation": cancelled_reservation,
                "cancellation_charges": cancellation_result,
                "refund_amount": cancellation_result.get("refund_amount", 0),
                "process_result": process_result,
                "cancelled_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to cancel reservation {reservation_id}: {str(e)}")
            raise

    async def checkin_reservation(
        self,
        reservation_id: str,
        room_number: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process check-in for a reservation"""
        
        try:
            # Get reservation
            reservation = await self.adapter.read("Hotel Reservation", reservation_id)
            
            if not reservation:
                raise ValueError(f"Reservation {reservation_id} not found")

            if reservation["status"] != ReservationStatus.CONFIRMED.value:
                raise ValueError("Only confirmed reservations can be checked in")

            # Execute check-in business process
            checkin_data = {
                "reservation_id": reservation_id,
                "room_number": room_number,
                "reservation": reservation
            }

            process_result = await self.execute_business_process(
                "checkin_reservation",
                checkin_data
            )

            # Process check-in
            checkin_result = await self.adapter.checkin_reservation(reservation_id, room_number)

            return {
                "reservation": checkin_result,
                "room_number": room_number,
                "process_result": process_result,
                "checked_in_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to check-in reservation {reservation_id}: {str(e)}")
            raise

    async def checkout_reservation(self, reservation_id: str) -> Dict[str, Any]:
        """Process check-out for a reservation"""
        
        try:
            # Get reservation
            reservation = await self.adapter.read("Hotel Reservation", reservation_id)
            
            if not reservation:
                raise ValueError(f"Reservation {reservation_id} not found")

            if reservation["status"] != ReservationStatus.CHECKED_IN.value:
                raise ValueError("Only checked-in reservations can be checked out")

            # Execute checkout business process
            checkout_data = {
                "reservation_id": reservation_id,
                "reservation": reservation
            }

            process_result = await self.execute_business_process(
                "checkout_reservation",
                checkout_data
            )

            # Process checkout
            checkout_result = await self.adapter.checkout_reservation(reservation_id)

            return {
                "reservation": checkout_result,
                "process_result": process_result,
                "checked_out_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to check-out reservation {reservation_id}: {str(e)}")
            raise

    # Private helper methods

    async def _execute_step(self, step_name: str, data: Dict[str, Any]) -> Any:
        """Execute specific reservation steps"""
        if step_name == "validate_availability":
            return await self._validate_room_availability(data["data"])
        elif step_name == "calculate_pricing":
            return await self.pricing_service.calculate_room_price(
                data["data"]["room_type"],
                data["data"]["checkin_date"],
                data["data"]["checkout_date"],
                data["data"]["adults"] + data["data"].get("children", 0),
                data["data"].get("promotional_code")
            )
        elif step_name == "create_booking":
            return await self.adapter.create_hotel_reservation(data["data"])
        elif step_name == "confirm_reservation":
            return {"status": "confirmed", "confirmed_at": datetime.utcnow().isoformat()}
        elif step_name == "validate_reservation":
            return await self._validate_reservation(data["data"])
        elif step_name == "assign_room":
            return await self.adapter.assign_room_to_reservation(
                data["data"]["reservation_id"],
                data["data"]["room_number"]
            )
        elif step_name == "update_status":
            return {"status_updated": True}
        elif step_name == "validate_checkout":
            return await self._validate_checkout(data["data"])
        elif step_name == "calculate_final_bill":
            return await self._calculate_final_bill(data["data"])
        elif step_name == "update_room_status":
            return {"room_status_updated": True}
        elif step_name == "process_payment":
            return {"payment_processed": True}
        else:
            return {"executed": step_name}

    async def _validate_room_availability(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate room availability for the requested dates"""
        try:
            available_rooms = await self.adapter.search_available_rooms(
                data["checkin_date"],
                data["checkout_date"],
                data["room_type"]
            )
            
            if not available_rooms:
                raise ValueError(f"No {data['room_type']} rooms available for the selected dates")
            
            return {
                "available": True,
                "room_count": len(available_rooms),
                "available_rooms": available_rooms[:3]  # Show first 3 available rooms
            }
            
        except Exception as e:
            raise ValueError(f"Availability check failed: {str(e)}")

    async def _validate_reservation(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate reservation for check-in"""
        reservation_id = data["reservation_id"]
        reservation = data.get("reservation")
        
        if not reservation:
            reservation = await self.adapter.read("Hotel Reservation", reservation_id)
        
        # Check check-in date
        checkin_date = datetime.strptime(reservation["from_date"], "%Y-%m-%d")
        if checkin_date.date() != datetime.now().date():
            raise ValueError("Can only check-in on the scheduled date")
        
        return {"valid": True}

    async def _validate_checkout(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate reservation for check-out"""
        reservation_id = data["reservation_id"]
        reservation = data.get("reservation")
        
        if not reservation:
            reservation = await self.adapter.read("Hotel Reservation", reservation_id)
        
        return {"valid": True}

    async def _calculate_final_bill(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate final bill for checkout"""
        reservation = data.get("reservation")
        
        # This would integrate with billing/invoicing system
        # For now, return basic calculation
        total_amount = reservation.get("total_amount", 0)
        
        return {
            "base_amount": total_amount,
            "additional_charges": 0,
            "discounts": 0,
            "total_amount": total_amount
        }

    async def _is_modification_allowed(self, reservation: Dict[str, Any]) -> bool:
        """Check if reservation modification is allowed"""
        checkin_date = datetime.strptime(reservation["from_date"], "%Y-%m-%d")
        hours_until_checkin = (checkin_date - datetime.now()).total_seconds() / 3600
        
        return hours_until_checkin >= 48  # Allow modification up to 48 hours before check-in

    async def _recalculate_reservation_pricing(
        self,
        current_reservation: Dict[str, Any],
        modifications: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Recalculate pricing for modified reservation"""
        room_type = modifications.get("room_type", current_reservation.get("room_type"))
        checkin_date = modifications.get("checkin_date", current_reservation.get("from_date"))
        checkout_date = modifications.get("checkout_date", current_reservation.get("to_date"))
        
        # Get total guests
        adults = modifications.get("adults", current_reservation.get("adults", 2))
        children = modifications.get("children", current_reservation.get("children", 0))
        
        # Ensure required parameters are not None
        final_room_type = room_type or "standard"
        final_checkin_date = checkin_date or datetime.now().strftime("%Y-%m-%d")
        final_checkout_date = checkout_date or (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        
        pricing_result = await self.pricing_service.calculate_room_price(
            final_room_type,
            final_checkin_date,
            final_checkout_date,
            adults + children
        )
        
        return {
            "total_amount": pricing_result["total_amount"],
            "currency": pricing_result["currency"],
            "rate_per_night": pricing_result["average_rate"],
            "pricing_details": pricing_result
        }

    async def _calculate_cancellation_charges(
        self,
        reservation: Dict[str, Any],
        refund_percentage: Optional[float] = None
    ) -> Dict[str, Any]:
        """Calculate cancellation charges based on policy"""
        total_amount = reservation.get("total_amount", 0)
        checkin_date = datetime.strptime(reservation["from_date"], "%Y-%m-%d")
        hours_until_checkin = (checkin_date - datetime.now()).total_seconds() / 3600
        
        if refund_percentage:
            # Custom refund percentage specified
            refund_amount = total_amount * (refund_percentage / 100)
            cancellation_charge = total_amount - refund_amount
        else:
            # Apply standard cancellation policy
            if hours_until_checkin >= 48:
                # No charge for 48+ hours notice
                refund_amount = total_amount
                cancellation_charge = 0
            elif hours_until_checkin >= 24:
                # 50% charge for 24-48 hours notice
                refund_amount = total_amount * 0.5
                cancellation_charge = total_amount * 0.5
            else:
                # 100% charge for less than 24 hours notice
                refund_amount = 0
                cancellation_charge = total_amount
        
        return {
            "total_amount": total_amount,
            "cancellation_charge": cancellation_charge,
            "refund_amount": refund_amount,
            "refund_percentage": (refund_amount / total_amount * 100) if total_amount > 0 else 0,
            "hours_until_checkin": hours_until_checkin
        }
        
    async def _get_saga_definition(self, process_name: str):
        """Get saga definition for reservation processes"""
        if process_name == "create_reservation":
            # Import here to avoid circular import
            from saga.sagas.create_reservation_saga import CreateReservationSaga
            return CreateReservationSaga(
                erp_adapter=self.adapter,
                pricing_service=self.pricing_service,
                saga_orchestrator=self._saga_orchestrator if hasattr(self, '_saga_orchestrator') else None
            )
        return None  # Fallback for other processes

    def _load_cancellation_policies(self) -> Dict[str, Any]:
        """Load cancellation policies"""
        return {
            "standard": {
                "full_refund_hours": 48,
                "half_refund_hours": 24,
                "no_refund_hours": 0
            },
            "flexible": {
                "full_refund_hours": 72,
                "half_refund_hours": 48,
                "no_refund_hours": 24
            },
            "strict": {
                "full_refund_hours": 24,
                "half_refund_hours": 0,
                "no_refund_hours": 0
            }
        }