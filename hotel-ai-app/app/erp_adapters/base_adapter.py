# app/erp_adapters/base_adapter.py
"""
BaseERPAdapter - Abstract base class defining the common interface
for all ERP adapters in the hotel-ai system.
All adapters (Tryton, ERPNext, Odoo, etc.) must implement these methods.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class BaseERPAdapter(ABC):
    """Abstract base class for ERP adapters"""

    # ==================== CORE CRUD OPERATIONS ====================

    @abstractmethod
    async def search(
        self,
        model: str,
        domain_or_filters: List[Any],
        fields: Optional[List[str]] = None,
        limit: int = 20
    ) -> List[Dict]:
        """Search records in the ERP"""
        pass

    @abstractmethod
    async def create(self, model: str, data: Dict) -> Dict:
        """Create a new record"""
        pass

    @abstractmethod
    async def read(self, model: str, record_id: Any, fields: Optional[List[str]] = None) -> Dict:
        """Read a single record"""
        pass

    @abstractmethod
    async def update(self, model: str, record_id: Any, data: Dict) -> Dict:
        """Update an existing record"""
        pass

    @abstractmethod
    async def delete(self, model: str, record_id: Any) -> Dict:
        """Delete a record"""
        pass

    # ==================== HOSPITALITY-SPECIFIC METHODS ====================

    @abstractmethod
    async def create_hotel_reservation(self, params: Dict) -> Dict:
        """Create a hotel reservation"""
        pass

    @abstractmethod
    async def search_available_rooms(
        self,
        checkin: str,
        checkout: str,
        room_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict]:
        """Search for available rooms in the given date range"""
        pass

    @abstractmethod
    async def assign_room_to_reservation(self, reservation_id: Any, room_id: Any) -> Dict:
        """Assign a specific room to a reservation"""
        pass

    @abstractmethod
    async def checkin_reservation(self, reservation_id: Any, room_id: Optional[Any] = None) -> Dict:
        """Perform check-in for a reservation"""
        pass

    @abstractmethod
    async def checkout_reservation(self, reservation_id: Any) -> Dict:
        """Perform check-out for a reservation"""
        pass

    @abstractmethod
    async def get_employee_status(self, employee_id: Any) -> str:
        """Get current agent status of an employee (ready/busy/offline)"""
        pass

    @abstractmethod
    async def set_employee_status(self, employee_id: Any, status: str) -> Dict:
        """Update employee agent status"""
        pass

    # ==================== UTILITY ====================

    @abstractmethod
    async def close(self):
        """Close connections and cleanup resources"""
        pass