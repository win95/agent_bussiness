# app/services/rooms/room_service.py
"""
RoomService - Enhanced room management with status management and pricing integration
Handles room operations, status tracking, housekeeping coordination, and pricing information
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from dataclasses import dataclass

from app.services.base.base_business_service import BaseBusinessService
from app.services.pricing.pricing_service import PricingService

logger = logging.getLogger(__name__)

class RoomStatus(Enum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    CLEANING = "cleaning"
    MAINTENANCE = "maintenance"
    OUT_OF_ORDER = "out_of_order"
    RESERVED = "reserved"
    INSPECTION = "inspection"

class RoomType(Enum):
    STANDARD = "standard"
    DELUXE = "deluxe"
    SUITE = "suite"
    FAMILY = "family"
    EXECUTIVE = "executive"
    PENTHOUSE = "penthouse"

class HousekeepingStatus(Enum):
    CLEAN = "clean"
    DIRTY = "dirty"
    IN_PROGRESS = "in_progress"
    NEEDS_INSPECTION = "needs_inspection"
    REJECTED = "rejected"

@dataclass
class Room:
    """Room data structure"""
    room_number: str
    room_type: str
    floor: int
    max_occupancy: int
    base_rate: float
    currency: str
    amenities: List[str]
    status: RoomStatus
    housekeeping_status: HousekeepingStatus
    last_maintenance: Optional[datetime] = None
    next_maintenance: Optional[datetime] = None

@dataclass
class RoomAvailabilityRequest:
    """Room availability search request"""
    checkin_date: str
    checkout_date: str
    room_type: Optional[str] = None
    occupancy: int = 2
    min_rooms: int = 1
    max_rooms: int = 10
    prefer_available_only: bool = True

class RoomService(BaseBusinessService):
    """Enhanced room service with status management and pricing integration"""

    def __init__(self, pricing_service: Optional[PricingService] = None):
        super().__init__("rooms")
        self.pricing_service = pricing_service or PricingService()
        self.room_features = self._load_room_features()
        self.maintenance_schedule = self._load_maintenance_schedule()

    async def get_service_config(self) -> Dict[str, Any]:
        """Get room service configuration"""
        return {
            "auto_room_assignment": True,
            "housekeeping_integration": True,
            "maintenance_scheduling": True,
            "room_status_updates": True,
            "pricing_integration": True,
            "availability_buffer_hours": 2,
            "cleaning_duration_hours": 2,
            "inspection_required_after_maintenance": True
        }

    async def validate_business_rules(self, operation: str, data: Dict) -> tuple[bool, Optional[str]]:
        """Validate room management business rules"""
        if operation == "update_room_status":
            new_status = data.get("status")
            if not new_status:
                return False, "Status is required"
            
            if new_status not in [s.value for s in RoomStatus]:
                return False, f"Invalid status. Must be one of: {[s.value for s in RoomStatus]}"

        elif operation == "assign_room_to_reservation":
            room_number = data.get("room_number")
            reservation_id = data.get("reservation_id")
            
            if not room_number:
                return False, "Room number is required"
            if not reservation_id:
                return False, "Reservation ID is required"

        elif operation == "search_available_rooms":
            checkin_date = data.get("checkin_date")
            checkout_date = data.get("checkout_date")
            
            if not checkin_date or not checkout_date:
                return False, "Both check-in and check-out dates are required"
            
            try:
                checkin = datetime.strptime(checkin_date, "%Y-%m-%d")
                checkout = datetime.strptime(checkout_date, "%Y-%m-%d")
                
                if checkout <= checkin:
                    return False, "Check-out date must be after check-in date"
            except ValueError:
                return False, "Invalid date format. Use YYYY-MM-DD"

        return True, None

    async def search_available_rooms(
        self,
        request: RoomAvailabilityRequest
    ) -> Dict[str, Any]:
        """Search for available rooms with pricing information"""
        
        try:
            # Validate request
            is_valid, error = await self.validate_business_rules(
                "search_available_rooms",
                {
                    "checkin_date": request.checkin_date,
                    "checkout_date": request.checkout_date
                }
            )
            if not is_valid:
                raise ValueError(error)

            # Search rooms in ERP
            available_rooms = await self.adapter.search_available_rooms(
                request.checkin_date,
                request.checkout_date,
                request.room_type,
                limit=request.max_rooms
            )

            # Enhance with pricing and additional information
            enhanced_rooms = []
            for room in available_rooms:
                # Get pricing for this room type
                pricing_info = await self.pricing_service.calculate_room_price(
                    room.get("room_type", "standard"),
                    request.checkin_date,
                    request.checkout_date,
                    request.occupancy
                )

                # Get room features
                room_features = self.room_features.get(room.get("room_type", "standard"), {})

                enhanced_room = {
                    **room,
                    "pricing": pricing_info,
                    "features": room_features,
                    "amenities": room_features.get("amenities", []),
                    "max_occupancy": room_features.get("max_occupancy", 2),
                    "bed_configuration": room_features.get("bed_configuration", "Queen"),
                    "room_size": room_features.get("room_size", "Medium")
                }
                enhanced_rooms.append(enhanced_room)

            return {
                "search_criteria": {
                    "checkin_date": request.checkin_date,
                    "checkout_date": request.checkout_date,
                    "room_type": request.room_type,
                    "occupancy": request.occupancy
                },
                "available_rooms": enhanced_rooms,
                "total_found": len(enhanced_rooms),
                "search_timestamp": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Room availability search failed: {str(e)}")
            raise

    async def update_room_status(
        self,
        room_number: str,
        new_status: RoomStatus,
        reason: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update room status with business process execution"""
        
        try:
            # Execute business process for status change
            status_data = {
                "room_number": room_number,
                "current_status": await self._get_current_room_status(room_number),
                "new_status": new_status.value,
                "reason": reason,
                "notes": notes
            }

            process_result = await self.execute_business_process(
                "update_room_status",
                status_data
            )

            # Update room status in ERP
            doctype = "Hotel Room" if hasattr(self.adapter, "doctype") else "stock.location"
            update_data = {
                "status": new_status.value,
                "status_updated_at": datetime.utcnow().isoformat(),
                "status_reason": reason,
                "status_notes": notes
            }

            updated_room = await self.adapter.update(doctype, room_number, update_data)

            # Trigger additional processes if needed
            if new_status == RoomStatus.MAINTENANCE:
                await self._schedule_maintenance(room_number, reason)
            elif new_status == RoomStatus.CLEANING:
                await self._trigger_housekeeping_request(room_number)

            return {
                "room": updated_room,
                "new_status": new_status.value,
                "previous_status": status_data["current_status"],
                "process_result": process_result,
                "updated_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to update room status for {room_number}: {str(e)}")
            raise

    async def assign_room_to_reservation(
        self,
        room_number: str,
        reservation_id: str,
        auto_upgrade: bool = False
    ) -> Dict[str, Any]:
        """Assign a specific room to a reservation"""
        
        try:
            # Validate room availability and compatibility
            validation_result = await self._validate_room_assignment(
                room_number, reservation_id
            )
            
            if not validation_result["valid"]:
                raise ValueError(validation_result["error"])

            # Execute room assignment business process
            assignment_data = {
                "room_number": room_number,
                "reservation_id": reservation_id,
                "auto_upgrade": auto_upgrade,
                "validation_result": validation_result
            }

            process_result = await self.execute_business_process(
                "assign_room_to_reservation",
                assignment_data
            )

            # Update room status to reserved
            await self.update_room_status(room_number, RoomStatus.RESERVED, 
                                        f"Assigned to reservation {reservation_id}")

            # Assign room in ERP
            assignment_result = await self.adapter.assign_room_to_reservation(
                reservation_id, room_number
            )

            return {
                "assignment": assignment_result,
                "room_number": room_number,
                "reservation_id": reservation_id,
                "process_result": process_result,
                "assigned_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to assign room {room_number} to reservation {reservation_id}: {str(e)}")
            raise

    async def get_room_details(self, room_number: str) -> Dict[str, Any]:
        """Get comprehensive room details including pricing and features"""
        
        try:
            # Get basic room info from ERP
            doctype = "Hotel Room" if hasattr(self.adapter, "doctype") else "stock.location"
            room = await self.adapter.read(doctype, room_number)
            
            if not room:
                raise ValueError(f"Room {room_number} not found")

            # Get room features
            room_type = room.get("room_type", "standard")
            features = self.room_features.get(room_type, {})

            # Get current pricing (for today)
            today = datetime.now().strftime("%Y-%m-%d")
            tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            
            pricing_info = await self.pricing_service.calculate_room_price(
                room_type, today, tomorrow, 2
            )

            # Get maintenance schedule
            maintenance_info = await self._get_maintenance_info(room_number)

            return {
                **room,
                "features": features,
                "amenities": features.get("amenities", []),
                "max_occupancy": features.get("max_occupancy", 2),
                "bed_configuration": features.get("bed_configuration", "Queen"),
                "room_size": features.get("room_size", "Medium"),
                "pricing": {
                    "base_rate": pricing_info["average_rate"],
                    "currency": pricing_info["currency"],
                    "per_night_rate": pricing_info["average_rate"]
                },
                "maintenance": maintenance_info,
                "last_updated": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to get room details for {room_number}: {str(e)}")
            raise

    async def get_room_status_summary(self) -> Dict[str, Any]:
        """Get summary of room statuses for dashboard"""
        
        try:
            # Get all rooms
            doctype = "Hotel Room" if hasattr(self.adapter, "doctype") else "stock.location"
            all_rooms = await self.adapter.search(doctype, [], limit=1000)

            # Count by status
            status_counts = {}
            room_type_counts = {}
            
            for room in all_rooms:
                status = room.get("status", "unknown")
                room_type = room.get("room_type", "unknown")
                
                status_counts[status] = status_counts.get(status, 0) + 1
                room_type_counts[room_type] = room_type_counts.get(room_type, 0) + 1

            return {
                "total_rooms": len(all_rooms),
                "status_breakdown": status_counts,
                "room_type_breakdown": room_type_counts,
                "occupancy_rate": self._calculate_occupancy_rate(status_counts),
                "summary_timestamp": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to get room status summary: {str(e)}")
            raise

    # Private helper methods

    async def _execute_step(self, step_name: str, data: Dict[str, Any]) -> Any:
        """Execute specific room management steps"""
        if step_name == "validate_room_status_change":
            return await self._validate_room_status_change(data["data"])
        elif step_name == "update_room_in_erp":
            return {"erp_updated": True}
        elif step_name == "notify_housekeeping":
            return await self._notify_housekeeping(data["data"])
        elif step_name == "schedule_maintenance":
            return await self._schedule_maintenance_for_step(data["data"])
        elif step_name == "validate_room_assignment":
            return await self._validate_room_assignment_step(data["data"])
        elif step_name == "update_reservation_with_room":
            return {"reservation_updated": True}
        elif step_name == "send_assignment_confirmation":
            return await self._send_assignment_confirmation(data["data"])
        else:
            return {"executed": step_name}

    async def _get_current_room_status(self, room_number: str) -> str:
        """Get current room status"""
        try:
            doctype = "Hotel Room" if hasattr(self.adapter, "doctype") else "stock.location"
            room = await self.adapter.read(doctype, room_number)
            return room.get("status", RoomStatus.AVAILABLE.value)
        except:
            return RoomStatus.AVAILABLE.value

    async def _validate_room_status_change(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate room status transition"""
        current_status = data.get("current_status", RoomStatus.AVAILABLE.value)
        new_status = data.get("new_status")
        
        # Define valid transitions
        valid_transitions = {
            RoomStatus.AVAILABLE.value: [RoomStatus.OCCUPIED.value, RoomStatus.RESERVED.value, 
                                        RoomStatus.MAINTENANCE.value, RoomStatus.CLEANING.value],
            RoomStatus.OCCUPIED.value: [RoomStatus.AVAILABLE.value, RoomStatus.CLEANING.value,
                                       RoomStatus.MAINTENANCE.value],
            RoomStatus.CLEANING.value: [RoomStatus.AVAILABLE.value, RoomStatus.INSPECTION.value,
                                      RoomStatus.MAINTENANCE.value],
            RoomStatus.MAINTENANCE.value: [RoomStatus.AVAILABLE.value, RoomStatus.INSPECTION.value],
            RoomStatus.RESERVED.value: [RoomStatus.OCCUPIED.value, RoomStatus.AVAILABLE.value],
            RoomStatus.INSPECTION.value: [RoomStatus.AVAILABLE.value, RoomStatus.CLEANING.value]
        }
        
        if current_status in valid_transitions:
            if new_status in valid_transitions[current_status]:
                return {"valid": True}
        
        return {
            "valid": False,
            "error": f"Invalid status transition from {current_status} to {new_status}"
        }

    async def _validate_room_assignment(
        self,
        room_number: str,
        reservation_id: str
    ) -> Dict[str, Any]:
        """Validate room assignment compatibility"""
        try:
            # Get room details
            doctype = "Hotel Room" if hasattr(self.adapter, "doctype") else "stock.location"
            room = await self.adapter.read(doctype, room_number)
            
            # Get reservation details
            reservation = await self.adapter.read("Hotel Reservation", reservation_id)
            
            # Check if room is available
            if room.get("status") not in [RoomStatus.AVAILABLE.value, RoomStatus.CLEANING.value]:
                return {
                    "valid": False,
                    "error": f"Room {room_number} is not available (status: {room.get('status')})"
                }
            
            # Check if room type matches reservation
            if room.get("room_type") != reservation.get("room_type"):
                return {
                    "valid": False,
                    "error": f"Room type mismatch. Requested: {reservation.get('room_type')}, Available: {room.get('room_type')}"
                }
            
            # Check occupancy compatibility
            total_guests = reservation.get("adults", 0) + reservation.get("children", 0)
            room_max_occupancy = self.room_features.get(room.get("room_type", "standard"), {}).get("max_occupancy", 2)
            
            if total_guests > room_max_occupancy:
                return {
                    "valid": False,
                    "error": f"Room capacity exceeded. Guests: {total_guests}, Max: {room_max_occupancy}"
                }
            
            return {
                "valid": True,
                "room": room,
                "reservation": reservation
            }
            
        except Exception as e:
            return {
                "valid": False,
                "error": f"Validation failed: {str(e)}"
            }

    async def _validate_room_assignment_step(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate room assignment during business process"""
        room_number = data["room_number"]
        reservation_id = data["reservation_id"]
        return await self._validate_room_assignment(room_number, reservation_id)

    async def _trigger_housekeeping_request(self, room_number: str) -> Dict[str, Any]:
        """Trigger housekeeping request for room cleaning"""
        # This would integrate with housekeeping system
        self.logger.info(f"Housekeeping request triggered for room {room_number}")
        return {"housekeeping_requested": True, "room_number": room_number}

    async def _schedule_maintenance(self, room_number: str, reason: Optional[str]) -> Dict[str, Any]:
        """Schedule maintenance for a room"""
        # This would integrate with maintenance system
        scheduled_date = datetime.now() + timedelta(days=1)
        self.logger.info(f"Maintenance scheduled for room {room_number} on {scheduled_date}")
        return {
            "maintenance_scheduled": True,
            "room_number": room_number,
            "scheduled_date": scheduled_date.isoformat(),
            "reason": reason
        }

    async def _schedule_maintenance_for_step(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Schedule maintenance during business process"""
        room_number = data["room_number"]
        reason = data.get("reason")
        return await self._schedule_maintenance(room_number, reason)

    async def _notify_housekeeping(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Notify housekeeping department"""
        room_number = data["room_number"]
        return await self._trigger_housekeeping_request(room_number)

    async def _send_assignment_confirmation(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Send room assignment confirmation"""
        # This would send notifications via notification service
        return {"confirmation_sent": True}

    async def _get_maintenance_info(self, room_number: str) -> Dict[str, Any]:
        """Get maintenance information for a room"""
        # This would integrate with maintenance system
        return {
            "last_maintenance": (datetime.now() - timedelta(days=30)).isoformat(),
            "next_scheduled": (datetime.now() + timedelta(days=30)).isoformat(),
            "maintenance_type": "routine"
        }

    def _calculate_occupancy_rate(self, status_counts: Dict[str, int]) -> float:
        """Calculate occupancy rate from status counts"""
        occupied = status_counts.get(RoomStatus.OCCUPIED.value, 0)
        total_rooms = sum(status_counts.values())
        
        if total_rooms == 0:
            return 0.0
        
        return round((occupied / total_rooms) * 100, 2)

    def _load_room_features(self) -> Dict[str, Dict[str, Any]]:
        """Load room features and amenities by room type"""
        return {
            "standard": {
                "max_occupancy": 2,
                "bed_configuration": "Queen",
                "room_size": "Medium",
                "amenities": ["WiFi", "TV", "Air Conditioning", "Mini Bar"],
                "features": ["City View", "Work Desk"]
            },
            "deluxe": {
                "max_occupancy": 3,
                "bed_configuration": "King",
                "room_size": "Large",
                "amenities": ["WiFi", "TV", "Air Conditioning", "Mini Bar", "Coffee Maker", "Safe"],
                "features": ["City View", "Balcony", "Work Desk", "Sitting Area"]
            },
            "suite": {
                "max_occupancy": 4,
                "bed_configuration": "King + Sofa Bed",
                "room_size": "Extra Large",
                "amenities": ["WiFi", "TV", "Air Conditioning", "Mini Bar", "Coffee Maker", 
                             "Safe", "Kitchenette", "Jacuzzi"],
                "features": ["Ocean View", "Balcony", "Living Room", "Work Desk", "Separate Bedroom"]
            }
        }

    def _load_maintenance_schedule(self) -> Dict[str, Any]:
        """Load maintenance schedule configuration"""
        return {
            "routine_interval_days": 30,
            "deep_clean_interval_days": 90,
            "hvac_maintenance_interval_days": 180,
            "emergency_maintenance_priority": 1
        }