from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any, Tuple
from pydantic import BaseModel, Field
from enum import Enum
import numpy as np
from dataclasses import dataclass

from app.domain.models.room import Room
from app.domain.models.reservation import Reservation
from app.core.neo4j_db import Neo4jConnection
from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
from app.infrastructure.business_tools.base_business_tool import BaseBusinessTool


class PricingStrategy(str, Enum):
    COMPETITIVE = "COMPETITIVE"
    PREMIUM = "PREMIUM"
    VALUE = "VALUE"
    DYNAMIC = "DYNAMIC"
    YIELD_MANAGEMENT = "YIELD_MANAGEMENT"


class DemandLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    PEAK = "PEAK"


class CompetitorRate(BaseModel):
    competitor_id: str
    competitor_name: str
    room_type: str
    rate: float
    currency: str
    collected_at: datetime
    confidence_score: float


class PricingRecommendation(BaseModel):
    room_type: str
    current_rate: float
    recommended_rate: float
    rate_change_percentage: float
    demand_level: DemandLevel
    occupancy_rate: float
    competitor_avg_rate: float
    confidence_score: float
    strategy: PricingStrategy
    reasoning: List[str]
    valid_until: datetime


class RevenueOptimization(BaseModel):
    room_type: str
    date: datetime
    current_rate: float
    optimal_rate: float
    expected_occupancy: float
    expected_revenue: float
    revenue_lift: float
    strategy_applied: PricingStrategy
    risk_assessment: str


class MarketCondition(BaseModel):
    overall_demand: DemandLevel
    competitor_pricing_trend: str  # RISING, FALLING, STABLE
    market_events: List[str]
    seasonality_factor: float
    weather_impact: Optional[str] = None
    local_events: List[str] = []


class DynamicPricingService(BaseBusinessTool):
    """AI-powered dynamic pricing optimization for hotel rooms"""
    
    def __init__(self, neo4j_conn: Neo4jConnection, analytics_engine: AdvancedAnalyticsEngine):
        super().__init__("DynamicPricingService")
        self.neo4j = neo4j_conn
        self.analytics = analytics_engine
    
    async def optimize_room_rates(
        self, 
        room_types: Optional[List[str]] = None,
        date_range: int = 30
    ) -> List[PricingRecommendation]:
        """Generate pricing recommendations for room types"""
        
        # Get available room types
        if not room_types:
            room_types = await self._get_all_room_types()
        
        recommendations = []
        
        for room_type in room_types:
            # Generate recommendation for each room type
            recommendation = await self._generate_pricing_recommendation(room_type, date_range)
            if recommendation:
                recommendations.append(recommendation)
        
        return recommendations
    
    async def monitor_competitor_pricing(self) -> Dict[str, Any]:
        """Monitor and analyze competitor pricing"""
        
        # Get competitor data (would integrate with web scraping or API)
        competitor_data = await self._collect_competitor_rates()
        
        # Analyze pricing trends
        analysis = {
            "collection_time": datetime.now(),
            "competitor_count": len(competitor_data),
            "average_rates": {},
            "pricing_trends": {},
            "opportunities": [],
            "threats": []
        }
        
        # Group by room type
        rates_by_room_type = {}
        for rate in competitor_data:
            room_type = rate.room_type
            if room_type not in rates_by_room_type:
                rates_by_room_type[room_type] = []
            rates_by_room_type[room_type].append(rate)
        
        # Analyze each room type
        for room_type, rates in rates_by_room_type.items():
            avg_rate = np.mean([r.rate for r in rates])
            min_rate = min(r.rate for r in rates)
            max_rate = max(r.rate for r in rates)
            
            analysis["average_rates"][room_type] = {
                "average": avg_rate,
                "minimum": min_rate,
                "maximum": max_rate,
                "competitor_count": len(rates)
            }
            
            # Check our position
            our_current_rate = await self._get_current_rate(room_type)
            
            if our_current_rate:
                position = (our_current_rate - min_rate) / (max_rate - min_rate) if max_rate > min_rate else 0.5
                
                if position > 0.8:  # We're priced high
                    analysis["threats"].append({
                        "room_type": room_type,
                        "issue": "OVERPRICED",
                        "our_rate": our_current_rate,
                        "market_avg": avg_rate,
                        "recommendation": "Consider rate reduction"
                    })
                elif position < 0.2:  # We're priced low
                    analysis["opportunities"].append({
                        "room_type": room_type,
                        "opportunity": "UNDERPRICED",
                        "our_rate": our_current_rate,
                        "market_avg": avg_rate,
                        "potential_lift": avg_rate - our_current_rate
                    })
        
        return analysis
    
    async def optimize_revenue(
        self, 
        date_range: int = 90
    ) -> List[RevenueOptimization]:
        """Generate revenue optimization recommendations"""
        
        optimizations = []
        
        # Get room types and their current occupancy/rates
        room_types = await self._get_all_room_types()
        
        for room_type in room_types:
            # For each day in the date range
            for days_ahead in range(date_range):
                target_date = datetime.now() + timedelta(days=days_ahead)
                
                optimization = await self._generate_revenue_optimization(
                    room_type, target_date
                )
                
                if optimization:
                    optimizations.append(optimization)
        
        # Sort by revenue lift
        optimizations.sort(key=lambda x: x.revenue_lift, reverse=True)
        
        return optimizations[:50]  # Top 50 optimization opportunities
    
    async def analyze_market_conditions(self) -> MarketCondition:
        """Analyze current market conditions"""
        
        # Get demand indicators
        demand_metrics = await self._get_demand_metrics()
        overall_demand = self._determine_demand_level(demand_metrics)
        
        # Analyze competitor trends
        competitor_trend = await self._analyze_competitor_trends()
        
        # Get market events
        market_events = await self._get_market_events()
        local_events = await self._get_local_events()
        
        # Calculate seasonality factor
        seasonality = await self._calculate_seasonality_factor()
        
        # Weather impact (if available)
        weather_impact = await self._get_weather_impact()
        
        return MarketCondition(
            overall_demand=overall_demand,
            competitor_pricing_trend=competitor_trend,
            market_events=market_events,
            seasonality_factor=seasonality,
            weather_impact=weather_impact,
            local_events=local_events
        )
    
    async def forecast_demand(
        self, 
        room_type: str, 
        days_ahead: int = 30
    ) -> Dict[str, Any]:
        """Forecast demand for specific room type"""
        
        # Get historical demand data
        historical_data = await self._get_historical_demand(room_type, 90)
        
        # Use analytics engine for forecasting
        forecast = await self.analytics.forecast_demand(
            room_type, historical_data, days_ahead
        )
        
        # Add confidence intervals
        confidence_intervals = await self._calculate_confidence_intervals(
            historical_data, forecast
        )
        
        return {
            "room_type": room_type,
            "forecast_days": days_ahead,
            "daily_forecast": forecast,
            "confidence_intervals": confidence_intervals,
            "forecast_confidence": 0.8,  # Would be calculated based on model accuracy
            "key_drivers": await self._identify_demand_drivers(room_type, historical_data)
        }
    
    async def generate_pricing_strategy(
        self, 
        business_objectives: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate comprehensive pricing strategy"""
        
        # Get market conditions
        market_conditions = await self.analyze_market_conditions()
        
        # Get current performance metrics
        performance_metrics = await self._get_performance_metrics()
        
        # Generate strategy based on objectives
        strategy = {
            "primary_objective": business_objectives.get("objective", "MAXIMIZE_REVENUE"),
            "market_conditions": market_conditions.dict(),
            "current_performance": performance_metrics,
            "recommended_strategies": {},
            "implementation_plan": {}
        }
        
        # Room type specific strategies
        room_types = await self._get_all_room_types()
        
        for room_type in room_types:
            room_strategy = await self._generate_room_type_strategy(
                room_type, business_objectives, market_conditions
            )
            strategy["recommended_strategies"][room_type] = room_strategy
        
        # Implementation timeline
        strategy["implementation_plan"] = await self._create_implementation_timeline(
            strategy["recommended_strategies"]
        )
        
        return strategy
    
    async def _get_all_room_types(self) -> List[str]:
        """Get all available room types"""
        
        query = """
        MATCH (r:Room)
        RETURN DISTINCT r.room_type as room_type
        """
        
        result = await self.neo4j.execute_query(query)
        
        return [record["room_type"] for record in result]
    
    async def _generate_pricing_recommendation(
        self, 
        room_type: str, 
        date_range: int
    ) -> Optional[PricingRecommendation]:
        """Generate pricing recommendation for room type"""
        
        # Get current rate
        current_rate = await self._get_current_rate(room_type)
        if not current_rate:
            return None
        
        # Get demand indicators
        demand_metrics = await self._get_demand_metrics(room_type)
        occupancy_rate = demand_metrics.get("occupancy_rate", 0.0)
        demand_level = self._determine_demand_level(demand_metrics)
        
        # Get competitor rates
        competitor_rates = await self._get_competitor_rates(room_type)
        avg_competitor_rate = np.mean([r.rate for r in competitor_rates]) if competitor_rates else current_rate
        
        # Use analytics to determine optimal rate
        optimal_rate = await self._calculate_optimal_rate(
            room_type, current_rate, demand_metrics, competitor_rates
        )
        
        # Calculate rate change
        rate_change_percentage = ((optimal_rate - current_rate) / current_rate * 100) if current_rate > 0 else 0
        
        # Determine strategy
        strategy = await self._determine_pricing_strategy(
            demand_level, occupancy_rate, rate_change_percentage
        )
        
        # Generate reasoning
        reasoning = await self._generate_pricing_reasoning(
            current_rate, optimal_rate, demand_metrics, competitor_rates
        )
        
        recommendation = PricingRecommendation(
            room_type=room_type,
            current_rate=current_rate,
            recommended_rate=optimal_rate,
            rate_change_percentage=rate_change_percentage,
            demand_level=demand_level,
            occupancy_rate=occupancy_rate,
            competitor_avg_rate=avg_competitor_rate,
            confidence_score=await self._calculate_confidence_score(room_type),
            strategy=strategy,
            reasoning=reasoning,
            valid_until=datetime.now() + timedelta(hours=24)
        )
        
        return recommendation
    
    async def _collect_competitor_rates(self) -> List[CompetitorRate]:
        """Collect competitor rates (simulated)"""
        
        # In real implementation, this would integrate with:
        # - Web scraping of competitor websites
        # - API connections to rate shopping services
        # - Channel manager competitive intelligence
        
        # Simulated data for demonstration
        competitors = [
            {"id": "comp1", "name": "Grand Hotel", "room_type": "STANDARD", "rate": 250},
            {"id": "comp2", "name": "Luxury Suites", "room_type": "DELUXE", "rate": 350},
            {"id": "comp3", "name": "Budget Inn", "room_type": "STANDARD", "rate": 180},
            {"id": "comp4", "name": "Business Hotel", "room_type": "EXECUTIVE", "rate": 400},
        ]
        
        competitor_rates = []
        
        for comp in competitors:
            rate = CompetitorRate(
                competitor_id=comp["id"],
                competitor_name=comp["name"],
                room_type=comp["room_type"],
                rate=comp["rate"],
                currency="USD",
                collected_at=datetime.now(),
                confidence_score=0.9
            )
            competitor_rates.append(rate)
        
        return competitor_rates
    
    async def _get_current_rate(self, room_type: str) -> Optional[float]:
        """Get current rate for room type"""
        
        query = """
        MATCH (r:Room {room_type: $room_type, status: 'AVAILABLE'})
        RETURN avg(r.current_rate) as avg_rate
        """
        
        result = await self.neo4j.execute_query(query, {"room_type": room_type})
        
        return result[0]["avg_rate"] if result else None
    
    async def _get_demand_metrics(self, room_type: Optional[str] = None) -> Dict[str, Any]:
        """Get demand metrics"""
        
        base_query = """
        MATCH (r:Room)
        """
        
        if room_type:
            base_query += "WHERE r.room_type = $room_type "
        
        base_query += """
        OPTIONAL MATCH (r)-[:HAS_RESERVATION]->(res:Reservation)
        WHERE res.check_in_date >= date() 
          AND res.check_in_date <= date() + duration('P30D')
        WITH r, count(res) as upcoming_bookings
        OPTIONAL MATCH (r)-[:HAS_RESERVATION]->(past_res:Reservation)
        WHERE past_res.check_in_date >= date() - duration('P30D')
          AND past_res.check_in_date < date()
        RETURN 
            count(r) as total_rooms,
            count(DISTINCT CASE WHEN r.status = 'OCCUPIED' THEN r END) as occupied_rooms,
            count(DISTINCT CASE WHEN r.status = 'AVAILABLE' THEN r END) as available_rooms,
            avg(upcoming_bookings) as avg_upcoming_bookings
        """
        
        params = {}
        if room_type:
            params["room_type"] = room_type
        
        result = await self.neo4j.execute_query(base_query, params)
        
        if not result:
            return {}
        
        data = result[0]
        total_rooms = data.get("total_rooms", 1)
        occupied_rooms = data.get("occupied_rooms", 0)
        available_rooms = data.get("available_rooms", 0)
        avg_upcoming = data.get("avg_upcoming_bookings", 0)
        
        return {
            "total_rooms": total_rooms,
            "occupied_rooms": occupied_rooms,
            "available_rooms": available_rooms,
            "occupancy_rate": occupied_rooms / total_rooms,
            "availability_rate": available_rooms / total_rooms,
            "booking_trend": avg_upcoming,
            "demand_pressure": (total_rooms - available_rooms) / total_rooms
        }
    
    def _determine_demand_level(self, demand_metrics: Dict[str, Any]) -> DemandLevel:
        """Determine demand level based on metrics"""
        
        occupancy_rate = demand_metrics.get("occupancy_rate", 0)
        demand_pressure = demand_metrics.get("demand_pressure", 0)
        booking_trend = demand_metrics.get("booking_trend", 0)
        
        # Composite demand score
        demand_score = (occupancy_rate * 0.5 + demand_pressure * 0.3 + min(1.0, booking_trend / 10) * 0.2)
        
        if demand_score >= 0.9:
            return DemandLevel.PEAK
        elif demand_score >= 0.7:
            return DemandLevel.HIGH
        elif demand_score >= 0.5:
            return DemandLevel.MODERATE
        else:
            return DemandLevel.LOW
    
    async def _calculate_optimal_rate(
        self, 
        room_type: str, 
        current_rate: float, 
        demand_metrics: Dict[str, Any], 
        competitor_rates: List[CompetitorRate]
    ) -> float:
        """Calculate optimal room rate"""
        
        base_rate = current_rate
        
        # Adjust based on demand
        demand_level = self._determine_demand_level(demand_metrics)
        demand_multipliers = {
            DemandLevel.LOW: 0.9,
            DemandLevel.MODERATE: 1.0,
            DemandLevel.HIGH: 1.15,
            DemandLevel.PEAK: 1.25
        }
        
        demand_adjustment = demand_multipliers[demand_level]
        
        # Adjust based on competitor rates
        if competitor_rates:
            avg_competitor_rate = np.mean([r.rate for r in competitor_rates])
            competitor_adjustment = avg_competitor_rate / current_rate
        else:
            competitor_adjustment = 1.0
        
        # Apply constraints
        competitor_adjustment = max(0.8, min(1.2, competitor_adjustment))  # Limit extreme adjustments
        
        # Calculate optimal rate
        optimal_rate = base_rate * demand_adjustment * competitor_adjustment
        
        # Apply business rules (minimum rate, maximum rate)
        min_rate = await self._get_minimum_rate(room_type)
        max_rate = await self._get_maximum_rate(room_type)
        
        optimal_rate = max(min_rate, min(max_rate, optimal_rate))
        
        return round(optimal_rate, 2)
    
    async def _determine_pricing_strategy(
        self, 
        demand_level: DemandLevel, 
        occupancy_rate: float, 
        rate_change_percentage: float
    ) -> PricingStrategy:
        """Determine appropriate pricing strategy"""
        
        if demand_level == DemandLevel.PEAK and occupancy_rate > 0.9:
            return PricingStrategy.YIELD_MANAGEMENT
        elif demand_level == DemandLevel.HIGH:
            return PricingStrategy.DYNAMIC
        elif abs(rate_change_percentage) < 5:
            return PricingStrategy.COMPETITIVE
        elif rate_change_percentage > 10:
            return PricingStrategy.PREMIUM
        else:
            return PricingStrategy.VALUE
    
    async def _generate_pricing_reasoning(
        self, 
        current_rate: float, 
        optimal_rate: float, 
        demand_metrics: Dict[str, Any], 
        competitor_rates: List[CompetitorRate]
    ) -> List[str]:
        """Generate reasoning for price recommendation"""
        
        reasoning = []
        
        demand_level = self._determine_demand_level(demand_metrics)
        
        # Demand-based reasoning
        if demand_level == DemandLevel.PEAK:
            reasoning.append(f"Peak demand detected with {demand_metrics.get('occupancy_rate', 0):.1%} occupancy")
        elif demand_level == DemandLevel.HIGH:
            reasoning.append(f"High demand period with strong booking trends")
        elif demand_level == DemandLevel.LOW:
            reasoning.append(f"Low demand period requiring rate optimization")
        
        # Rate change reasoning
        if optimal_rate > current_rate * 1.05:
            reasoning.append("Rate increase justified by market conditions")
        elif optimal_rate < current_rate * 0.95:
            reasoning.append("Rate reduction recommended to improve competitiveness")
        
        # Competitor reasoning
        if competitor_rates:
            avg_competitor = np.mean([r.rate for r in competitor_rates])
            if optimal_rate > avg_competitor:
                reasoning.append("Positioning above market average")
            else:
                reasoning.append("Competitive positioning against market")
        
        return reasoning
    
    async def _calculate_confidence_score(self, room_type: str) -> float:
        """Calculate confidence score for recommendation"""
        
        # Get historical accuracy
        query = """
        MATCH (r:Room {room_type: $room_type})
        OPTIONAL MATCH (r)-[:HAS_RESERVATION]->(res:Reservation)
        WHERE res.check_in_date >= date() - duration('P90D')
        RETURN 
            count(res) as historical_bookings,
            avg(res.actual_rate) as avg_historical_rate
        """
        
        result = await self.neo4j.execute_query(query, {"room_type": room_type})
        
        if not result:
            return 0.5
        
        data = result[0]
        historical_bookings = data.get("historical_bookings", 0)
        
        # Higher confidence with more historical data
        base_confidence = min(0.9, 0.5 + historical_bookings / 100)
        
        return base_confidence
    
    async def _get_competitor_rates(self, room_type: str) -> List[CompetitorRate]:
        """Get competitor rates for room type"""
        
        all_rates = await self._collect_competitor_rates()
        return [r for r in all_rates if r.room_type == room_type]
    
    async def _generate_revenue_optimization(
        self, 
        room_type: str, 
        target_date: datetime
    ) -> Optional[RevenueOptimization]:
        """Generate revenue optimization for specific date"""
        
        # Get current rate and expected occupancy
        current_rate = await self._get_current_rate(room_type)
        if not current_rate:
            return None
        
        expected_occupancy = await self._predict_occupancy(room_type, target_date)
        
        # Calculate optimal rate for that date
        date_metrics = await self._get_date_demand_metrics(room_type, target_date)
        optimal_rate = await self._calculate_optimal_rate(
            room_type, current_rate, date_metrics, []
        )
        
        # Calculate revenue
        total_rooms = await self._get_total_rooms(room_type)
        expected_revenue = optimal_rate * total_rooms * expected_occupancy
        current_revenue = current_rate * total_rooms * expected_occupancy
        
        revenue_lift = expected_revenue - current_revenue
        
        # Determine strategy
        strategy = await self._determine_pricing_strategy(
            self._determine_demand_level(date_metrics), expected_occupancy,
            ((optimal_rate - current_rate) / current_rate * 100)
        )
        
        # Risk assessment
        risk_assessment = await self._assess_optimization_risk(
            room_type, target_date, optimal_rate
        )
        
        return RevenueOptimization(
            room_type=room_type,
            date=target_date,
            current_rate=current_rate,
            optimal_rate=optimal_rate,
            expected_occupancy=expected_occupancy,
            expected_revenue=expected_revenue,
            revenue_lift=revenue_lift,
            strategy_applied=strategy,
            risk_assessment=risk_assessment
        )
    
    async def _predict_occupancy(self, room_type: str, target_date: datetime) -> float:
        """Predict occupancy for specific date"""
        
        # Get historical occupancy for similar days
        query = """
        MATCH (r:Room {room_type: $room_type})-[:HAS_RESERVATION]->(res:Reservation)
        WHERE res.check_in_date >= date() - duration('P365D')
          AND dayOfWeek(res.check_in_date) = dayOfWeek($target_date)
        WITH date(res.check_in_date) as check_date, count(res) as bookings
        RETURN avg(bookings) as avg_bookings
        """
        
        result = await self.neo4j.execute_query(
            query, 
            {"room_type": room_type, "target_date": target_date.isoformat()}
        )
        
        if not result:
            return 0.5  # Default prediction
        
        avg_bookings = result[0]["avg_bookings"]
        total_rooms = await self._get_total_rooms(room_type)
        
        return min(1.0, avg_bookings / total_rooms)
    
    async def _get_total_rooms(self, room_type: str) -> int:
        """Get total number of rooms for room type"""
        
        query = """
        MATCH (r:Room {room_type: $room_type})
        RETURN count(r) as total_rooms
        """
        
        result = await self.neo4j.execute_query(query, {"room_type": room_type})
        
        return result[0]["total_rooms"] if result else 1
    
    async def _get_date_demand_metrics(
        self, 
        room_type: str, 
        target_date: datetime
    ) -> Dict[str, Any]:
        """Get demand metrics for specific date"""
        
        # Check existing bookings for that date
        query = """
        MATCH (r:Room {room_type: $room_type})-[:HAS_RESERVATION]->(res:Reservation)
        WHERE res.check_in_date = date($target_date)
        RETURN 
            count(res) as current_bookings,
            avg(res.rate) as avg_booking_rate
        """
        
        result = await self.neo4j.execute_query(
            query, 
            {"room_type": room_type, "target_date": target_date.isoformat()}
        )
        
        if not result:
            return {"occupancy_rate": 0, "booking_rate": 0}
        
        data = result[0]
        total_rooms = await self._get_total_rooms(room_type)
        current_bookings = data.get("current_bookings", 0)
        
        return {
            "occupancy_rate": current_bookings / total_rooms,
            "booking_rate": data.get("avg_booking_rate", 0),
            "current_bookings": current_bookings
        }
    
    async def _assess_optimization_risk(
        self, 
        room_type: str, 
        target_date: datetime, 
        optimal_rate: float
    ) -> str:
        """Assess risk level of optimization"""
        
        current_rate = await self._get_current_rate(room_type)
        if not current_rate:
            return "UNKNOWN"
        
        rate_change = abs((optimal_rate - current_rate) / current_rate)
        
        # Check how far in advance
        days_until = (target_date - datetime.now()).days
        
        # Risk factors: large rate changes, short notice, low demand
        risk_score = 0
        
        if rate_change > 0.2:  # >20% change
            risk_score += 0.3
        
        if days_until < 7:  # Less than a week
            risk_score += 0.2
        
        # Get demand for that date
        date_metrics = await self._get_date_demand_metrics(room_type, target_date)
        if date_metrics.get("occupancy_rate", 0) < 0.3:  # Low occupancy
            risk_score += 0.2
        
        if risk_score >= 0.5:
            return "HIGH"
        elif risk_score >= 0.3:
            return "MEDIUM"
        else:
            return "LOW"
    
    # Additional helper methods
    async def _analyze_competitor_trends(self) -> str:
        """Analyze competitor pricing trends"""
        
        # Get historical competitor rates (simplified)
        return "STABLE"  # Would analyze actual trends
    
    async def _get_market_events(self) -> List[str]:
        """Get major market events"""
        
        return [
            "Holiday Season Approaching",
            "Major Conference in City"
        ]
    
    async def _get_local_events(self) -> List[str]:
        """Get local events affecting demand"""
        
        return [
            "City Marathon",
            "Trade Show"
        ]
    
    async def _calculate_seasonality_factor(self) -> float:
        """Calculate seasonality factor"""
        
        month = datetime.now().month
        
        # Simple seasonality mapping
        seasonal_multipliers = {
            1: 0.8,   # January - post-holiday
            2: 0.85,  # February - low season
            3: 0.9,   # March - shoulder
            4: 1.0,   # April - normal
            5: 1.1,   # May - high season
            6: 1.2,   # June - peak
            7: 1.25,  # July - peak summer
            8: 1.25,  # August - peak summer
            9: 1.1,   # September - shoulder
            10: 1.0,  # October - normal
            11: 0.95, # November - pre-holiday
            12: 1.15  # December - holiday season
        }
        
        return seasonal_multipliers.get(month, 1.0)
    
    async def _get_weather_impact(self) -> Optional[str]:
        """Get weather impact on demand"""
        
        # Would integrate with weather API
        return None
    
    async def _get_historical_demand(self, room_type: str, days_back: int) -> List[Dict[str, Any]]:
        """Get historical demand data"""
        
        query = f"""
        MATCH (r:Room {{room_type: $room_type}})-[:HAS_RESERVATION]->(res:Reservation)
        WHERE res.check_in_date >= date() - duration('P{days_back}D')
        WITH date(res.check_in_date) as check_date, count(res) as daily_bookings
        RETURN check_date, daily_bookings
        ORDER BY check_date
        """
        
        result = await self.neo4j.execute_query(
            query, 
            {"room_type": room_type}
        )
        
        return [
            {"date": record["check_date"], "bookings": record["daily_bookings"]}
            for record in result
        ]
    
    async def _calculate_confidence_intervals(
        self, 
        historical_data: List[Dict[str, Any]], 
        forecast: List[float]
    ) -> Dict[str, List[float]]:
        """Calculate confidence intervals for forecast"""
        
        # Simplified confidence interval calculation
        if len(historical_data) < 10:
            return {"lower": [0, 0], "upper": [100, 100]}  # Wide intervals
        
        bookings = [d["bookings"] for d in historical_data]
        std_dev = np.std(bookings)
        
        lower_bounds = [max(0, f - 1.96 * std_dev) for f in forecast]
        upper_bounds = [f + 1.96 * std_dev for f in forecast]
        
        return {
            "lower": lower_bounds,
            "upper": upper_bounds
        }
    
    async def _identify_demand_drivers(
        self, 
        room_type: str, 
        historical_data: List[Dict[str, Any]]
    ) -> List[str]:
        """Identify key drivers of demand"""
        
        drivers = []
        
        # Analyze patterns in historical data
        if len(historical_data) > 30:
            bookings = [d["bookings"] for d in historical_data]
            
            # Check for weekly patterns
            if len(bookings) >= 7:
                weekend_avg = np.mean(bookings[-3:])  # Last 3 days (weekend)
                weekday_avg = np.mean(bookings[-7:-3])  # Previous 4 days (weekday)
                
                if weekend_avg > weekday_avg * 1.2:
                    drivers.append("Weekend Demand")
                elif weekday_avg > weekend_avg * 1.2:
                    drivers.append("Weekday Business Demand")
        
        # Add general drivers
        drivers.extend(["Seasonal Patterns", "Competitive Positioning"])
        
        return drivers
    
    async def _get_performance_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        
        query = """
        MATCH (r:Room)-[:HAS_RESERVATION]->(res:Reservation)
        WHERE res.check_in_date >= date() - duration('P30D')
        RETURN 
            count(res) as total_bookings,
            avg(res.rate) as avg_rate,
            sum(res.total_amount) as total_revenue
        """
        
        result = await self.neo4j.execute_query(query)
        
        if not result:
            return {}
        
        data = result[0]
        total_rooms = await self._get_total_rooms("STANDARD")  # Sample room type
        
        return {
            "total_bookings": data.get("total_bookings", 0),
            "average_rate": data.get("avg_rate", 0),
            "total_revenue": data.get("total_revenue", 0),
            "occupancy_rate": data.get("total_bookings", 0) / (total_rooms * 30),
            "revpar": data.get("total_revenue", 0) / (total_rooms * 30)
        }
    
    async def _generate_room_type_strategy(
        self, 
        room_type: str, 
        business_objectives: Dict[str, Any], 
        market_conditions: MarketCondition
    ) -> Dict[str, Any]:
        """Generate strategy for specific room type"""
        
        current_rate = await self._get_current_rate(room_type)
        demand_metrics = await self._get_demand_metrics(room_type)
        
        return {
            "room_type": room_type,
            "current_position": {
                "rate": current_rate,
                "demand_level": self._determine_demand_level(demand_metrics).value,
                "occupancy_rate": demand_metrics.get("occupancy_rate", 0)
            },
            "recommended_approach": await self._determine_pricing_strategy(
                market_conditions.overall_demand, 
                demand_metrics.get("occupancy_rate", 0),
                0  # No rate change for baseline
            ).value,
            "target_metrics": {
                "occupancy_target": 0.85,
                "rate_target": current_rate * 1.1,
                "revenue_per_room_target": current_rate * 0.85 * 1.1
            }
        }
    
    async def _create_implementation_timeline(
        self, 
        strategies: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create implementation timeline for pricing strategies"""
        
        return {
            "immediate_actions": {
                "timeline": "Next 7 days",
                "actions": [
                    "Update rate structures in PMS",
                    "Configure channel manager rules",
                    "Set up rate monitoring alerts"
                ]
            },
            "short_term_optimizations": {
                "timeline": "30 days",
                "actions": [
                    "Implement dynamic pricing rules",
                    "Launch competitive pricing analysis",
                    "Optimize channel distribution"
                ]
            },
            "long_term_enhancements": {
                "timeline": "90 days",
                "actions": [
                    "Deploy AI-powered rate recommendations",
                    "Integrate real-time market data",
                    "Implement advanced revenue management"
                ]
            }
        }
    
    async def _get_minimum_rate(self, room_type: str) -> float:
        """Get minimum rate constraint"""
        
        query = """
        MATCH (r:Room {room_type: $room_type})
        RETURN min(r.min_rate) as min_rate
        """
        
        result = await self.neo4j.execute_query(query, {"room_type": room_type})
        
        return result[0]["min_rate"] if result else 50.0  # Default minimum
    
    async def _get_maximum_rate(self, room_type: str) -> float:
        """Get maximum rate constraint"""
        
        query = """
        MATCH (r:Room {room_type: $room_type})
        RETURN max(r.max_rate) as max_rate
        """
        
        result = await self.neo4j.execute_query(query, {"room_type": room_type})
        
        return result[0]["max_rate"] if result else 1000.0  # Default maximum