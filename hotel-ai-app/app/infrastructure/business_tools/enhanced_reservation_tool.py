# app/business_tools/enhanced_reservation_tool.py
"""
EnhancedReservationTool - Updated business tool that uses the new service layer
Provides backward compatibility while leveraging enhanced business services
"""

import logging
from typing import Dict, List, Optional, Any
from .base_business_tool import BaseBusinessTool

from app.domain.services.base.service_registry import (
    service_registry, 
    get_reservation_service, 
    get_pricing_service
)
from app.domain.services.reservations.reservation_service import (
    ReservationService, 
    ReservationRequest, 
    ReservationStatus
)

logger = logging.getLogger(__name__)

class EnhancedReservationTool(BaseBusinessTool):
    """Enhanced reservation tool using new service layer with backward compatibility"""

    def __init__(self):
        super().__init__()
        self._reservation_service: Optional[ReservationService] = None
        self._initialized = False

    async def _ensure_services_initialized(self) -> None:
        """Ensure services are initialized"""
        if not self._initialized:
            await service_registry.initialize()
            self._reservation_service = await get_reservation_service()
            self._initialized = True

    async def create(self, params: Dict) -> Dict:
        """Create new reservation using enhanced service layer"""
        try:
            await self._ensure_services_initialized()
            
            # Create reservation request
            request = ReservationRequest(
                guest_name=params["guest_name"],
                guest_email=params.get("guest_email"),
                guest_phone=params.get("guest_phone"),
                room_type=params["room_type"],
                checkin_date=params["checkin_date"],
                checkout_date=params["checkout_date"],
                adults=params.get("adults", 2),
                children=params.get("children", 0),
                special_requests=params.get("special_requests"),
                promotional_code=params.get("promotional_code"),
                source=params.get("source", "tool")
            )

            # Create reservation using service
            result = await self._reservation_service.create_reservation(request)
            
            # Return in the format expected by existing tools
            return {
                "reservation_id": result["reservation"]["name"],
                "status": result["status"],
                "total_amount": result["pricing"]["total_amount"],
                "currency": result["pricing"]["currency"],
                "created_at": result["created_at"],
                **result["reservation"]
            }

        except Exception as e:
            logger.error(f"Enhanced reservation creation failed: {str(e)}")
            # Fallback to original implementation
            return await self.adapter.create_hotel_reservation(params)

    async def search(self, filters: Optional[List] = None) -> List[Dict]:
        """Search reservations (backward compatibility)"""
        try:
            doctype = "Hotel Reservation" if hasattr(self.adapter, "doctype") else "sale.sale"
            return await self.adapter.search(doctype, filters=filters)
        except Exception as e:
            logger.error(f"Reservation search failed: {str(e)}")
            return []

    async def get(self, reservation_id: str) -> Dict:
        """Get reservation details (backward compatibility)"""
        try:
            doctype = "Hotel Reservation" if hasattr(self.adapter, "doctype") else "sale.sale"
            return await self.adapter.read(doctype, reservation_id)
        except Exception as e:
            logger.error(f"Reservation retrieval failed: {str(e)}")
            return {}

    async def checkin(self, reservation_id: str, room_number: Optional[str] = None) -> Dict:
        """Check-in reservation using enhanced service"""
        try:
            await self._ensure_services_initialized()
            
            result = await self._reservation_service.checkin_reservation(reservation_id, room_number)
            
            return {
                "reservation_id": reservation_id,
                "status": "checked_in",
                "room_number": room_number,
                "checked_in_at": result["checked_in_at"],
                **result["reservation"]
            }

        except Exception as e:
            logger.error(f"Enhanced check-in failed: {str(e)}")
            # Fallback to original implementation
            return await self.adapter.checkin_reservation(reservation_id, room_number)

    async def checkout(self, reservation_id: str) -> Dict:
        """Check-out reservation using enhanced service"""
        try:
            await self._ensure_services_initialized()
            
            result = await self._reservation_service.checkout_reservation(reservation_id)
            
            return {
                "reservation_id": reservation_id,
                "status": "checked_out",
                "checked_out_at": result["checked_out_at"],
                **result["reservation"]
            }

        except Exception as e:
            logger.error(f"Enhanced check-out failed: {str(e)}")
            # Fallback to original implementation
            return await self.adapter.checkout_reservation(reservation_id)

    async def modify(self, reservation_id: str, modifications: Dict[str, Any]) -> Dict:
        """Modify reservation using enhanced service"""
        try:
            await self._ensure_services_initialized()
            
            result = await self._reservation_service.modify_reservation(reservation_id, modifications)
            
            return {
                "reservation_id": reservation_id,
                "modified_at": result["updated_at"],
                **result["reservation"]
            }

        except Exception as e:
            logger.error(f"Enhanced reservation modification failed: {str(e)}")
            # Fallback to basic update
            doctype = "Hotel Reservation" if hasattr(self.adapter, "doctype") else "sale.sale"
            return await self.adapter.update(doctype, reservation_id, modifications)

    async def cancel(
        self,
        reservation_id: str,
        reason: Optional[str] = None,
        refund_percentage: Optional[float] = None
    ) -> Dict:
        """Cancel reservation using enhanced service"""
        try:
            await self._ensure_services_initialized()
            
            result = await self._reservation_service.cancel_reservation(
                reservation_id, reason, refund_percentage
            )
            
            return {
                "reservation_id": reservation_id,
                "status": "cancelled",
                "cancellation_charges": result["cancellation_charges"],
                "refund_amount": result["refund_amount"],
                "cancelled_at": result["cancelled_at"],
                **result["reservation"]
            }

        except Exception as e:
            logger.error(f"Enhanced reservation cancellation failed: {str(e)}")
            # Fallback to basic status update
            doctype = "Hotel Reservation" if hasattr(self.adapter, "doctype") else "sale.sale"
            return await self.adapter.update(doctype, reservation_id, {"status": "cancelled"})

    async def get_pricing_quote(
        self,
        room_type: str,
        checkin_date: str,
        checkout_date: str,
        occupancy: int = 2,
        promotional_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get pricing quote using enhanced pricing service"""
        try:
            await self._ensure_services_initialized()
            
            pricing_service = await get_pricing_service()
            pricing_result = await pricing_service.calculate_room_price(
                room_type, checkin_date, checkout_date, occupancy, promotional_code
            )
            
            return {
                "room_type": room_type,
                "checkin_date": checkin_date,
                "checkout_date": checkout_date,
                "occupancy": occupancy,
                "total_amount": pricing_result["total_amount"],
                "average_rate": pricing_result["average_rate"],
                "nights": pricing_result["nights"],
                "currency": pricing_result["currency"],
                "daily_rates": pricing_result["daily_rates"],
                "calculated_at": pricing_result["calculated_at"]
            }

        except Exception as e:
            logger.error(f"Pricing quote failed: {str(e)}")
            return {"error": str(e), "status": "failed"}

    async def validate_reservation_request(self, request_data: Dict) -> Dict[str, Any]:
        """Validate reservation request using enhanced service"""
        try:
            await self._ensure_services_initialized()
            
            is_valid, error_message = await self._reservation_service.validate_business_rules(
                "create_reservation", request_data
            )
            
            return {
                "valid": is_valid,
                "error_message": error_message,
                "validated_at": str(logger.handlers[0].formatter.formatTime(logger.makeRecord(
                    "", 0, "", 0, "", (), None
                ))) if logger.handlers else None
            }

        except Exception as e:
            logger.error(f"Reservation validation failed: {str(e)}")
            return {"valid": False, "error_message": str(e)}

    async def get_reservation_summary(self, reservation_id: str) -> Dict[str, Any]:
        """Get comprehensive reservation summary"""
        try:
            await self._ensure_services_initialized()
            
            # Get basic reservation info
            reservation = await self.get(reservation_id)
            
            if not reservation:
                return {"error": "Reservation not found"}
            
            # Add pricing information if available
            if reservation.get("total_amount"):
                pricing_service = await get_pricing_service()
                
                # Try to recalculate current pricing for comparison
                if reservation.get("room_type") and reservation.get("from_date") and reservation.get("to_date"):
                    current_pricing = await pricing_service.calculate_room_price(
                        reservation["room_type"],
                        reservation["from_date"],
                        reservation["to_date"],
                        reservation.get("adults", 2) + reservation.get("children", 0)
                    )
                    reservation["current_pricing"] = current_pricing
            
            return {
                "reservation_id": reservation_id,
                "reservation": reservation,
                "summary_generated_at": logger.makeRecord(
                    "", 0, "", 0, "", (), None
                ).created if logger.handlers else None
            }

        except Exception as e:
            logger.error(f"Reservation summary failed: {str(e)}")
            return {"error": str(e), "reservation_id": reservation_id}