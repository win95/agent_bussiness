# app/business_tools/client_tool.py
"""
ClientTool - Manages guest profiles
"""

from .base_business_tool import BaseBusinessTool
from typing import List, Optional, Dict

class ClientTool(BaseBusinessTool):
    """Handles guest/client operations"""

    async def search(self, phone: str = None, name: str = None) -> List[Dict]:
        filters = []
        if phone:
            filters.append(["phone", "=", phone])
        if name:
            filters.append(["name", "ilike", name])
        doctype = "Customer" if hasattr(self.adapter, "doctype") else "party.party"
        return await self.adapter.search(doctype, filters)

    async def create(self, params: Dict) -> Dict:
        data = {"name": params["guest_name"], "phone": params.get("guest_phone")}
        doctype = "Customer" if hasattr(self.adapter, "doctype") else "party.party"
        return await self.adapter.create(doctype, data)