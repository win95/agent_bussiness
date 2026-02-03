
# app/services/pricing/pricing_service.py
"""
PricingService - Dynamic pricing engine with tariff management
Supports seasonal adjustments, demand-based pricing, and promotional rules
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from dataclasses import dataclass
from services.base.base_business_service import BaseBusinessService

logger = logging.getLogger(__name__)

class PricingStrategy(Enum):
    FIXED = "fixed"
    DYNAMIC = "dynamic"
    SEASONAL = "seasonal"
    DEMAND_BASED = "demand_based"
    PROMOTIONAL = "promotional"
    EXTENDED_STAY = "extended_stay"           # Long-term discounts
    WEEKLY_RATE = "weekly_rate"               # Weekly pricing
    MONTHLY_RATE = "monthly_rate"             # Monthly pricing
    HYBRID_PRICING = "hybrid_pricing"         # Mix of daily/weekly/monthly

@dataclass
class PricingRule:
    """Pricing rule configuration"""
    name: str
    strategy: PricingStrategy
    conditions: Dict[str, Any]
    adjustments: Dict[str, float]
    priority: int = 1
    active: bool = True

@dataclass
class RoomTariff:
    """Room type tariff definition"""
    room_type: str
    base_rate: float
    currency: str
    min_rate: float
    max_rate: float
    rules: List[PricingRule]
    
class PricingService(BaseBusinessService):
    """Dynamic pricing service for hotel operations"""

    def __init__(self):
        super().__init__("pricing")
        self.tariffs: Dict[str, RoomTariff] = {}
        self.load_default_tariffs()

    async def get_service_config(self) -> Dict[str, Any]:
        """Get pricing service configuration"""
        return {
            "default_currency": "USD",
            "dynamic_pricing_enabled": True,
            "seasonal_adjustments": True,
            "demand_based_adjustments": True,
            "promotion_rules": True
        }

    async def validate_business_rules(self, operation: str, data: Dict) -> tuple[bool, Optional[str]]:
        """Validate pricing business rules"""
        if operation == "calculate_room_price":
            if not data.get("room_type"):
                return False, "Room type is required"
            if not data.get("checkin_date") or not data.get("checkout_date"):
                return False, "Check-in and check-out dates are required"
            if data.get("base_rate", 0) < 0:
                return False, "Base rate cannot be negative"
        return True, None

    def load_default_tariffs(self):
        """Load default room tariffs"""
        # Standard Room Tariff
        self.tariffs["standard"] = RoomTariff(
            room_type="standard",
            base_rate=100.0,
            currency="USD",
            min_rate=50.0,
            max_rate=200.0,
            rules=[
                PricingRule(
                    name="weekend_surcharge",
                    strategy=PricingStrategy.SEASONAL,
                    conditions={"day_of_week": ["friday", "saturday"]},
                    adjustments={"multiplier": 1.2},
                    priority=2
                ),
                PricingRule(
                    name="high_season",
                    strategy=PricingStrategy.SEASONAL,
                    conditions={"months": [6, 7, 8, 12]},
                    adjustments={"multiplier": 1.3},
                    priority=3
                ),
                PricingRule(
                    name="last_minute_discount",
                    strategy=PricingStrategy.PROMOTIONAL,
                    conditions={"days_before_arrival": {"max": 2}},
                    adjustments={"multiplier": 0.9},
                    priority=1
                )
            ]
        )

        # Deluxe Room Tariff
        self.tariffs["deluxe"] = RoomTariff(
            room_type="deluxe",
            base_rate=150.0,
            currency="USD",
            min_rate=75.0,
            max_rate=300.0,
            rules=[
                PricingRule(
                    name="weekend_surcharge",
                    strategy=PricingStrategy.SEASONAL,
                    conditions={"day_of_week": ["friday", "saturday"]},
                    adjustments={"multiplier": 1.25},
                    priority=2
                ),
                PricingRule(
                    name="high_season",
                    strategy=PricingStrategy.SEASONAL,
                    conditions={"months": [6, 7, 8, 12]},
                    adjustments={"multiplier": 1.4},
                    priority=3
                )
            ]
        )

        # Suite Tariff
        self.tariffs["suite"] = RoomTariff(
            room_type="suite",
            base_rate=250.0,
            currency="USD",
            min_rate=125.0,
            max_rate=500.0,
            rules=[
                PricingRule(
                    name="weekend_surcharge",
                    strategy=PricingStrategy.SEASONAL,
                    conditions={"day_of_week": ["friday", "saturday"]},
                    adjustments={"multiplier": 1.3},
                    priority=2
                ),
                PricingRule(
                    name="high_season",
                    strategy=PricingStrategy.SEASONAL,
                    conditions={"months": [6, 7, 8, 12]},
                    adjustments={"multiplier": 1.5},
                    priority=3
                )
            ]
        )

        # Extended Stay Tariff
        self.tariffs["extended_stay"] = RoomTariff(
            room_type="extended_stay",
            base_rate=120.0,
            currency="USD",
            min_rate=80.0,
            max_rate=200.0,
            rules=[
                PricingRule(
                    name="weekly_discount",
                    strategy=PricingStrategy.WEEKLY_RATE,
                    conditions={"min_nights": 7},
                    adjustments={"multiplier": 0.85},  # 15% weekly discount
                    priority=3
                ),
                PricingRule(
                    name="monthly_discount",
                    strategy=PricingStrategy.MONTHLY_RATE,
                    conditions={"min_nights": 30},
                    adjustments={"multiplier": 0.75},  # 25% monthly discount
                    priority=4
                ),
                PricingRule(
                    name="extended_stay_minimum",
                    strategy=PricingStrategy.EXTENDED_STAY,
                    conditions={"min_nights": 14},
                    adjustments={"multiplier": 0.90},  # 10% minimum extended stay discount
                    priority=2
                )
            ]
        )

        # Corporate Suite Tariff
        self.tariffs["corporate_suite"] = RoomTariff(
            room_type="corporate_suite",
            base_rate=180.0,
            currency="USD",
            min_rate=120.0,
            max_rate=300.0,
            rules=[
                PricingRule(
                    name="corporate_weekly_discount",
                    strategy=PricingStrategy.WEEKLY_RATE,
                    conditions={"min_nights": 7},
                    adjustments={"multiplier": 0.80},  # 20% corporate weekly discount
                    priority=3
                ),
                PricingRule(
                    name="corporate_monthly_discount",
                    strategy=PricingStrategy.MONTHLY_RATE,
                    conditions={"min_nights": 30},
                    adjustments={"multiplier": 0.70},  # 30% corporate monthly discount
                    priority=4
                )
            ]
        )

    async def calculate_room_price(
        self,
        room_type: str,
        checkin_date: str,
        checkout_date: str,
        occupancy: int = 2,
        promotional_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """Calculate room price with dynamic adjustments"""
        
        try:
            # Validate inputs
            is_valid, error = await self.validate_business_rules("calculate_room_price", {
                "room_type": room_type,
                "checkin_date": checkin_date,
                "checkout_date": checkout_date,
                "base_rate": 0
            })
            if not is_valid:
                raise ValueError(error)

            # Parse dates
            checkin = datetime.strptime(checkin_date, "%Y-%m-%d")
            checkout = datetime.strptime(checkout_date, "%Y-%m-%d")
            nights = (checkout - checkin).days
            
            if nights <= 0:
                raise ValueError("Check-out date must be after check-in date")

            # Get tariff for room type
            if room_type not in self.tariffs:
                raise ValueError(f"No tariff defined for room type: {room_type}")
            
            tariff = self.tariffs[room_type]
            daily_rates = []

            # Calculate daily rates with adjustments
            current_date = checkin
            while current_date < checkout:
                daily_rate = await self._calculate_daily_rate(
                    tariff, current_date, occupancy, promotional_code, nights
                )
                daily_rates.append({
                    "date": current_date.strftime("%Y-%m-%d"),
                    "rate": daily_rate["rate"],
                    "adjustments": daily_rate["adjustments"]
                })
                current_date += timedelta(days=1)

            # Calculate total
            total_rate = sum(day["rate"] for day in daily_rates)
            average_rate = total_rate / nights

            # Apply occupancy-based adjustments
            occupancy_multiplier = await self._get_occupancy_multiplier(room_type, occupancy)
            adjusted_total = total_rate * occupancy_multiplier

            return {
                "room_type": room_type,
                "checkin_date": checkin_date,
                "checkout_date": checkout_date,
                "nights": nights,
                "occupancy": occupancy,
                "daily_rates": daily_rates,
                "average_rate": round(average_rate, 2),
                "base_total": round(total_rate, 2),
                "occupancy_multiplier": occupancy_multiplier,
                "total_amount": round(adjusted_total, 2),
                "currency": tariff.currency,
                "promotional_code": promotional_code,
                "calculated_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Price calculation failed: {str(e)}")
            raise

    async def _calculate_daily_rate(
        self,
        tariff: RoomTariff,
        date: datetime,
        occupancy: int,
        promotional_code: Optional[str],
        total_nights: int = 1
    ) -> Dict[str, Any]:
        """Calculate rate for a specific day with all adjustments"""
        current_rate = tariff.base_rate
        applied_adjustments = []

        # Sort rules by priority (higher priority first)
        sorted_rules = sorted(tariff.rules, key=lambda x: x.priority, reverse=True)

        for rule in sorted_rules:
            if not rule.active:
                continue

            if await self._evaluate_rule_conditions(rule.conditions, date, occupancy, promotional_code, total_nights):
                for adj_type, adj_value in rule.adjustments.items():
                    if adj_type == "multiplier":
                        current_rate *= adj_value
                        applied_adjustments.append({
                            "rule": rule.name,
                            "type": "multiplier",
                            "value": adj_value,
                            "description": f"{rule.name}: {adj_value}x"
                        })
                    elif adj_type == "addition":
                        current_rate += adj_value
                        applied_adjustments.append({
                            "rule": rule.name,
                            "type": "addition",
                            "value": adj_value,
                            "description": f"{rule.name}: +${adj_value}"
                        })
                    elif adj_type == "percentage":
                        current_rate *= (1 + adj_value)
                        applied_adjustments.append({
                            "rule": rule.name,
                            "type": "percentage",
                            "value": adj_value,
                            "description": f"{rule.name}: {adj_value * 100}%"
                        })

        # Ensure rate is within min/max bounds
        final_rate = max(tariff.min_rate, min(tariff.max_rate, current_rate))

        return {
            "rate": round(final_rate, 2),
            "adjustments": applied_adjustments
        }

    async def _evaluate_rule_conditions(
        self,
        conditions: Dict[str, Any],
        date: datetime,
        occupancy: int,
        promotional_code: Optional[str],
        total_nights: int = 1
    ) -> bool:
        """Evaluate if conditions for a pricing rule are met"""
        
        for condition_key, condition_value in conditions.items():
            if condition_key == "day_of_week":
                day_name = date.strftime("%A").lower()
                if isinstance(condition_value, list):
                    if day_name not in [d.lower() for d in condition_value]:
                        return False
                elif day_name != condition_value.lower():
                    return False

            elif condition_key == "months":
                if isinstance(condition_value, list):
                    if date.month not in condition_value:
                        return False
                elif date.month != condition_value:
                    return False

            elif condition_key == "days_before_arrival":
                days_diff = (date - datetime.now()).days
                if isinstance(condition_value, dict):
                    if "max" in condition_value and days_diff > condition_value["max"]:
                        return False
                    if "min" in condition_value and days_diff < condition_value["min"]:
                        return False
                else:
                    if days_diff != condition_value:
                        return False

            elif condition_key == "occupancy":
                if isinstance(condition_value, dict):
                    if "min" in condition_value and occupancy < condition_value["min"]:
                        return False
                    if "max" in condition_value and occupancy > condition_value["max"]:
                        return False
                elif occupancy != condition_value:
                    return False

            elif condition_key == "promotional_code":
                if promotional_code and isinstance(condition_value, list):
                    if promotional_code not in condition_value:
                        return False
                elif promotional_code != condition_value:
                    return False

            elif condition_key == "min_nights":
                if total_nights < condition_value:
                    return False

        return True

    async def _get_occupancy_multiplier(self, room_type: str, occupancy: int) -> float:
        """Get occupancy-based rate multiplier"""
        # Standard occupancy multipliers
        base_multipliers = {
            1: 0.8,   # Single occupancy - 20% discount
            2: 1.0,   # Double occupancy - base rate
            3: 1.2,   # Triple occupancy - 20% surcharge
            4: 1.4,   # Quad occupancy - 40% surcharge
        }

        # Room-specific adjustments
        if room_type == "suite":
            # Suites have different occupancy patterns
            suite_multipliers = {
                1: 0.9,   # Less discount for single in suite
                2: 1.0,
                3: 1.15,  # Smaller surcharge
                4: 1.3,
            }
            base_multipliers.update(suite_multipliers)

        return base_multipliers.get(occupancy, 1.5)  # Default surcharge for >4 guests

    async def get_room_tariffs(self) -> Dict[str, Dict[str, Any]]:
        """Get all room tariffs"""
        result = {}
        for room_type, tariff in self.tariffs.items():
            result[room_type] = {
                "base_rate": tariff.base_rate,
                "currency": tariff.currency,
                "min_rate": tariff.min_rate,
                "max_rate": tariff.max_rate,
                "rules_count": len(tariff.rules),
                "active_rules": len([r for r in tariff.rules if r.active])
            }
        return result

    async def add_pricing_rule(
        self,
        room_type: str,
        rule: PricingRule
    ) -> bool:
        """Add a new pricing rule to a room tariff"""
        try:
            if room_type not in self.tariffs:
                return False
            
            self.tariffs[room_type].rules.append(rule)
            self.logger.info(f"Added pricing rule '{rule.name}' to {room_type}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add pricing rule: {str(e)}")
            return False

    async def calculate_extended_stay_price(
        self,
        room_type: str,
        checkin_date: str,
        checkout_date: str,
        occupancy: int = 2,
        stay_type: str = "auto",  # daily, weekly, monthly, auto
        promotional_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """Calculate pricing for extended stays with tiered rates"""
        
        try:
            # Parse dates and calculate nights
            checkin = datetime.strptime(checkin_date, "%Y-%m-%d")
            checkout = datetime.strptime(checkout_date, "%Y-%m-%d")
            nights = (checkout - checkin).days
            
            if nights <= 0:
                raise ValueError("Check-out date must be after check-in date")
            
            # Determine optimal pricing strategy
            if stay_type == "auto":
                stay_type = await self._determine_optimal_pricing(nights)
            
            # Get base tariff
            tariff = self.tariffs.get(room_type)
            if not tariff:
                raise ValueError(f"No tariff defined for room type: {room_type}")
            
            # Calculate based on stay type
            if stay_type == "monthly":
                return await self._calculate_monthly_rate(tariff, checkin, checkout, occupancy)
            elif stay_type == "weekly":
                return await self._calculate_weekly_rate(tariff, checkin, checkout, occupancy)
            else:
                # Mix of daily rates with extended stay discount
                return await self._calculate_hybrid_rate(tariff, checkin, checkout, occupancy, nights)
                
        except Exception as e:
            self.logger.error(f"Extended stay pricing failed: {str(e)}")
            raise

    async def _determine_optimal_pricing(self, nights: int) -> str:
        """Determine most cost-effective pricing strategy"""
        if nights >= 30:
            return "monthly"  # Best value for 30+ nights
        elif nights >= 14:
            return "weekly"   # Good value for 14-29 nights
        else:
            return "daily"    # Standard daily pricing

    async def _calculate_monthly_rate(
        self,
        tariff: RoomTariff,
        checkin: datetime,
        checkout: datetime,
        occupancy: int
    ) -> Dict[str, Any]:
        """Calculate monthly rate with extended stay discount"""
        
        # Calculate months and partial days
        total_days = (checkout - checkin).days
        full_months = total_days // 30
        remaining_days = total_days % 30
        
        # Monthly rate with 25% discount vs daily
        monthly_rate = tariff.base_rate * 30 * 0.75  # 25% extended stay discount
        daily_rate = tariff.base_rate
        
        # Calculate total
        monthly_total = full_months * monthly_rate
        daily_total = remaining_days * daily_rate * 0.85  # 15% discount on partial days
        total_amount = monthly_total + daily_total
        
        # Apply occupancy adjustment
        occupancy_multiplier = await self._get_occupancy_multiplier(tariff.room_type, occupancy)
        final_total = total_amount * occupancy_multiplier
        
        return {
            "pricing_strategy": "monthly",
            "checkin_date": checkin.strftime("%Y-%m-%d"),
            "checkout_date": checkout.strftime("%Y-%m-%d"),
            "total_days": total_days,
            "full_months": full_months,
            "remaining_days": remaining_days,
            "monthly_rate": round(monthly_rate, 2),
            "daily_rate": round(daily_rate, 2),
            "monthly_total": round(monthly_total, 2),
            "daily_total": round(daily_total, 2),
            "subtotal": round(total_amount, 2),
            "occupancy_multiplier": occupancy_multiplier,
            "total_amount": round(final_total, 2),
            "savings_vs_daily": round((daily_rate * total_days * occupancy_multiplier) - final_total, 2),
            "currency": tariff.currency,
            "extended_stay_discount": "25% on full months, 15% on partial days"
        }

    async def _calculate_weekly_rate(
        self,
        tariff: RoomTariff,
        checkin: datetime,
        checkout: datetime,
        occupancy: int
    ) -> Dict[str, Any]:
        """Calculate weekly rate with extended stay discount"""
        
        total_days = (checkout - checkin).days
        full_weeks = total_days // 7
        remaining_days = total_days % 7
        
        # Weekly rate with 15% discount
        weekly_rate = tariff.base_rate * 7 * 0.85  # 15% weekly discount
        daily_rate = tariff.base_rate
        
        weekly_total = full_weeks * weekly_rate
        daily_total = remaining_days * daily_rate * 0.90  # 10% discount on partial days
        total_amount = weekly_total + daily_total
        
        # Apply occupancy adjustment
        occupancy_multiplier = await self._get_occupancy_multiplier(tariff.room_type, occupancy)
        final_total = total_amount * occupancy_multiplier
        
        return {
            "pricing_strategy": "weekly",
            "checkin_date": checkin.strftime("%Y-%m-%d"),
            "checkout_date": checkout.strftime("%Y-%m-%d"),
            "total_days": total_days,
            "full_weeks": full_weeks,
            "remaining_days": remaining_days,
            "weekly_rate": round(weekly_rate, 2),
            "daily_rate": round(daily_rate, 2),
            "weekly_total": round(weekly_total, 2),
            "daily_total": round(daily_total, 2),
            "subtotal": round(total_amount, 2),
            "occupancy_multiplier": occupancy_multiplier,
            "total_amount": round(final_total, 2),
            "savings_vs_daily": round((daily_rate * total_days * occupancy_multiplier) - final_total, 2),
            "currency": tariff.currency,
            "extended_stay_discount": "15% on full weeks, 10% on partial days"
        }

    async def _calculate_hybrid_rate(
        self,
        tariff: RoomTariff,
        checkin: datetime,
        checkout: datetime,
        occupancy: int,
        nights: int
    ) -> Dict[str, Any]:
        """Calculate hybrid rate with daily pricing plus extended stay discount"""
        
        # Calculate daily rates with extended stay discount (10% for 14+ nights)
        extended_stay_discount = 0.90 if nights >= 14 else 1.0
        
        daily_rates = []
        current_date = checkin
        while current_date < checkout:
            daily_rate = await self._calculate_daily_rate(
                tariff, current_date, occupancy, None, nights
            )
            # Apply extended stay discount
            discounted_rate = daily_rate["rate"] * extended_stay_discount
            
            daily_rates.append({
                "date": current_date.strftime("%Y-%m-%d"),
                "rate": round(discounted_rate, 2),
                "original_rate": daily_rate["rate"],
                "adjustments": daily_rate["adjustments"] + [{
                    "rule": "extended_stay",
                    "type": "percentage",
                    "value": -0.10 if extended_stay_discount < 1.0 else 0.0,
                    "description": "Extended stay discount: 10%" if extended_stay_discount < 1.0 else "No extended stay discount"
                }]
            })
            current_date += timedelta(days=1)

        # Calculate totals
        base_total = sum(day["rate"] for day in daily_rates)
        occupancy_multiplier = await self._get_occupancy_multiplier(tariff.room_type, occupancy)
        final_total = base_total * occupancy_multiplier
        
        return {
            "pricing_strategy": "hybrid_daily",
            "checkin_date": checkin.strftime("%Y-%m-%d"),
            "checkout_date": checkout.strftime("%Y-%m-%d"),
            "nights": nights,
            "occupancy": occupancy,
            "daily_rates": daily_rates,
            "base_total": round(base_total, 2),
            "occupancy_multiplier": occupancy_multiplier,
            "total_amount": round(final_total, 2),
            "currency": tariff.currency,
            "extended_stay_applied": extended_stay_discount < 1.0,
            "average_nightly_rate": round(final_total / nights, 2)
        }

    async def update_base_rate(
        self,
        room_type: str,
        new_rate: float
    ) -> bool:
        """Update base rate for a room type"""
        try:
            if room_type not in self.tariffs:
                return False
            
            self.tariffs[room_type].base_rate = new_rate
            self.logger.info(f"Updated base rate for {room_type} to ${new_rate}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update base rate: {str(e)}")
            return False