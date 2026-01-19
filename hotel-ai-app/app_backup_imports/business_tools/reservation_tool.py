# app/business_tools/reservation_tool.py
"""
ReservationTool - Core tool for reservation operations
"""

from .base_business_tool import BaseBusinessTool
from typing import Dict, List, Optional

class ReservationTool(BaseBusinessTool):
    """Handles all reservation-related operations"""

    async def create(self, params: Dict) -> Dict:
        """Create new reservation"""
        return await self.adapter.create_hotel_reservation(params)

    async def search(self, filters: Optional[List] = None) -> List[Dict]:
        """Search reservations"""
        doctype = "Hotel Reservation" if hasattr(self.adapter, "doctype") else "sale.sale"
        return await self.adapter.search(doctype, filters=filters)

    async def get(self, reservation_id: str) -> Dict:
        """Get reservation details"""
        doctype = "Hotel Reservation" if hasattr(self.adapter, "doctype") else "sale.sale"
        return await self.adapter.read(doctype, reservation_id)

    async def checkin(self, reservation_id: str, room_number: Optional[str] = None) -> Dict:
        """Check-in reservation"""
        return await self.adapter.checkin_reservation(reservation_id, room_number)

    async def checkout(self, reservation_id: str) -> Dict:
        """Check-out reservation"""
        return await self.adapter.checkout_reservation(reservation_id)