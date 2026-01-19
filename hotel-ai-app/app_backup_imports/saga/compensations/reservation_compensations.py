# app/saga/compensations/reservation_compensations.py
"""
ReservationCompensations - Specific compensation actions for reservation operations
Handles room holds, bookings, payments, and guest communications
"""

import logging
from typing import Dict, Any
from .base_compensation import BaseERPCompensation, NotificationCompensation
from app.erp_adapters import get_erp_adapter

logger = logging.getLogger(__name__)

class ReleaseRoomHoldCompensation(BaseERPCompensation):
    """Compensation to release room hold/lock"""
    
    def __init__(self, erp_adapter=None):
        super().__init__("release_room_hold", erp_adapter or get_erp_adapter())
    
    async def execute(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Release room hold/lock"""
        try:
            context = self.get_compensation_context(compensation_data)
            original_result = compensation_data.get("original_result", {})
            
            # Get room information from original result
            room_id = original_result.get("room_id")
            if not room_id:
                raise ValueError("No room_id found in original result")
            
            # Update room status to available
            await self.erp_adapter.update(
                "Hotel Room",
                room_id,
                {"status": "available", "hold_released_at": context["timestamp"]}
            )
            
            logger.info(f"Room hold released: {room_id}")
            
            return {
                "success": True,
                "message": f"Room {room_id} hold released successfully",
                "room_id": room_id,
                "context": context
            }
            
        except Exception as e:
            logger.error(f"Failed to release room hold: {str(e)}")
            raise

class CancelBookingCompensation(BaseERPCompensation):
    """Compensation to cancel booking in ERP"""
    
    def __init__(self, erp_adapter=None):
        super().__init__("cancel_booking", erp_adapter or get_erp_adapter())
    
    async def execute(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Cancel booking in ERP system"""
        try:
            context = self.get_compensation_context(compensation_data)
            original_result = compensation_data.get("original_result", {})
            
            # Get reservation information from original result
            reservation_id = original_result.get("reservation_id")
            if not reservation_id:
                raise ValueError("No reservation_id found in original result")
            
            # Update reservation status to cancelled
            await self.erp_adapter.update(
                "Hotel Reservation",
                reservation_id,
                {
                    "status": "cancelled",
                    "cancelled_at": context["timestamp"],
                    "cancellation_reason": context["compensation_reason"]
                }
            )
            
            logger.info(f"Booking cancelled: {reservation_id}")
            
            return {
                "success": True,
                "message": f"Reservation {reservation_id} cancelled successfully",
                "reservation_id": reservation_id,
                "context": context
            }
            
        except Exception as e:
            logger.error(f"Failed to cancel booking: {str(e)}")
            raise

class RefundPaymentCompensation(BaseERPCompensation):
    """Compensation to refund payment"""
    
    def __init__(self, erp_adapter=None, payment_service=None):
        super().__init__("refund_payment", erp_adapter or get_erp_adapter())
        self.payment_service = payment_service
    
    async def execute(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process payment refund"""
        try:
            context = self.get_compensation_context(compensation_data)
            original_result = compensation_data.get("original_result", {})
            
            # Get payment information from original result
            payment_id = original_result.get("payment_id")
            amount = original_result.get("amount")
            
            if not payment_id or not amount:
                raise ValueError("No payment_id or amount found in original result")
            
            # Process refund
            refund_result = await self._process_refund(payment_id, amount, context)
            
            logger.info(f"Payment refunded: {payment_id}, amount: {amount}")
            
            return {
                "success": True,
                "message": f"Payment {payment_id} refunded successfully",
                "payment_id": payment_id,
                "refund_amount": amount,
                "refund_id": refund_result.get("refund_id"),
                "context": context
            }
            
        except Exception as e:
            logger.error(f"Failed to refund payment: {str(e)}")
            raise
    
    async def validate(self, compensation_data: Dict[str, Any]) -> bool:
        """Validate if payment can be refunded"""
        original_result = compensation_data.get("original_result", {})
        payment_id = original_result.get("payment_id")
        amount = original_result.get("amount")
        
        # Can only refund if payment exists
        return payment_id is not None and amount is not None and amount > 0
    
    async def _process_refund(self, payment_id: str, amount: float, context: Dict[str, Any]) -> Dict[str, Any]:
        """Process refund through payment gateway"""
        if not self.payment_service:
            # Mock refund for now
            return {
                "refund_id": f"REFUND-{payment_id}",
                "status": "processed",
                "amount": amount
            }
        
        # Integration with actual payment service would go here
        return await self.payment_service.process_refund(payment_id, amount, context)

class SendCancellationNotificationCompensation(NotificationCompensation):
    """Compensation to send cancellation notifications"""
    
    def __init__(self, notification_service=None):
        super().__init__(notification_service or MockNotificationService())
    
    async def execute(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send cancellation notification"""
        try:
            context = self.get_compensation_context(compensation_data)
            original_result = compensation_data.get("original_result", {})
            
            # Build notification data
            notification_data = {
                "type": "booking_cancellation",
                "guest_email": original_result.get("guest_email"),
                "guest_name": original_result.get("guest_name"),
                "reservation_id": original_result.get("reservation_id"),
                "cancellation_reason": context.get("compensation_reason"),
                "refund_amount": original_result.get("amount"),
                "timestamp": context["timestamp"]
            }
            
            # Send notification
            await self.notification_service.send_compensation_notification(notification_data)
            
            logger.info(f"Cancellation notification sent for reservation: {original_result.get('reservation_id')}")
            
            return {
                "success": True,
                "message": "Cancellation notification sent successfully",
                "notification_data": notification_data,
                "context": context
            }
            
        except Exception as e:
            logger.error(f"Failed to send cancellation notification: {str(e)}")
            raise

class ReleasePricingHoldCompensation(BaseERPCompensation):
    """Compensation to release pricing holds/discounts"""
    
    def __init__(self, erp_adapter=None, pricing_service=None):
        super().__init__("release_pricing_hold", erp_adapter or get_erp_adapter())
        self.pricing_service = pricing_service
    
    async def execute(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Release pricing holds"""
        try:
            context = self.get_compensation_context(compensation_data)
            original_result = compensation_data.get("original_result", {})
            
            # Get pricing information from original result
            rate_lock_id = original_result.get("rate_lock_id")
            promotional_code = original_result.get("promotional_code")
            
            compensation_actions = []
            
            # Release rate lock if exists
            if rate_lock_id:
                await self._release_rate_lock(rate_lock_id)
                compensation_actions.append(f"Released rate lock: {rate_lock_id}")
            
            # Release promotional code usage
            if promotional_code:
                await self._release_promotional_code(promotional_code)
                compensation_actions.append(f"Released promotional code: {promotional_code}")
            
            logger.info(f"Pricing holds released: {', '.join(compensation_actions)}")
            
            return {
                "success": True,
                "message": "Pricing holds released successfully",
                "actions": compensation_actions,
                "context": context
            }
            
        except Exception as e:
            logger.error(f"Failed to release pricing holds: {str(e)}")
            raise
    
    async def _release_rate_lock(self, rate_lock_id: str):
        """Release a rate lock"""
        if self.pricing_service:
            # Integration with pricing service would go here
            pass
    
    async def _release_promotional_code(self, promotional_code: str):
        """Release promotional code usage"""
        if self.pricing_service:
            # Integration with pricing service would go here
            pass

# Mock service for testing
class MockNotificationService:
    """Mock notification service for testing"""
    
    async def send_compensation_notification(self, notification_data: Dict[str, Any]):
        """Mock notification sending"""
        logger.info(f"MOCK: Sending compensation notification: {notification_data}")
        
    async def send_notification(self, notification_data: Dict[str, Any]):
        """Mock notification sending"""
        logger.info(f"MOCK: Sending notification: {notification_data}")