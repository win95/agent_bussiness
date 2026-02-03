# app/services/reservations/group_reservation_service.py
"""
GroupReservationService - Advanced group booking and block management
Handles business blocks, rooming lists, group billing, and master reservation coordination
Integrates with existing reservation service and inventory control
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from dataclasses import dataclass

from services.base.base_business_service import BaseBusinessService

logger = logging.getLogger(__name__)

class BlockStatus(Enum):
    """Business block status enumeration"""
    DRAFT = "draft"
    ACTIVE = "active"
    PARTIAL = "partial"
    RELEASED = "released"
    EXPIRED = "expired"
    CANCELLED = "cancelled"

class BlockType(Enum):
    """Business block type enumeration"""
    CORPORATE = "corporate"
    TOUR_GROUP = "tour_group"
    CONFERENCE = "conference"
    WEDDING = "wedding"
    SPORTS_TEAM = "sports_team"
    GOVERNMENT = "government"
    OTHER = "other"

@dataclass
class BlockRequest:
    """Business block creation request"""
    block_name: str
    group_name: str
    contact_person: str
    contact_email: str
    contact_phone: str
    block_type: BlockType
    room_type: str
    room_count: int
    checkin_date: str
    checkout_date: str
    rate_per_room: float
    currency: str = "USD"
    cut_off_date: Optional[str] = None
    payment_terms: str = "direct_bill"
    commission_rate: float = 0.0
    special_instructions: Optional[str] = None
    guaranteed_rooms: int = 0
    release_back_days: int = 30

@dataclass
class RoomingListEntry:
    """Individual guest entry in rooming list"""
    block_id: str
    guest_name: str
    guest_email: str
    guest_phone: str
    room_type: str
    adults: int = 2
    children: int = 0
    special_requests: Optional[str] = None
    dietary_requirements: Optional[str] = None
    accessibility_needs: Optional[str] = None
    arrival_time: Optional[str] = None
    departure_time: Optional[str] = None
    room_number: Optional[str] = None
    room_rate: float = 0.0

@dataclass
class BlockAmendment:
    """Block modification request"""
    block_id: str
    amendment_type: str  # increase, decrease, extend, rate_change
    amendment_data: Dict[str, Any]
    reason: str
    requested_by: str
    request_date: Optional[str] = None

class GroupReservationService(BaseBusinessService):
    """Advanced group reservation management service"""

    def __init__(self):
        super().__init__("group_reservations")
        self.block_policies = self._load_block_policies()
        self.rooming_templates = self._load_rooming_templates()

    async def get_service_config(self) -> Dict[str, Any]:
        """Get group reservation service configuration"""
        return {
            "auto_block_creation": True,
            "require_payment_guarantee": False,
            "default_cut_off_days": 30,
            "max_block_rooms": 500,
            "rooming_list_required": True,
            "block_expiry_notification": True,
            "pickup_tracking": True
        }

    async def validate_business_rules(self, operation: str, data: Dict) -> tuple[bool, Optional[str]]:
        """Validate group reservation business rules"""
        
        if operation == "create_block":
            # Validate block request
            try:
                checkin = datetime.strptime(data["checkin_date"], "%Y-%m-%d")
                checkout = datetime.strptime(data["checkout_date"], "%Y-%m-%d")
                
                if checkout <= checkin:
                    return False, "Check-out date must be after check-in date"
                
                lead_time = (checkin - datetime.now()).days
                if lead_time < 7:
                    return False, "Blocks must be created at least 7 days in advance"
                    
                if (checkout - checkin).days > 365:
                    return False, "Maximum block duration is 365 days"
                    
            except ValueError:
                return False, "Invalid date format. Use YYYY-MM-DD"

            # Validate room count
            if data.get("room_count", 0) <= 0:
                return False, "Room count must be greater than 0"
            
            if data.get("room_count", 0) > 500:
                return False, "Maximum 500 rooms per block"

            # Validate contact information
            if not data.get("contact_person"):
                return False, "Contact person is required"
            
            if not data.get("contact_email") and not data.get("contact_phone"):
                return False, "Either contact email or phone number is required"

            # Validate rates
            if data.get("rate_per_room", 0) <= 0:
                return False, "Room rate must be greater than 0"

        elif operation == "modify_block":
            block_id = data.get("block_id")
            if not block_id:
                return False, "Block ID is required for modification"

        elif operation == "create_rooming_list":
            block_id = data.get("block_id")
            if not block_id:
                return False, "Block ID is required for rooming list"

            guest_entries = data.get("guest_entries", [])
            if not guest_entries:
                return False, "At least one guest entry is required"

        return True, None

    async def create_business_block(self, request: BlockRequest) -> Dict[str, Any]:
        """Create new business block with availability validation"""
        
        try:
            # Validate request
            request_data = {
                "block_name": request.block_name,
                "group_name": request.group_name,
                "contact_person": request.contact_person,
                "contact_email": request.contact_email,
                "contact_phone": request.contact_phone,
                "room_type": request.room_type,
                "room_count": request.room_count,
                "checkin_date": request.checkin_date,
                "checkout_date": request.checkout_date,
                "rate_per_room": request.rate_per_room,
                "block_type": request.block_type.value
            }

            is_valid, error_message = await self.validate_business_rules("create_block", request_data)
            if not is_valid:
                return {
                    "success": False,
                    "error": error_message,
                    "error_code": "VALIDATION_FAILED"
                }

            # Check availability for block dates
            inventory_service = await self._get_inventory_service()
            availability = await inventory_service.check_block_availability(
                request.room_type,
                request.checkin_date,
                request.checkout_date,
                request.room_count
            )

            if not availability["available"]:
                return {
                    "success": False,
                    "error": "Insufficient availability for requested block",
                    "error_code": "NO_AVAILABILITY",
                    "available_rooms": availability.get("available_rooms", 0),
                    "alternatives": availability.get("alternatives", [])
                }

            # Create block in ERP system
            block_data = {
                "block_name": request.block_name,
                "group_name": request.group_name,
                "contact_person": request.contact_person,
                "contact_email": request.contact_email,
                "contact_phone": request.contact_phone,
                "block_type": request.block_type.value,
                "room_type": request.room_type,
                "room_count": request.room_count,
                "rooms_picked_up": 0,
                "checkin_date": request.checkin_date,
                "checkout_date": request.checkout_date,
                "rate_per_room": request.rate_per_room,
                "currency": request.currency,
                "cut_off_date": request.cut_off_date or self._calculate_cut_off_date(
                    request.checkin_date, request.release_back_days
                ),
                "payment_terms": request.payment_terms,
                "commission_rate": request.commission_rate,
                "guaranteed_rooms": request.guaranteed_rooms,
                "special_instructions": request.special_instructions,
                "status": BlockStatus.DRAFT.value,
                "created_at": datetime.utcnow().isoformat()
            }

            # Try to use specialized block method if available
            if hasattr(self.adapter, 'create_business_block'):
                block_result = await self.adapter.create_business_block(block_data)
            else:
                # Fallback to generic create with block document type
                block_result = await self.adapter.create("Business Block", block_data)

            # Block rooms from inventory
            await inventory_service.block_rooms_for_group(
                request.room_type,
                request.room_count,
                request.checkin_date,
                request.checkout_date,
                block_result.get("name", block_result.get("id"))
            )

            # Activate block if all systems ready
            block_update_data = {
                "status": BlockStatus.ACTIVE.value,
                "activated_at": datetime.utcnow().isoformat()
            }

            activated_block = await self.adapter.update(
                "Business Block", 
                block_result.get("name", block_result.get("id")), 
                block_update_data
            )

            # Calculate block revenue projection
            total_nights = (datetime.strptime(request.checkout_date, "%Y-%m-%d") - 
                            datetime.strptime(request.checkin_date, "%Y-%m-%d")).days
            projected_revenue = request.room_count * total_nights * request.rate_per_room

            return {
                "success": True,
                "block_id": block_result.get("name", block_result.get("id")),
                "block_details": activated_block,
                "status": BlockStatus.ACTIVE.value,
                "created_at": datetime.utcnow().isoformat(),
                "projected_revenue": projected_revenue,
                "total_nights": total_nights,
                "revenue_projection": {
                    "gross_revenue": projected_revenue,
                    "commission_amount": projected_revenue * (request.commission_rate / 100),
                    "net_revenue": projected_revenue * (1 - request.commission_rate / 100)
                }
            }

        except Exception as e:
            self.logger.error(f"Failed to create business block: {str(e)}")
            raise

    async def modify_block(self, block_id: str, amendment: BlockAmendment) -> Dict[str, Any]:
        """Modify existing block with audit trail"""
        
        try:
            # Get current block details
            current_block = await self._get_block_details(block_id)
            if not current_block:
                return {
                    "success": False,
                    "error": "Block not found",
                    "error_code": "BLOCK_NOT_FOUND"
                }

            # Check if modification is allowed
            if current_block["status"] in [BlockStatus.CANCELLED.value, BlockStatus.EXPIRED.value]:
                return {
                    "success": False,
                    "error": f"Cannot modify block with status: {current_block['status']}",
                    "error_code": "INVALID_STATUS"
                }

            # Process amendment based on type
            amendment_data = amendment.amendment_data
            update_data = {
                "last_amended_at": datetime.utcnow().isoformat(),
                "last_amended_by": amendment.requested_by,
                "amendment_history": current_block.get("amendment_history", [])
            }

            inventory_service = await self._get_inventory_service()

            if amendment.amendment_type == "increase":
                # Increase room count
                additional_rooms = amendment_data.get("room_count", 0)
                new_total = current_block["room_count"] + additional_rooms
                
                # Check availability for additional rooms
                availability = await inventory_service.check_block_availability(
                    current_block["room_type"],
                    current_block["checkin_date"],
                    current_block["checkout_date"],
                    additional_rooms,
                    exclude_block_id=block_id
                )

                if not availability["available"]:
                    return {
                        "success": False,
                        "error": "Insufficient availability for block increase",
                        "error_code": "INCREASE_NO_AVAILABILITY",
                        "available_rooms": availability.get("available_rooms", 0)
                    }

                update_data["room_count"] = new_total
                
                # Block additional rooms
                await inventory_service.block_rooms_for_group(
                    current_block["room_type"],
                    additional_rooms,
                    current_block["checkin_date"],
                    current_block["checkout_date"],
                    block_id
                )

            elif amendment.amendment_type == "decrease":
                # Decrease room count
                rooms_to_release = amendment_data.get("room_count", 0)
                new_total = max(0, current_block["room_count"] - rooms_to_release)
                
                if rooms_to_release > current_block["rooms_picked_up"]:
                    return {
                        "success": False,
                        "error": "Cannot release more rooms than already picked up",
                        "error_code": "EXCESSIVE_DECREASE"
                    }

                update_data["room_count"] = new_total
                update_data["rooms_released"] = rooms_to_release
                
                # Release rooms back to inventory
                await inventory_service.release_rooms_from_block(
                    current_block["room_type"],
                    rooms_to_release,
                    current_block["checkin_date"],
                    current_block["checkout_date"],
                    block_id
                )

            elif amendment.amendment_type == "extend":
                # Extend block dates
                new_checkout = amendment_data.get("new_checkout_date")
                if not new_checkout:
                    return {
                        "success": False,
                        "error": "New checkout date required for extension",
                        "error_code": "MISSING_EXTENSION_DATE"
                    }

                # Check availability for extension period
                current_checkout = datetime.strptime(current_block["checkout_date"], "%Y-%m-%d")
                extension_start = current_checkout.strftime("%Y-%m-%d")
                
                availability = await inventory_service.check_block_availability(
                    current_block["room_type"],
                    extension_start,
                    new_checkout,
                    current_block["room_count"],
                    exclude_block_id=block_id
                )

                if not availability["available"]:
                    return {
                        "success": False,
                        "error": "No availability for block extension",
                        "error_code": "EXTENSION_NO_AVAILABILITY"
                    }

                update_data["checkout_date"] = new_checkout
                
                # Block additional rooms for extension period
                await inventory_service.block_rooms_for_group(
                    current_block["room_type"],
                    current_block["room_count"],
                    extension_start,
                    new_checkout,
                    block_id
                )

            elif amendment.amendment_type == "rate_change":
                # Update room rates
                new_rate = amendment_data.get("new_rate_per_room")
                if new_rate <= 0:
                    return {
                        "success": False,
                        "error": "New rate must be greater than 0",
                        "error_code": "INVALID_RATE"
                    }

                update_data["rate_per_room"] = new_rate
                update_data["rate_changed_at"] = datetime.utcnow().isoformat()

            else:
                return {
                    "success": False,
                    "error": f"Unknown amendment type: {amendment.amendment_type}",
                    "error_code": "UNKNOWN_AMENDMENT"
                }

            # Add amendment to history
            amendment_record = {
                "amendment_type": amendment.amendment_type,
                "amendment_data": amendment_data,
                "reason": amendment.reason,
                "requested_by": amendment.requested_by,
                "request_date": amendment.request_date or datetime.utcnow().isoformat(),
                "processed_at": datetime.utcnow().isoformat()
            }
            
            update_data["amendment_history"].append(amendment_record)
            update_data["amendments_count"] = len(update_data["amendment_history"])

            # Update block status if needed
            if new_total == 0 and amendment.amendment_type == "decrease":
                update_data["status"] = BlockStatus.RELEASED.value
            elif new_total < current_block["room_count"]:
                update_data["status"] = BlockStatus.PARTIAL.value

            # Apply updates
            updated_block = await self.adapter.update("Business Block", block_id, update_data)

            return {
                "success": True,
                "block_id": block_id,
                "amendment_type": amendment.amendment_type,
                "updated_block": updated_block,
                "amendment_processed_at": datetime.utcnow().isoformat(),
                "previous_status": current_block["status"],
                "new_status": updated_block.get("status", current_block["status"])
            }

        except Exception as e:
            self.logger.error(f"Failed to modify block {block_id}: {str(e)}")
            raise

    async def create_rooming_list(self, block_id: str, guest_entries: List[RoomingListEntry]) -> Dict[str, Any]:
        """Create rooming list for business block"""
        
        try:
            # Validate request
            request_data = {
                "block_id": block_id,
                "guest_entries": guest_entries
            }

            is_valid, error_message = await self.validate_business_rules("create_rooming_list", request_data)
            if not is_valid:
                return {
                    "success": False,
                    "error": error_message,
                    "error_code": "VALIDATION_FAILED"
                }

            # Get block details
            block_details = await self._get_block_details(block_id)
            if not block_details:
                return {
                    "success": False,
                    "error": "Block not found",
                    "error_code": "BLOCK_NOT_FOUND"
                }

            # Validate against block capacity
            if len(guest_entries) > block_details["room_count"]:
                return {
                    "success": False,
                    "error": "Guest entries exceed block room count",
                    "error_code": "EXCEEDS_BLOCK_CAPACITY",
                    "guest_entries": len(guest_entries),
                    "block_rooms": block_details["room_count"]
                }

            reservation_service = await self._get_reservation_service()
            created_reservations = []
            failed_entries = []

            for entry in guest_entries:
                try:
                    # Create individual reservation for each guest
                    from services.reservations.reservation_service import ReservationRequest
                    reservation_request = ReservationRequest(
                        guest_name=entry.guest_name,
                        guest_email=entry.guest_email,
                        guest_phone=entry.guest_phone,
                        room_type=entry.room_type or block_details["room_type"],
                        checkin_date=block_details["checkin_date"],
                        checkout_date=block_details["checkout_date"],
                        adults=entry.adults,
                        children=entry.children,
                        special_requests=entry.special_requests,
                        source="group_booking"
                    )

                    reservation = await reservation_service.create_reservation(reservation_request)

                    created_reservations.append({
                        "guest_name": entry.guest_name,
                        "reservation_id": reservation["reservation"]["name"],
                        "room_number": None,  # Will be assigned at check-in
                        "status": "confirmed"
                    })

                except Exception as e:
                    failed_entries.append({
                        "guest_name": entry.guest_name,
                        "error": str(e),
                        "entry": entry
                    })

            # Update block with rooming list info
            rooming_list_data = {
                "rooming_list_created_at": datetime.utcnow().isoformat(),
                "total_guests": len(guest_entries),
                "successful_reservations": len(created_reservations),
                "failed_entries": len(failed_entries),
                "rooms_picked_up": len(created_reservations),
                "pickup_percentage": (len(created_reservations) / len(guest_entries)) * 100 if guest_entries else 0
            }

            # Update block status
            if len(created_reservations) == block_details["room_count"]:
                rooming_list_data["status"] = BlockStatus.PARTIAL.value  # Partial until check-in
            
            await self.adapter.update("Business Block", block_id, rooming_list_data)

            return {
                "success": True,
                "block_id": block_id,
                "rooming_list": {
                    "total_entries": len(guest_entries),
                    "successful_reservations": len(created_reservations),
                    "failed_entries": len(failed_entries),
                    "reservations": created_reservations,
                    "failed_guests": failed_entries,
                    "pickup_rate": rooming_list_data["pickup_percentage"]
                },
                "created_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to create rooming list for {block_id}: {str(e)}")
            raise

    async def get_block_summary(self, block_id: str) -> Dict[str, Any]:
        """Get comprehensive block summary with analytics"""
        
        try:
            # Get block details
            block_details = await self._get_block_details(block_id)
            if not block_details:
                return {
                    "success": False,
                    "error": "Block not found",
                    "error_code": "BLOCK_NOT_FOUND"
                }

            # Get all reservations associated with block
            reservation_service = await self._get_reservation_service()
            doctype = "Hotel Reservation" if hasattr(reservation_service.adapter, "doctype") else "sale.sale"
            block_reservations = await reservation_service.adapter.search(doctype, [
                ["group_block_id", "=", block_id]
            ])

            # Calculate metrics
            total_revenue = sum(res.get("total_amount", 0) for res in block_reservations)
            checked_in_count = sum(1 for res in block_reservations if res.get("status") == "checked_in")
            cancelled_count = sum(1 for res in block_reservations if res.get("status") == "cancelled")

            # Calculate pickup rate
            pickup_rate = 0
            if block_details.get("room_count", 0) > 0:
                pickup_rate = (len(block_reservations) / block_details["room_count"]) * 100

            # Project vs actual comparison
            projected_revenue = block_details.get("projected_revenue", 0)
            revenue_achievement = (total_revenue / projected_revenue * 100) if projected_revenue > 0 else 0

            # Room type breakdown
            room_type_breakdown = {}
            for res in block_reservations:
                room_type = res.get("room_type", "unknown")
                room_type_breakdown[room_type] = room_type_breakdown.get(room_type, 0) + 1

            # Guest statistics
            total_guests = sum(res.get("adults", 0) + res.get("children", 0) for res in block_reservations)
            average_occupancy = total_guests / len(block_reservations) if block_reservations else 0

            summary = {
                "block_details": block_details,
                "performance_metrics": {
                    "total_reservations": len(block_reservations),
                    "checked_in_guests": checked_in_count,
                    "cancelled_reservations": cancelled_count,
                    "pickup_rate": round(pickup_rate, 2),
                    "revenue_achievement": round(revenue_achievement, 2)
                },
                "revenue_analysis": {
                    "total_revenue": total_revenue,
                    "projected_revenue": projected_revenue,
                    "revenue_variance": total_revenue - projected_revenue,
                    "average_revenue_per_room": total_revenue / len(block_reservations) if block_reservations else 0,
                    "average_rate_per_night": total_revenue / (len(block_reservations) * block_details.get("total_nights", 1)) if block_reservations else 0
                },
                "guest_statistics": {
                    "total_guests": total_guests,
                    "average_occupancy_per_room": round(average_occupancy, 1),
                    "room_type_distribution": room_type_breakdown
                },
                "status_tracking": {
                    "draft_reservations": sum(1 for res in block_reservations if res.get("status") == "draft"),
                    "confirmed_reservations": sum(1 for res in block_reservations if res.get("status") == "confirmed"),
                    "pending_checkins": sum(1 for res in block_reservations if res.get("status") == "confirmed")
                }
            }

            return {
                "success": True,
                "block_id": block_id,
                "summary": summary,
                "generated_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to generate block summary for {block_id}: {str(e)}")
            raise

    async def release_block(self, block_id: str, force: bool = False) -> Dict[str, Any]:
        """Release entire block back to inventory"""
        
        try:
            # Get block details
            current_block = await self._get_block_details(block_id)
            if not current_block:
                return {
                    "success": False,
                    "error": "Block not found",
                    "error_code": "BLOCK_NOT_FOUND"
                }

            # Check if force release is required
            if not force:
                reservation_service = await self._get_reservation_service()
                block_reservations = await reservation_service.search_reservations([
                    ["group_block_id", "=", block_id],
                    ["status", "in", ["confirmed", "checked_in"]]
                ])

                if block_reservations:
                    return {
                        "success": False,
                        "error": "Block has active reservations. Use force=True to override.",
                        "error_code": "BLOCK_HAS_RESERVATIONS",
                        "active_reservations": len(block_reservations)
                    }

            # Update block status
            update_data = {
                "status": BlockStatus.RELEASED.value,
                "released_at": datetime.utcnow().isoformat(),
                "released_rooms": current_block.get("rooms_picked_up", 0),
                "release_reason": "Manual release" if not force else "Force release"
            }

            released_block = await self.adapter.update("Business Block", block_id, update_data)

            # Release all rooms to inventory
            inventory_service = await self._get_inventory_service()
            await inventory_service.release_all_block_rooms(
                current_block["room_type"],
                current_block["room_count"],
                current_block["checkin_date"],
                current_block["checkout_date"],
                block_id
            )

            return {
                "success": True,
                "block_id": block_id,
                "rooms_released": current_block.get("room_count", 0),
                "released_block": released_block,
                "released_at": datetime.utcnow().isoformat(),
                "force_release": force,
                "inventory_released": True
            }

        except Exception as e:
            self.logger.error(f"Failed to release block {block_id}: {str(e)}")
            raise

    async def get_block_analytics(self, filters: Optional[Dict] = None) -> Dict[str, Any]:
        """Get comprehensive block analytics and insights"""
        
        try:
            # Default filters
            search_filters = filters or {}
            
            # Get all blocks matching filters
            block_filters = []
            if search_filters.get("group_name"):
                block_filters.append(["group_name", "like", f"%{search_filters['group_name']}%"])
            if search_filters.get("status"):
                block_filters.append(["status", "=", search_filters['status']])
            if search_filters.get("date_range"):
                date_range = search_filters["date_range"]
                block_filters.extend([
                    ["checkin_date", ">=", date_range["start"]],
                    ["checkout_date", "<=", date_range["end"]]
                ])

            blocks = await self.adapter.search("Business Block", block_filters)

            # Calculate analytics
            total_blocks = len(blocks)
            total_rooms = sum(block.get("room_count", 0) for block in blocks)
            total_projected_revenue = sum(block.get("projected_revenue", 0) for block in blocks)

            # Status breakdown
            status_breakdown = {}
            block_type_breakdown = {}
            
            for block in blocks:
                status = block.get("status", "unknown")
                block_type = block.get("block_type", "unknown")
                
                status_breakdown[status] = status_breakdown.get(status, 0) + 1
                block_type_breakdown[block_type] = block_type_breakdown.get(block_type, 0) + 1

            # Performance metrics
            active_blocks = [b for b in blocks if b.get("status") == BlockStatus.ACTIVE.value]
            completed_blocks = [b for b in blocks if b.get("status") == BlockStatus.RELEASED.value]

            # Average metrics
            avg_rooms_per_block = total_rooms / total_blocks if total_blocks > 0 else 0
            avg_revenue_per_block = total_projected_revenue / total_blocks if total_blocks > 0 else 0

            # Top performers
            top_groups_by_rooms = sorted(
                [(b.get("group_name"), b.get("room_count", 0)) for b in blocks],
                key=lambda x: x[1], reverse=True
            )[:5]

            top_groups_by_revenue = sorted(
                [(b.get("group_name"), b.get("projected_revenue", 0)) for b in blocks],
                key=lambda x: x[1], reverse=True
            )[:5]

            return {
                "success": True,
                "analytics": {
                    "overview": {
                        "total_blocks": total_blocks,
                        "total_rooms": total_rooms,
                        "total_projected_revenue": total_projected_revenue,
                        "active_blocks": len(active_blocks),
                        "completed_blocks": len(completed_blocks)
                    },
                    "performance": {
                        "average_rooms_per_block": round(avg_rooms_per_block, 1),
                        "average_revenue_per_block": round(avg_revenue_per_block, 2),
                        "completion_rate": (len(completed_blocks) / total_blocks * 100) if total_blocks > 0 else 0
                    },
                    "breakdowns": {
                        "by_status": status_breakdown,
                        "by_block_type": block_type_breakdown
                    },
                    "top_performers": {
                        "by_rooms": top_groups_by_rooms,
                        "by_revenue": top_groups_by_revenue
                    }
                },
                "filters_applied": search_filters,
                "generated_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Failed to generate block analytics: {str(e)}")
            raise

    # ==================== HELPER METHODS ====================

    def _load_block_policies(self) -> Dict[str, Any]:
        """Load business block policies and rules"""
        return {
            "minimum_lead_time_days": 7,
            "maximum_block_duration_days": 365,
            "maximum_rooms_per_block": 500,
            "cut_off_days_default": 30,
            "require_payment_guarantee": False,
            "auto_release_on_cutoff": True,
            "modification_restrictions": {
                "no_changes_within": 48,  # hours
                "require_approval_for": {
                    "increase_percentage": 20,
                    "rate_decrease_percentage": 15
                }
            }
        }

    def _load_rooming_templates(self) -> Dict[str, List[str]]:
        """Load rooming list templates for different block types"""
        return {
            "corporate": [
                "guest_name, guest_email, room_type, special_requests",
                "guest_name, room_type, adults, children"
            ],
            "tour_group": [
                "guest_name, passport_number, nationality, room_type, dietary_requirements",
                "guest_name, room_type, arrival_time, departure_time"
            ],
            "conference": [
                "guest_name, company, room_type, checkin_date, checkout_date",
                "guest_name, title, room_type, special_requests"
            ],
            "wedding": [
                "guest_name, room_type, checkin_date, checkout_date, plus_one",
                "guest_name, room_type, dietary_requirements, accessibility_needs"
            ]
        }

    def _calculate_cut_off_date(self, checkin_date: str, release_back_days: int) -> str:
        """Calculate cut-off date for block"""
        try:
            checkin = datetime.strptime(checkin_date, "%Y-%m-%d")
            cut_off = checkin - timedelta(days=release_back_days)
            return cut_off.strftime("%Y-%m-%d")
        except ValueError:
            return checkin_date  # Fallback to checkin date

    async def _get_block_details(self, block_id: str) -> Optional[Dict[str, Any]]:
        """Get block details from ERP system"""
        try:
            doctype = "Business Block"
            return await self.adapter.read(doctype, block_id)
        except Exception as e:
            self.logger.error(f"Failed to get block details for {block_id}: {str(e)}")
            return None

    async def _get_reservation_service(self):
        """Get reservation service instance"""
        from services.base.service_registry import get_reservation_service
        return await get_reservation_service()

    async def _get_inventory_service(self):
        """Get inventory service instance"""
        from services.base.service_registry import get_inventory_service
        return await get_inventory_service()