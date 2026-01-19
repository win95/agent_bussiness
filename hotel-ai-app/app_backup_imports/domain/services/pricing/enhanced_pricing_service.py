# app/services/pricing/enhanced_pricing_service.py
"""
EnhancedPricingService - Advanced pricing with analytics integration
Extracts and consolidates all pricing logic from analytics services
Adds market-based pricing, revenue optimization, and competitive analysis
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from dataclasses import dataclass
import asyncio

from app.services.base.base_business_service import BaseBusinessService
from app.core.event_bus import EventBus

logger = logging.getLogger(__name__)

class PricingStrategy(Enum):
    FIXED = "fixed"
    DYNAMIC = "dynamic"
    SEASONAL = "seasonal"
    DEMAND_BASED = "demand_based"
    PROMOTIONAL = "promotional"
    COMPETITIVE = "competitive"
    YIELD_MANAGEMENT = "yield_management"

class MarketPosition(Enum):
    BUDGET = "budget"
    ECONOMY = "economy"
    MID_SCALE = "mid_scale"
    UPPER_SCALE = "upper_scale"
    LUXURY = "luxury"

@dataclass
class MarketData:
    """Market data for competitive pricing"""
    competitor_rates: Dict[str, float]
    local_demand_score: float
    event_impact_score: float
    seasonal_multiplier: float
    market_position: MarketPosition

@dataclass
class PricingRecommendation:
    """Pricing recommendation with confidence score"""
    suggested_rate: float
    current_rate: float
    adjustment_percentage: float
    strategy: PricingStrategy
    confidence: float
    reasoning: List[str]
    expected_revenue_impact: float

class EnhancedPricingService(BaseBusinessService):
    """Enhanced pricing service with analytics integration and market intelligence"""

    def __init__(self):
        super().__init__("enhanced_pricing")
        self.market_data_cache = {}
        self.competitor_data = {}
        self.pricing_cache = {}
        self.load_enhanced_pricing_algorithms()
        self.load_market_positioning_rules()
        self.event_bus = EventBus()

    async def get_service_config(self) -> Dict[str, Any]:
        """Get enhanced pricing service configuration"""
        return {
            "dynamic_pricing_enabled": True,
            "competitive_analysis_enabled": True,
            "yield_management_enabled": True,
            "market_data_refresh_interval": 300,  # 5 minutes
            "pricing_cache_ttl": 60,  # 1 minute
            "competitor_data_sources": ["booking.com", "expedia", "hotels.com"],
            "revenue_optimization_enabled": True
        }

    async def validate_business_rules(self, operation: str, data: Dict) -> tuple[bool, Optional[str]]:
        """Validate enhanced pricing business rules"""
        if operation == "calculate_dynamic_price":
            if not data.get("room_type"):
                return False, "Room type is required"
            if not data.get("checkin_date") or not data.get("checkout_date"):
                return False, "Check-in and check-out dates are required"
            
            # Validate date ranges
            try:
                checkin = datetime.strptime(data["checkin_date"], "%Y-%m-%d")
                checkout = datetime.strptime(data["checkout_date"], "%Y-%m-%d")
                
                if checkout <= checkin:
                    return False, "Check-out date must be after check-in date"
                
                max_future_date = datetime.now() + timedelta(days=365)
                if checkin > max_future_date:
                    return False, "Cannot price bookings more than 1 year in advance"
                    
            except ValueError:
                return False, "Invalid date format. Use YYYY-MM-DD"

        return True, None

    # Extracted analytics pricing logic

    async def suggest_rate_adjustment(self, room: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extracted from predictive_analytics.py:173-207
        Suggest rate adjustments based on room performance metrics
        """
        current_rate = room.get("rate_per_night", 0.0)
        occupancy_rate = room.get("occupancy_rate", 0.5)
        reviews_score = room.get("reviews_score", 0.0)
        booking_window = room.get("average_booking_window", 7)
        
        adjustments = []
        suggested_rate = current_rate
        confidence_factors = []

        # Review-based adjustment (from predictive_analytics)
        if reviews_score <= 3.0:
            adjustment = {"type": "decrease_for_reviews", "factor": -0.05}
            adjustments.append(adjustment)
            confidence_factors.append(0.6)
        elif reviews_score <= 4.0:
            adjustment = {"type": "moderate_increase", "factor": 0.02}
            adjustments.append(adjustment)
            confidence_factors.append(0.7)
        else:
            adjustment = {"type": "maintain_premium", "factor": 0.05}
            adjustments.append(adjustment)
            confidence_factors.append(0.8)

        # Occupancy-based adjustment
        if occupancy_rate > 0.9:  # High demand
            adjustment = {"type": "high_demand_increase", "factor": 0.15}
            adjustments.append(adjustment)
            confidence_factors.append(0.9)
        elif occupancy_rate < 0.6:  # Low demand
            adjustment = {"type": "low_demand_decrease", "factor": -0.10}
            adjustments.append(adjustment)
            confidence_factors.append(0.8)

        # Booking window adjustment
        if booking_window < 3:  # Last minute bookings
            adjustment = {"type": "last_minute_surcharge", "factor": 0.08}
            adjustments.append(adjustment)
            confidence_factors.append(0.7)
        elif booking_window > 14:  # Early bookings
            adjustment = {"type": "early_booking_discount", "factor": -0.03}
            adjustments.append(adjustment)
            confidence_factors.append(0.6)

        # Calculate net adjustment
        net_factor = sum(adj["factor"] for adj in adjustments)
        suggested_rate = current_rate * (1 + net_factor)
        
        # Apply business rules
        min_rate = current_rate * 0.7  # Don't decrease more than 30%
        max_rate = current_rate * 1.5  # Don't increase more than 50%
        suggested_rate = max(min_rate, min(max_rate, suggested_rate))

        overall_confidence = sum(confidence_factors) / len(confidence_factors) if confidence_factors else 0.5

        return {
            "current_rate": current_rate,
            "suggested_rate": round(suggested_rate, 2),
            "adjustments": adjustments,
            "net_adjustment_percentage": round(net_factor * 100, 2),
            "overall_confidence": round(overall_confidence, 3),
            "reasoning": [f"{adj['type']}: {adj['factor']*100:+.1f}%" for adj in adjustments]
        }

    async def calculate_revenue_opportunities(self, room_data: List[Dict]) -> Dict[str, Any]:
        """
        Extracted from predictive_analytics.py:103-138
        Calculate revenue opportunities based on pricing optimization
        """
        total_rooms = len(room_data)
        revenue_opportunities = []
        
        for room in room_data:
            current_rate = room.get("rate_per_night", 0.0)
            current_occupancy = room.get("occupancy_rate", 0.0)
            current_daily_revenue = current_rate * current_occupancy * 365
            
            # Calculate optimized revenue
            adjustment_suggestion = await self.suggest_rate_adjustment(room)
            suggested_rate = adjustment_suggestion["suggested_rate"]
            
            # Estimate new occupancy based on price elasticity
            price_change_percent = ((suggested_rate - current_rate) / current_rate) if current_rate > 0 else 0
            # Basic price elasticity: -0.5 (1% price increase = 0.5% occupancy decrease)
            price_elasticity = -0.5
            occupancy_change = price_change_percent * price_elasticity
            new_occupancy = max(0.1, min(1.0, current_occupancy + occupancy_change))
            
            optimized_daily_revenue = suggested_rate * new_occupancy * 365
            revenue_increase = optimized_daily_revenue - current_daily_revenue
            
            opportunity = {
                "room_id": room.get("room_id"),
                "current_rate": current_rate,
                "suggested_rate": suggested_rate,
                "current_occupancy": current_occupancy,
                "estimated_new_occupancy": new_occupancy,
                "current_annual_revenue": current_daily_revenue,
                "optimized_annual_revenue": optimized_daily_revenue,
                "potential_revenue_increase": revenue_increase,
                "revenue_increase_percentage": (revenue_increase / current_daily_revenue * 100) if current_daily_revenue > 0 else 0,
                "confidence": adjustment_suggestion["overall_confidence"]
            }
            
            revenue_opportunities.append(opportunity)

        # Calculate totals
        total_current_revenue = sum(op["current_annual_revenue"] for op in revenue_opportunities)
        total_optimized_revenue = sum(op["optimized_annual_revenue"] for op in revenue_opportunities)
        total_potential_increase = total_optimized_revenue - total_current_revenue

        return {
            "total_rooms_analyzed": total_rooms,
            "current_annual_revenue": total_current_revenue,
            "optimized_annual_revenue": total_optimized_revenue,
            "total_potential_increase": total_potential_increase,
            "revenue_increase_percentage": (total_potential_increase / total_current_revenue * 100) if total_current_revenue > 0 else 0,
            "room_opportunities": revenue_opportunities,
            "analysis_timestamp": datetime.utcnow().isoformat()
        }

    async def get_demand_based_pricing_recommendation(
        self,
        room_type: str,
        dates: List[str],
        current_base_rate: float
    ) -> Dict[str, Any]:
        """
        Extracted from analytics_engine.py:584-607
        Demand-based pricing recommendations using historical data
        """
        try:
            # Simulate demand analysis (in real implementation, this would query historical data)
            demand_scores = {}
            price_multipliers = {}
            
            for date_str in dates:
                date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                
                # Calculate demand score (simplified algorithm)
                day_of_week = date_obj.weekday()
                is_weekend = day_of_week >= 5
                
                # Base demand patterns
                if is_weekend:
                    base_demand = 0.8
                else:
                    base_demand = 0.5
                
                # Seasonal adjustment
                month = date_obj.month
                if month in [6, 7, 8, 12]:  # High season
                    seasonal_factor = 1.3
                elif month in [1, 2, 11]:  # Shoulder season
                    seasonal_factor = 1.1
                else:
                    seasonal_factor = 0.9
                
                demand_score = base_demand * seasonal_factor
                demand_scores[date_str] = demand_score
                
                # Convert demand to price multiplier
                if demand_score > 0.9:
                    price_multiplier = 1.25
                elif demand_score > 0.7:
                    price_multiplier = 1.15
                elif demand_score > 0.5:
                    price_multiplier = 1.05
                elif demand_score > 0.3:
                    price_multiplier = 0.95
                else:
                    price_multiplier = 0.85
                
                price_multipliers[date_str] = price_multiplier

            # Calculate overall recommendation
            avg_demand = sum(demand_scores.values()) / len(demand_scores)
            avg_multiplier = sum(price_multipliers.values()) / len(price_multipliers)
            
            recommended_rate = current_base_rate * avg_multiplier
            
            return {
                "room_type": room_type,
                "analysis_dates": dates,
                "current_base_rate": current_base_rate,
                "recommended_rate": round(recommended_rate, 2),
                "average_demand_score": round(avg_demand, 3),
                "average_price_multiplier": round(avg_multiplier, 3),
                "daily_demand_scores": demand_scores,
                "daily_price_multipliers": price_multipliers,
                "strategy": "demand_based",
                "confidence": min(0.9, 0.3 + avg_demand * 0.6),
                "estimated_revenue_impact": ((recommended_rate - current_base_rate) / current_base_rate * 100) if current_base_rate > 0 else 0
            }

        except Exception as e:
            logger.error(f"Demand-based pricing recommendation failed: {str(e)}")
            return {"error": str(e), "status": "failed"}

    # Advanced pricing capabilities

    async def calculate_competitive_pricing(
        self,
        room_type: str,
        current_rate: float,
        market_data: Optional[MarketData] = None
    ) -> PricingRecommendation:
        """Calculate pricing based on competitive analysis"""
        try:
            # Get market data if not provided
            if not market_data:
                market_data = await self.get_market_data(room_type)
            
            competitor_rates = market_data.competitor_rates
            avg_competitor_rate = sum(competitor_rates.values()) / len(competitor_rates)
            min_competitor_rate = min(competitor_rates.values())
            max_competitor_rate = max(competitor_rates.values())
            
            # Determine market positioning strategy
            if market_data.market_position == MarketPosition.BUDGET:
                target_position = 0.9  # 10% below average
            elif market_data.market_position == MarketPosition.ECONOMY:
                target_position = 0.95
            elif market_data.market_position == MarketPosition.MID_SCALE:
                target_position = 1.0  # At average
            elif market_data.market_position == MarketPosition.UPPER_SCALE:
                target_position = 1.05
            else:  # LUXURY
                target_position = 1.15
            
            suggested_rate = avg_competitor_rate * target_position
            
            # Apply market conditions
            if market_data.local_demand_score > 0.8:
                suggested_rate *= 1.1  # High demand premium
            elif market_data.local_demand_score < 0.4:
                suggested_rate *= 0.9  # Low demand discount
            
            # Event impact
            if market_data.event_impact_score > 0.7:
                suggested_rate *= 1.15  # Event premium
            elif market_data.event_impact_score < 0.3:
                suggested_rate *= 0.95  # Event discount
            
            # Seasonal adjustment
            suggested_rate *= market_data.seasonal_multiplier
            
            # Calculate adjustment and confidence
            adjustment_percentage = ((suggested_rate - current_rate) / current_rate * 100) if current_rate > 0 else 0
            
            # Determine confidence based on data quality
            confidence_factors = [
                min(1.0, len(competitor_rates) / 5),  # Data completeness
                market_data.local_demand_score,  # Demand confidence
                abs(1.0 - abs(target_position - 1.0))  # Strategy alignment
            ]
            overall_confidence = sum(confidence_factors) / len(confidence_factors)
            
            # Generate reasoning
            reasoning = []
            reasoning.append(f"Market position target: {market_data.market_position.value}")
            reasoning.append(f"Competitor average: ${avg_competitor_rate:.2f}")
            reasoning.append(f"Target position: {target_position:.1%}")
            reasoning.append(f"Local demand: {market_data.local_demand_score:.2f}")
            reasoning.append(f"Event impact: {market_data.event_impact_score:.2f}")
            
            # Calculate revenue impact
            expected_revenue_impact = adjustment_percentage * 0.8  # Estimate
            
            return PricingRecommendation(
                suggested_rate=round(suggested_rate, 2),
                current_rate=current_rate,
                adjustment_percentage=round(adjustment_percentage, 2),
                strategy=PricingStrategy.COMPETITIVE,
                confidence=round(overall_confidence, 3),
                reasoning=reasoning,
                expected_revenue_impact=round(expected_revenue_impact, 2)
            )

        except Exception as e:
            logger.error(f"Competitive pricing calculation failed: {str(e)}")
            raise

    async def get_optimized_pricing(
        self,
        room_type: str,
        dates: List[str],
        current_base_rate: float,
        optimization_goal: str = "revenue"  # "revenue", "occupancy", "profit"
    ) -> Dict[str, Any]:
        """Get pricing recommendations using multiple strategies and optimization"""
        try:
            # Get recommendations from different strategies
            strategies = []
            
            # Demand-based pricing
            demand_recommendation = await self.get_demand_based_pricing_recommendation(
                room_type, dates, current_base_rate
            )
            if "error" not in demand_recommendation:
                strategies.append(demand_recommendation)
            
            # Competitive pricing
            market_data = await self.get_market_data(room_type)
            competitive_rec = await self.calculate_competitive_pricing(
                room_type, current_base_rate, market_data
            )
            strategies.append({
                "strategy": "competitive",
                "recommended_rate": competitive_rec.suggested_rate,
                "confidence": competitive_rec.confidence,
                "reasoning": competitive_rec.reasoning
            })
            
            # Yield management optimization
            yield_rec = await self.calculate_yield_management_pricing(
                room_type, dates, current_base_rate
            )
            strategies.append(yield_rec)
            
            # Apply optimization based on goal
            if optimization_goal == "revenue":
                best_strategy = max(strategies, key=lambda x: x.get("recommended_rate", current_base_rate))
            elif optimization_goal == "occupancy":
                best_strategy = min(strategies, key=lambda x: x.get("recommended_rate", current_base_rate))
            else:  # profit
                # Consider both rate and expected occupancy
                best_strategy = max(strategies, key=lambda x: x.get("recommended_rate", current_base_rate) * x.get("confidence", 0.5))
            
            return {
                "room_type": room_type,
                "analysis_dates": dates,
                "current_base_rate": current_base_rate,
                "optimization_goal": optimization_goal,
                "recommended_strategy": best_strategy.get("strategy"),
                "recommended_rate": best_strategy.get("recommended_rate"),
                "confidence": best_strategy.get("confidence"),
                "all_strategies": strategies,
                "reasoning": best_strategy.get("reasoning", []),
                "optimization_timestamp": datetime.utcnow().isoformat()
            }

        except Exception as e:
            logger.error(f"Optimized pricing calculation failed: {str(e)}")
            return {"error": str(e), "status": "failed"}

    # Private helper methods

    def load_enhanced_pricing_algorithms(self):
        """Load enhanced pricing algorithms and models"""
        self.pricing_models = {
            "price_elasticity": -0.5,  # Default elasticity
            "demand_forecasting_window": 30,  # days
            "competitive_analysis_weight": 0.3,
            "historical_weight": 0.4,
            "market_weight": 0.3
        }

    def load_market_positioning_rules(self):
        """Load market positioning rules"""
        self.positioning_rules = {
            MarketPosition.BUDGET: {"target_percentile": 0.25, "max_rate_multiplier": 1.0},
            MarketPosition.ECONOMY: {"target_percentile": 0.4, "max_rate_multiplier": 1.1},
            MarketPosition.MID_SCALE: {"target_percentile": 0.6, "max_rate_multiplier": 1.2},
            MarketPosition.UPPER_SCALE: {"target_percentile": 0.8, "max_rate_multiplier": 1.3},
            MarketPosition.LUXURY: {"target_percentile": 0.95, "max_rate_multiplier": 1.5}
        }

    async def get_market_data(self, room_type: str) -> MarketData:
        """Get market data for competitive analysis"""
        # In real implementation, this would fetch from external APIs
        # For now, return simulated data
        return MarketData(
            competitor_rates={
                "competitor_1": 120.0,
                "competitor_2": 135.0,
                "competitor_3": 115.0,
                "competitor_4": 140.0
            },
            local_demand_score=0.7,
            event_impact_score=0.5,
            seasonal_multiplier=1.1,
            market_position=MarketPosition.MID_SCALE
        )

    async def calculate_yield_management_pricing(
        self,
        room_type: str,
        dates: List[str],
        current_base_rate: float
    ) -> Dict[str, Any]:
        """Calculate pricing using yield management principles"""
        # Simplified yield management algorithm
        total_days = len(dates)
        high_demand_days = int(total_days * 0.3)  # Top 30% of days
        
        # Simulate yield optimization
        base_rate = current_base_rate
        high_demand_rate = base_rate * 1.25
        low_demand_rate = base_rate * 0.9
        
        # Calculate average yield-optimized rate
        avg_yield_rate = (high_demand_rate * high_demand_days + low_demand_rate * (total_days - high_demand_days)) / total_days
        
        return {
            "strategy": "yield_management",
            "recommended_rate": round(avg_yield_rate, 2),
            "confidence": 0.75,
            "reasoning": ["Yield optimization based on demand distribution"],
            "high_demand_rate": high_demand_rate,
            "low_demand_rate": low_demand_rate,
            "high_demand_days": high_demand_days
        }

    async def _execute_step(self, step_name: str, data: Dict[str, Any]) -> Any:
        """Execute specific pricing steps"""
        if step_name == "extract_analytics_pricing":
            return await self.suggest_rate_adjustment(data)
        elif step_name == "calculate_revenue_opportunities":
            return await self.calculate_revenue_opportunities(data)
        elif step_name == "get_demand_pricing":
            return await self.get_demand_based_pricing_recommendation(
                data["room_type"], data["dates"], data["current_rate"]
            )
        else:
            return {"executed": step_name}