# app/business_tools/room_tool.py
"""
RoomTool - Manages room availability and status
"""

from .base_business_tool import BaseBusinessTool
from typing import List, Optional, Dict

class RoomTool(BaseBusinessTool):
    """Handles room operations"""

    async def search_available(
        self,
        checkin: str,
        checkout: str,
        room_type: Optional[str] = None
    ) -> List[Dict]:
        """Find available rooms"""
        return await self.adapter.search_available_rooms(checkin, checkout, room_type)

    async def update_status(self, room_id: str, status: str) -> Dict:
        """Update room status (Clean, Dirty, Occupied, Maintenance)"""
        doctype = "Hotel Room" if hasattr(self.adapter, "doctype") else "stock.location"
        return await self.adapter.update(doctype, room_id, {"status": status})