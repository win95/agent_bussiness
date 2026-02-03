# app/services/inventory/inventory_control_service.py
"""
InventoryControlService - Advanced inventory management and yield optimization
Handles room availability, overbooking controls, channel synchronization, and demand forecasting
Integrates with reservation service for real-time inventory updates
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from dataclasses import dataclass
from collections import defaultdict

from services.base.base_business_service import BaseBusinessService

logger = logging.getLogger(__name__)

class InventoryStatus(Enum):
    """Room inventory status enumeration"""
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    OUT_OF_ORDER = "out_of_order"
    MAINTENANCE = "maintenance"
    BLOCKED = "blocked"
    RESERVED = "reserved"
    CLEANING = "cleaning"
    INSPECTION = "inspection"

class OverbookingStrategy(Enum):
    """Overbooking strategy enumeration"""
    PERCENTAGE = "percentage"
    FIXED = "fixed"
    HISTORICAL = "historical"
    SEASONAL = "seasonal"
    DYNAMIC = "dynamic"

@dataclass
class InventoryControl:
    """Inventory control configuration for room type"""
    room_type: str
    total_rooms: int
    available_rooms: int
    occupied_rooms: int
    blocked_rooms: int
    maintenance_rooms: int
    overbooking_limit: int
    overbooking_strategy: OverbookingStrategy
    minimum_sellable: int
    stop_sell_threshold: int
    channel_allocation: Dict[str, int]
    last_updated: str

@dataclass
class AvailabilityRequest:
    """Room availability search request"""
    room_type: str
    checkin_date: str
    checkout_date: str
    occupancy: int = 2
    exclude_reservation_id: Optional[str] = None
    exclude_block_id: Optional[str] = None
    channel: Optional[str] = None

@dataclass
class AvailabilityResult:
    """Room availability search result"""
    available: bool
    available_rooms: int
    total_rooms: int
    daily_breakdown: Dict[str, Dict[str, int]]
    alternatives: List[Dict[str, Any]]
    pricing_impact: Dict[str, float]
    restrictions: List[str]
    confidence_score: float

@dataclass
class OverbookingConfig:
    """Overbooking configuration settings"""
    strategy: OverbookingStrategy
    percentage_limit: float = 10.0
    fixed_limit: int = 2
    no_show_rate: float = 5.0
    seasonal_adjustments: Dict[str, float] = None
    enable_dynamic: bool = True
    forecast_days: int = 30

class InventoryControlService(BaseBusinessService):
    """Advanced inventory control and yield management service"""

    def __init__(self):
        super().__init__("inventory_control")
        self.inventory_cache = {}
        self.pricing_service = None
        self.overbooking_configs = {}
        self.load_default_inventory_controls()

    async def get_service_config(self) -> Dict[str, Any]:
        """Get inventory control service configuration"""
        return {
            "real_time_updates": True,
            "cache_duration_minutes": 5,
            "auto_replenishment": True,
            "yield_management_enabled": True,
            "overbooking_enabled": True,
            "forecasting_enabled": True,
            "channel_sync_enabled": True
        }

    async def validate_business_rules(self, operation: str, data: Dict) -> tuple[bool, Optional[str]]:
        """Validate inventory control business rules"""
        
        if operation == "update_inventory_control":
            room_type = data.get("room_type")
            if not room_type:
                return False, "Room type is required"
            
            total_rooms = data.get("total_rooms", 0)
            if total_rooms <= 0:
                return False, "Total rooms must be greater than 0"

        elif operation == "set_overbooking":
            strategy = data.get("strategy")
            if not strategy:
                return False, "Overbooking strategy is required"
            
            if strategy == "percentage":
                percentage = data.get("percentage", 0)
                if percentage < 0 or percentage > 50:
                    return False, "Percentage overbooking must be between 0 and 50"
            
            elif strategy == "fixed":
                fixed_limit = data.get("fixed_limit", 0)
                if fixed_limit < 0:
                    return False, "Fixed overbooking limit must be non-negative"

        return True, None

    async def check_block_availability(
        self,
        room_type: str,
        checkin_date: str,
        checkout_date: str,
        room_count: int,
        exclude_block_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Check availability for block booking"""
        
        try:
            # Get inventory control for room type
            inventory = await self._get_inventory_control(room_type)
            if not inventory:
                return {
                    "success": False,
                    "error": f"Room type {room_type} not found",
                    "error_code": "ROOM_TYPE_NOT_FOUND"
                }

            # Calculate date range
            try:
                checkin = datetime.strptime(checkin_date, "%Y-%m-%d")
                checkout = datetime.strptime(checkout_date, "%Y-%m-%d")
                date_range = self._generate_date_range(checkin, checkout)
            except ValueError:
                return {
                    "success": False,
                    "error": "Invalid date format. Use YYYY-MM-DD",
                    "error_code": "INVALID_DATE_FORMAT"
                }

            # Get current inventory state for date range
            daily_inventory = await self._get_daily_inventory(
                room_type, date_range, exclude_block_id
            )

            # Find minimum availability across all dates
            min_available = min(
                day["available_rooms"] for day in daily_inventory.values()
            )

            # Check if we have enough rooms for the block
            available = min_available >= room_count

            # Generate alternatives if not available
            alternatives = []
            if not available:
                alternatives = await self._get_block_alternatives(
                    room_type, checkin_date, checkout_date, room_count
                )

            return {
                "success": True,
                "available": available,
                "available_rooms": min_available,
                "requested_rooms": room_count,
                "shortfall": max(0, room_count - min_available) if not available else 0,
                "daily_breakdown": daily_inventory,
                "alternatives": alternatives,
                "checked_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Block availability check failed: {str(e)}")
            raise

    async def update_inventory_control(
        self,
        room_type: str,
        updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update inventory control settings"""
        
        try:
            # Validate request
            is_valid, error_message = await self.validate_business_rules("update_inventory_control", updates)
            if not is_valid:
                return {
                    "success": False,
                    "error": error_message,
                    "error_code": "VALIDATION_FAILED"
                }

            # Get current inventory control
            current = await self._get_inventory_control(room_type)
            if not current:
                return {
                    "success": False,
                    "error": f"Room type {room_type} not found",
                    "error_code": "ROOM_TYPE_NOT_FOUND"
                }

            # Apply updates
            updated_inventory = {**current, **updates}
            updated_inventory["last_updated"] = datetime.utcnow().isoformat()

            # Validate updated inventory
            validation_result = await self._validate_inventory_logic(updated_inventory)
            if not validation_result["valid"]:
                return {
                    "success": False,
                    "error": validation_result["error"],
                    "error_code": "INVENTORY_VALIDATION_FAILED"
                }

            # Save to ERP system
            if hasattr(self.adapter, 'update_inventory_control'):
                result = await self.adapter.update_inventory_control(room_type, updated_inventory)
            else:
                # Fallback to generic update
                result = await self.adapter.update("Inventory Control", room_type, updated_inventory)

            # Clear cache
            self.inventory_cache.pop(room_type, None)

            return {
                "success": True,
                "room_type": room_type,
                "previous_inventory": current,
                "updated_inventory": updated_inventory,
                "changes": updates,
                "updated_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Inventory update failed for {room_type}: {str(e)}")
            raise

    async def set_overbooking_control(
        self,
        room_type: str,
        config: OverbookingConfig
    ) -> Dict[str, Any]:
        """Configure overbooking controls"""
        
        try:
            # Validate configuration
            validation_data = {
                "room_type": room_type,
                "strategy": config.strategy.value,
                "percentage": config.percentage_limit,
                "fixed_limit": config.fixed_limit
            }

            is_valid, error_message = await self.validate_business_rules("set_overbooking", validation_data)
            if not is_valid:
                return {
                    "success": False,
                    "error": error_message,
                    "error_code": "OVERBOOKING_VALIDATION_FAILED"
                }

            # Get current inventory control
            inventory = await self._get_inventory_control(room_type)
            if not inventory:
                return {
                    "success": False,
                    "error": f"Room type {room_type} not found",
                    "error_code": "ROOM_TYPE_NOT_FOUND"
                }

            # Calculate overbooking limit based on strategy
            overbooking_limit = await self._calculate_overbooking_limit(
                inventory["total_rooms"], config
            )

            # Update inventory control with overbooking settings
            updates = {
                "overbooking_strategy": config.strategy.value,
                "overbooking_limit": overbooking_limit,
                "overbooking_enabled": True,
                "overbooking_config": {
                    "strategy": config.strategy.value,
                    "percentage_limit": config.percentage_limit,
                    "fixed_limit": config.fixed_limit,
                    "no_show_rate": config.no_show_rate,
                    "seasonal_adjustments": config.seasonal_adjustments,
                    "enable_dynamic": config.enable_dynamic,
                    "forecast_days": config.forecast_days
                }
            }

            result = await self.update_inventory_control(room_type, updates)

            if result["success"]:
                result["overbooking_details"] = {
                    "calculated_limit": overbooking_limit,
                    "strategy": config.strategy.value,
                    "configuration": updates["overbooking_config"]
                }

            return result

        except Exception as e:
            self.logger.error(f"Overbooking control setup failed for {room_type}: {str(e)}")
            raise

    async def get_inventory_analytics(
        self,
        filters: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Get comprehensive inventory analytics and insights"""
        
        try:
            # Get all inventory controls
            inventory_list = await self.adapter.search("Inventory Control", filters or [])
            
            # Calculate overall metrics
            total_room_types = len(inventory_list)
            total_rooms = sum(inv.get("total_rooms", 0) for inv in inventory_list)
            total_available = sum(inv.get("available_rooms", 0) for inv in inventory_list)
            total_occupied = sum(inv.get("occupied_rooms", 0) for inv in inventory_list)
            total_blocked = sum(inv.get("blocked_rooms", 0) for inv in inventory_list)

            # Calculate utilization rates
            overall_utilization = (total_occupied / total_rooms * 100) if total_rooms > 0 else 0
            availability_rate = (total_available / total_rooms * 100) if total_rooms > 0 else 0

            # Room type breakdown
            room_type_breakdown = {}
            for inv in inventory_list:
                room_type = inv.get("room_type", "unknown")
                utilization = (inv.get("occupied_rooms", 0) / inv.get("total_rooms", 1) * 100)
                
                room_type_breakdown[room_type] = {
                    "total_rooms": inv.get("total_rooms", 0),
                    "available_rooms": inv.get("available_rooms", 0),
                    "occupied_rooms": inv.get("occupied_rooms", 0),
                    "utilization_rate": round(utilization, 2),
                    "overbooking_limit": inv.get("overbooking_limit", 0),
                    "overbooking_enabled": inv.get("overbooking_enabled", False)
                }

            # Identify bottlenecks and opportunities
            low_availability_types = [
                inv["room_type"] for inv in inventory_list
                if inv.get("available_rooms", 0) <= 2
            ]
            
            high_utilization_types = [
                inv["room_type"] for inv in inventory_list
                if inv.get("occupied_rooms", 0) / inv.get("total_rooms", 1) >= 0.9
            ]

            # Performance trends (last 30 days)
            trend_data = await self._calculate_inventory_trends(inventory_list)

            return {
                "success": True,
                "analytics": {
                    "overview": {
                        "total_room_types": total_room_types,
                        "total_rooms": total_rooms,
                        "total_available": total_available,
                        "total_occupied": total_occupied,
                        "total_blocked": total_blocked,
                        "overall_utilization_rate": round(overall_utilization, 2),
                        "overall_availability_rate": round(availability_rate, 2)
                    },
                    "room_type_breakdown": room_type_breakdown,
                    "insights": {
                        "low_availability_types": low_availability_types,
                        "high_utilization_types": high_utilization_types,
                        "bottlenecks": await self._identify_bottlenecks(inventory_list),
                        "opportunities": await self._identify_opportunities(inventory_list)
                    },
                    "performance_trends": trend_data
                },
                "generated_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Inventory analytics generation failed: {str(e)}")
            raise

    async def sync_inventory_channels(
        self,
        room_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """Synchronize inventory across all distribution channels"""
        
        try:
            # Get channels to sync
            channels = await self._get_active_channels()
            
            sync_results = {}
            
            for channel in channels:
                try:
                    if room_type:
                        # Sync specific room type
                        result = await self._sync_room_type_to_channel(
                            room_type, channel
                        )
                        sync_results[f"{room_type}_{channel['name']}"] = result
                    else:
                        # Sync all room types
                        result = await self._sync_all_room_types_to_channel(channel)
                        sync_results[f"all_{channel['name']}"] = result
                        
                except Exception as e:
                    sync_results[f"{room_type or 'all'}_{channel['name']}"] = {
                        "success": False,
                        "error": str(e),
                        "error_code": "SYNC_FAILED"
                    }

            # Calculate sync summary
            successful_syncs = sum(1 for r in sync_results.values() if r.get("success", False))
            total_syncs = len(sync_results)
            
            return {
                "success": True,
                "sync_results": sync_results,
                "summary": {
                    "total_channels": len(channels),
                    "total_syncs": total_syncs,
                    "successful_syncs": successful_syncs,
                    "success_rate": round((successful_syncs / total_syncs) * 100, 2) if total_syncs > 0 else 0
                },
                "synced_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Channel synchronization failed: {str(e)}")
            raise

    # ==================== INTERNAL METHODS ====================

    def load_default_inventory_controls(self):
        """Load default inventory control settings"""
        self.overbooking_configs = {
            "standard": OverbookingConfig(
                strategy=OverbookingStrategy.PERCENTAGE,
                percentage_limit=10.0,
                no_show_rate=5.0
            ),
            "deluxe": OverbookingConfig(
                strategy=OverbookingStrategy.PERCENTAGE,
                percentage_limit=8.0,
                no_show_rate=3.0
            ),
            "suite": OverbookingConfig(
                strategy=OverbookingStrategy.FIXED,
                fixed_limit=1,
                no_show_rate=2.0
            )
        }

    async def _get_inventory_control(self, room_type: str) -> Optional[Dict[str, Any]]:
        """Get inventory control for room type with caching"""
        try:
            # Check cache first
            if room_type in self.inventory_cache:
                cached = self.inventory_cache[room_type]
                cache_age = (datetime.utcnow() - datetime.fromisoformat(cached["cached_at"])).seconds
                if cache_age < 300:  # 5 minutes cache
                    return cached["data"]

            # Get from ERP system
            inventory = await self.adapter.read("Inventory Control", room_type)
            
            if inventory:
                # Update cache
                self.inventory_cache[room_type] = {
                    "data": inventory,
                    "cached_at": datetime.utcnow().isoformat()
                }
            
            return inventory

        except Exception as e:
            self.logger.error(f"Failed to get inventory control for {room_type}: {str(e)}")
            return None

    async def _get_daily_inventory(
        self,
        room_type: str,
        date_range: List[str],
        exclude_block_id: Optional[str] = None
    ) -> Dict[str, Dict[str, int]]:
        """Get daily inventory breakdown for date range"""
        
        try:
            daily_inventory = {}
            inventory = await self._get_inventory_control(room_type)
            
            if not inventory:
                return daily_inventory

            total_rooms = inventory["total_rooms"]
            
            # Get reservations for date range
            doctype = "Hotel Reservation" if hasattr(self.adapter, "doctype") else "sale.sale"
            reservation_filters = [
                ["room_type", "=", room_type],
                ["status", "in", ["confirmed", "guaranteed", "checked_in"]],
                ["OR", [
                    ["AND", [
                        ["from_date", "<=", date],
                        ["to_date", ">", date]
                    ]] for date in date_range
                ]]
            ]

            reservations = await self.adapter.search(doctype, reservation_filters)
            
            # Get blocks for date range
            block_filters = [
                ["room_type", "=", room_type],
                ["status", "in", ["active", "partial"]],
                ["OR", [
                    ["AND", [
                        ["checkin_date", "<=", date],
                        ["checkout_date", ">", date]
                    ]] for date in date_range
                ]]
            ]

            if exclude_block_id:
                block_filters.append(["name", "!=", exclude_block_id])

            blocks = await self.adapter.search("Business Block", block_filters)

            # Calculate daily occupancy
            for date in date_range:
                occupied_rooms = 0
                blocked_rooms = 0
                
                # Count reservations for this date
                for res in reservations:
                    res_checkin = datetime.strptime(res["from_date"], "%Y-%m-%d")
                    res_checkout = datetime.strptime(res["to_date"], "%Y-%m-%d")
                    current_date = datetime.strptime(date, "%Y-%m-%d")
                    
                    if res_checkin <= current_date < res_checkout:
                        occupied_rooms += 1

                # Count blocked rooms for this date
                for block in blocks:
                    block_checkin = datetime.strptime(block["checkin_date"], "%Y-%m-%d")
                    block_checkout = datetime.strptime(block["checkout_date"], "%Y-%m-%d")
                    current_date = datetime.strptime(date, "%Y-%m-%d")
                    
                    if block_checkin <= current_date < block_checkout:
                        blocked_rooms += block.get("room_count", 0)

                # Calculate available rooms
                maintenance_rooms = inventory.get("maintenance_rooms", 0)
                available_rooms = total_rooms - occupied_rooms - blocked_rooms - maintenance_rooms
                
                daily_inventory[date] = {
                    "total_rooms": total_rooms,
                    "occupied_rooms": occupied_rooms,
                    "blocked_rooms": blocked_rooms,
                    "maintenance_rooms": maintenance_rooms,
                    "available_rooms": max(0, available_rooms),
                    "utilization_rate": round((occupied_rooms / total_rooms) * 100, 2) if total_rooms > 0 else 0
                }

            return daily_inventory

        except Exception as e:
            self.logger.error(f"Failed to get daily inventory for {room_type}: {str(e)}")
            return {}

    async def _calculate_overbooking_limit(
        self,
        total_rooms: int,
        config: OverbookingConfig
    ) -> int:
        """Calculate overbooking limit based on strategy"""
        
        if config.strategy == OverbookingStrategy.PERCENTAGE:
            return int(total_rooms * (config.percentage_limit / 100))
        
        elif config.strategy == OverbookingStrategy.FIXED:
            return config.fixed_limit
        
        elif config.strategy == OverbookingStrategy.HISTORICAL:
            return int(total_rooms * (config.no_show_rate / 100))
        
        elif config.strategy == OverbookingStrategy.DYNAMIC:
            # Use no-show rate with demand forecasting
            historical_rate = config.no_show_rate / 100
            forecast_adjustment = await self._get_demand_forecast_adjustment()
            return int(total_rooms * (historical_rate * forecast_adjustment))
        
        else:
            return int(total_rooms * 0.1)  # Default 10%

    async def _get_block_alternatives(
        self,
        room_type: str,
        checkin_date: str,
        checkout_date: str,
        room_count: int
    ) -> List[Dict[str, Any]]:
        """Generate alternatives for failed block availability"""
        
        try:
            alternatives = []
            
            # Check alternative room types
            alternative_room_types = await self._get_alternative_room_types(room_type)
            
            for alt_room_type in alternative_room_types:
                availability = await self.check_block_availability(
                    alt_room_type, checkin_date, checkout_date, room_count
                )
                
                if availability["available"]:
                    alternatives.append({
                        "type": "room_type_alternative",
                        "room_type": alt_room_type,
                        "available_rooms": availability["available_rooms"],
                        "rate_difference": await self._get_rate_difference(room_type, alt_room_type),
                        "reason": f"Alternative room type available"
                    })

            # Check alternative dates
            date_alternatives = await self._get_date_alternatives(
                checkin_date, checkout_date, room_count
            )
            
            for alt in date_alternatives:
                availability = await self.check_block_availability(
                    room_type, alt["checkin_date"], alt["checkout_date"], room_count
                )
                
                if availability["available"]:
                    alternatives.append({
                        "type": "date_alternative",
                        "room_type": room_type,
                        "checkin_date": alt["checkin_date"],
                        "checkout_date": alt["checkout_date"],
                        "available_rooms": availability["available_rooms"],
                        "rate_difference": await self._get_seasonal_rate_difference(
                            room_type, checkin_date, alt["checkin_date"]
                        ),
                        "reason": alt["reason"]
                    })

            return alternatives[:5]  # Return top 5 alternatives

        except Exception as e:
            self.logger.error(f"Failed to generate alternatives: {str(e)}")
            return []

    def _generate_date_range(self, start: datetime, end: datetime) -> List[str]:
        """Generate list of dates between start and end"""
        date_range = []
        current = start
        while current < end:
            date_range.append(current.strftime("%Y-%m-%d"))
            current += timedelta(days=1)
        return date_range

    async def _validate_inventory_logic(self, inventory: Dict[str, Any]) -> Dict[str, Any]:
        """Validate inventory configuration logic"""
        
        try:
            total_rooms = inventory.get("total_rooms", 0)
            available_rooms = inventory.get("available_rooms", 0)
            occupied_rooms = inventory.get("occupied_rooms", 0)
            blocked_rooms = inventory.get("blocked_rooms", 0)

            # Check for negative values
            if any(x < 0 for x in [total_rooms, available_rooms, occupied_rooms, blocked_rooms]):
                return {
                    "valid": False,
                    "error": "Negative room counts are not allowed"
                }

            # Check if total matches sum of parts
            total_calculated = available_rooms + occupied_rooms + blocked_rooms + inventory.get("maintenance_rooms", 0)
            if total_calculated > total_rooms:
                return {
                    "valid": False,
                    "error": "Sum of room categories exceeds total rooms"
                }

            # Check overbooking limits
            overbooking_limit = inventory.get("overbooking_limit", 0)
            if overbooking_limit > total_rooms * 0.5:
                return {
                    "valid": False,
                    "error": "Overbooking limit exceeds 50% of total rooms"
                }

            return {"valid": True}

        except Exception as e:
            return {
                "valid": False,
                "error": f"Validation error: {str(e)}"
            }

    # Placeholder methods for advanced features
    async def _get_alternative_room_types(self, room_type: str) -> List[str]:
        """Get alternative room types based on upgrade/downgrade paths"""
        # TODO: Implement room type hierarchy and alternatives
        return []

    async def _get_date_alternatives(
        self, checkin_date: str, checkout_date: str, room_count: int
    ) -> List[Dict[str, Any]]:
        """Get alternative date ranges"""
        # TODO: Implement date flexibility logic
        return []

    async def _get_rate_difference(self, room_type1: str, room_type2: str) -> float:
        """Calculate rate difference between room types"""
        # TODO: Implement rate comparison logic
        return 0.0

    async def _get_seasonal_rate_difference(
        self, room_type: str, date1: str, date2: str
    ) -> float:
        """Calculate seasonal rate difference"""
        # TODO: Implement seasonal rate comparison
        return 0.0

    async def _get_demand_forecast_adjustment(self) -> float:
        """Get demand forecast adjustment factor"""
        # TODO: Implement demand forecasting
        return 1.0

    async def _identify_bottlenecks(self, inventory_list: List[Dict]) -> List[Dict[str, Any]]:
        """Identify inventory bottlenecks"""
        # TODO: Implement bottleneck detection algorithm
        return []

    async def _identify_opportunities(self, inventory_list: List[Dict]) -> List[Dict[str, Any]]:
        """Identify inventory optimization opportunities"""
        # TODO: Implement opportunity detection
        return []

    async def _calculate_inventory_trends(self, inventory_list: List[Dict]) -> Dict[str, Any]:
        """Calculate inventory performance trends"""
        # TODO: Implement trend analysis
        return {}

    async def _get_active_channels(self) -> List[Dict[str, Any]]:
        """Get list of active distribution channels"""
        # TODO: Implement channel management
        return []

    async def _sync_room_type_to_channel(
        self, room_type: str, channel: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Sync specific room type to channel"""
        # TODO: Implement channel synchronization
        return {"success": True, "channel": channel["name"]}

    async def _sync_all_room_types_to_channel(self, channel: Dict[str, Any]) -> Dict[str, Any]:
        """Sync all room types to channel"""
        # TODO: Implement full channel synchronization
        return {"success": True, "channel": channel["name"]}