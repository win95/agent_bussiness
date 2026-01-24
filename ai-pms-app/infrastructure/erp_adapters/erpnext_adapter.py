# app/erp_adapters/erpnext_adapter.py
"""
ERPNextAdapter - Async implementation for ERPNext using REST API
Fully compatible with the BaseERPAdapter interface
Designed for ERPNext v14+ with Hospitality module
"""

import httpx
import logging
import json
from typing import List, Dict, Any, Optional
from .base_adapter import BaseERPAdapter

logger = logging.getLogger(__name__)

class ERPNextAdapter(BaseERPAdapter):
    """Async adapter for ERPNext using official REST API"""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        api_secret: str,
        timeout: float = 30.0
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            auth=(api_key, api_secret),
            timeout=timeout,
            headers={"Content-Type": "application/json"}
        )
        logger.info(f"ERPNextAdapter initialized for {self.base_url}")

    async def close(self):
        await self.client.aclose()

    # ==================== CORE CRUD ====================

    async def search(
        self,
        model: str,
        domain_or_filters: List[Any],
        fields: Optional[List[str]] = None,
        limit: int = 20
    ) -> List[Dict]:
        params = {"limit_page_length": limit}
        if fields:
            params["fields"] = ",".join(fields) if isinstance(fields, list) else str(fields)
        if domain_or_filters:
            params["filters"] = json.dumps(domain_or_filters) if domain_or_filters else ""

        response = await self.client.get(f"/api/resource/{model}", params=params)
        response.raise_for_status()
        return response.json().get("data", [])

    async def create(self, model: str, data: Dict) -> Dict:
        response = await self.client.post(f"/api/resource/{model}", json=data)
        response.raise_for_status()
        return response.json().get("data", {})

    async def read(self, model: str, record_id: Any, fields: Optional[List[str]] = None) -> Dict:
        params = {}
        if fields:
            params["fields"] = ",".join(fields) if isinstance(fields, list) else str(fields)
        response = await self.client.get(f"/api/resource/{model}/{record_id}", params=params)
        response.raise_for_status()
        return response.json().get("data", {})

    async def update(self, model: str, record_id: Any, data: Dict) -> Dict:
        response = await self.client.put(f"/api/resource/{model}/{record_id}", json=data)
        response.raise_for_status()
        return response.json().get("data", {})

    async def delete(self, model: str, record_id: Any) -> Dict:
        response = await self.client.delete(f"/api/resource/{model}/{record_id}")
        response.raise_for_status()
        return response.json().get("data", {})

    # ==================== HOSPITALITY METHODS ====================

    async def create_hotel_reservation(self, params: Dict) -> Dict:
        data = {
            "doctype": "Hotel Reservation",
            "guest_name": params["guest_name"],
            "guest_phone": params.get("guest_phone"),
            "guest_email": params.get("guest_email"),
            "room_type": params["room_type"],
            "from_date": params["checkin_date"],
            "to_date": params["checkout_date"],
            "adults": params.get("adults", 2),
            "children": params.get("children", 0),
            "special_requests": params.get("special_requests", "")
        }
        return await self.create("Hotel Reservation", data)

    async def search_available_rooms(
        self,
        checkin: str,
        checkout: str,
        room_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict]:
        filters = [
            ["status", "=", "Available"],
            ["from_date", "<=", checkin],
            ["to_date", ">=", checkout]
        ]
        if room_type:
            filters.append(["room_type", "=", room_type])

        return await self.search(
            "Hotel Room",
            domain_or_filters=filters,
            fields=["name", "room_number", "room_type", "status"],
            limit=limit
        )

    async def assign_room_to_reservation(self, reservation_id: Any, room_id: Any) -> Dict:
        data = {"room": room_id}
        return await self.update("Hotel Reservation", reservation_id, data)

    async def checkin_reservation(self, reservation_id: Any, room_id: Optional[Any] = None) -> Dict:
        data = {"status": "Checked In"}
        if room_id:
            data["room"] = room_id
        return await self.update("Hotel Reservation", reservation_id, data)

    async def checkout_reservation(self, reservation_id: Any) -> Dict:
        return await self.update("Hotel Reservation", reservation_id, {"status": "Checked Out"})

    async def get_employee_status(self, employee_id: Any) -> str:
        try:
            employee = await self.read("Employee", employee_id, fields=["custom_agent_status"])
            return employee.get("custom_agent_status", "offline")
        except Exception:
            return "offline"

    async def set_employee_status(self, employee_id: Any, status: str) -> Dict:
        data = {"custom_agent_status": status}
        return await self.update("Employee", employee_id, data)