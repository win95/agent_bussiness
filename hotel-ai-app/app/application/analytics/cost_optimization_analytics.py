from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any, Tuple
from pydantic import BaseModel, Field
from enum import Enum
import numpy as np

from app.domain.services.inventory_management_service import InventoryManagementService, CostOptimization, InventoryType
from app.core.neo4j_db import Neo4jConnection
from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
from app.infrastructure.business_tools.base_business_tool import BaseBusinessTool


class CostCategory(str, Enum):
    INVENTORY = "INVENTORY"
    LABOR = "LABOR"
    ENERGY = "ENERGY"
    MAINTENANCE = "MAINTENANCE"
    EQUIPMENT = "EQUIPMENT"
    OVERHEAD = "OVERHEAD"
    SUPPLIES = "SUPPLIES"
    WASTE = "WASTE"


class CostTrend(BaseModel):
    category: CostCategory
    monthly_costs: List[float]
    trend_direction: str  # INCREASING, DECREASING, STABLE
    trend_percentage: float
    monthly_average: float
    forecast_next_month: float
    variance_from_budget: float


class EnergyConsumption(BaseModel):
    department_id: str
    department_name: str
    current_monthly_kwh: float
    previous_monthly_kwh: float
    percentage_change: float
    cost_per_kwh: float
    monthly_cost: float
    optimization_potential: float
    recommendations: List[str]


class VendorPerformance(BaseModel):
    vendor_id: str
    vendor_name: str
    total_spend: float
    on_time_delivery_rate: float
    quality_score: float
    price_competitiveness: float
    contract_renewal_date: datetime
    negotiation_leverage: str  # HIGH, MEDIUM, LOW
    cost_reduction_opportunity: float


class CostOptimizationAnalytics(BaseBusinessTool):
    """Advanced cost optimization analytics for operational efficiency"""
    
    def __init__(self, neo4j_conn: Neo4jConnection, analytics_engine: AdvancedAnalyticsEngine):
        super().__init__("CostOptimizationAnalytics")
        self.neo4j = neo4j_conn
        self.analytics = analytics_engine
        self.inventory_service = None  # Will be injected via ServiceRegistry
    
    def set_inventory_service(self, inventory_service: InventoryManagementService):
        """Inject inventory service dependency"""
        self.inventory_service = inventory_service
    
    async def analyze_cost_trends(
        self, 
        months_back: int = 12,
        forecast_months: int = 3
    ) -> List[CostTrend]:
        """Analyze cost trends across all categories with forecasting"""
        
        cost_trends = []
        
        for category in CostCategory:
            # Get historical cost data
            historical_costs = await self._get_historical_costs(category, months_back)
            
            if not historical_costs:
                continue
            
            # Calculate trend
            trend_direction, trend_percentage = self._calculate_cost_trend(historical_costs)
            monthly_average = np.mean(historical_costs)
            
            # Forecast next month
            forecast_next_month = await self._forecast_next_cost(historical_costs, category)
            
            # Get budget for variance calculation
            budget = await self._get_category_budget(category)
            variance_from_budget = ((forecast_next_month - budget) / budget * 100) if budget > 0 else 0
            
            trend = CostTrend(
                category=category,
                monthly_costs=historical_costs,
                trend_direction=trend_direction,
                trend_percentage=trend_percentage,
                monthly_average=monthly_average,
                forecast_next_month=forecast_next_month,
                variance_from_budget=variance_from_budget
            )
            cost_trends.append(trend)
        
        return cost_trends
    
    async def analyze_energy_consumption(self) -> List[EnergyConsumption]:
        """Analyze energy consumption across departments and identify optimization opportunities"""
        
        query = """
        MATCH (d:Department)
        OPTIONAL MATCH (d)-[:HAS_METER]->(m:EnergyMeter)
        OPTIONAL MATCH (m)-[:MEASURED]->(r:Reading)
        WHERE r.timestamp >= datetime() - duration('P60D')
        WITH d, m, 
             avg(CASE WHEN r.timestamp >= datetime() - duration('P30D') THEN r.kwh ELSE NULL END) as current_month,
             avg(CASE WHEN r.timestamp < datetime() - duration('P30D') 
                   AND r.timestamp >= datetime() - duration('P60D') THEN r.kwh ELSE NULL END) as previous_month
        RETURN 
            d.id as department_id,
            d.name as department_name,
            current_month,
            previous_month,
            m.cost_per_kwh as cost_per_kwh
        """
        
        result = await self.neo4j.execute_query(query)
        energy_consumptions = []
        
        for record in result:
            department_id = record["department_id"]
            department_name = record["department_name"]
            current_kwh = record.get("current_month", 0) or 0
            previous_kwh = record.get("previous_month", 0) or 0
            cost_per_kwh = record.get("cost_per_kwh", 0.12)  # Default $0.12 per kWh
            
            # Calculate percentage change
            percentage_change = ((current_kwh - previous_kwh) / previous_kwh * 100) if previous_kwh > 0 else 0
            
            # Calculate monthly cost
            monthly_cost = current_kwh * cost_per_kwh
            
            # Calculate optimization potential
            optimization_potential = await self._calculate_energy_optimization_potential(
                department_id, current_kwh, cost_per_kwh
            )
            
            # Generate recommendations
            recommendations = await self._generate_energy_recommendations(
                department_id, percentage_change, optimization_potential
            )
            
            consumption = EnergyConsumption(
                department_id=department_id,
                department_name=department_name,
                current_monthly_kwh=current_kwh,
                previous_monthly_kwh=previous_kwh,
                percentage_change=percentage_change,
                cost_per_kwh=cost_per_kwh,
                monthly_cost=monthly_cost,
                optimization_potential=optimization_potential,
                recommendations=recommendations
            )
            energy_consumptions.append(consumption)
        
        return energy_consumptions
    
    async def analyze_vendor_performance(self) -> List[VendorPerformance]:
        """Analyze vendor performance and identify cost reduction opportunities"""
        
        query = """
        MATCH (v:Vendor)
        OPTIONAL MATCH (v)-[:SUPPLIED]->(i:Inventory)
        OPTIONAL MATCH (i)-[:USED_IN]->(t:Transaction)
        WHERE t.timestamp >= datetime() - duration('P365D')
        OPTIONAL MATCH (v)-[:HAS_DELIVERY]->(d:Delivery)
        WHERE d.timestamp >= datetime() - duration('P365D')
        OPTIONAL MATCH (d)-[:HAS_ISSUE]->(issue:QualityIssue)
        RETURN 
            v.id as vendor_id,
            v.name as vendor_name,
            v.contract_renewal_date as renewal_date,
            sum(t.quantity * i.unit_cost) as total_spend,
            count(DISTINCT d) as total_deliveries,
            sum(CASE WHEN d.on_time = true THEN 1 ELSE 0 END) as on_time_deliveries,
            count(issue) as quality_issues
        """
        
        result = await self.neo4j.execute_query(query)
        vendor_performances = []
        
        for record in result:
            vendor_id = record["vendor_id"]
            vendor_name = record["vendor_name"]
            renewal_date = datetime.fromisoformat(record["renewal_date"]) if record["renewal_date"] else datetime.now() + timedelta(days=365)
            total_spend = record.get("total_spend", 0) or 0
            total_deliveries = record.get("total_deliveries", 0) or 0
            on_time_deliveries = record.get("on_time_deliveries", 0) or 0
            quality_issues = record.get("quality_issues", 0) or 0
            
            # Calculate metrics
            on_time_delivery_rate = (on_time_deliveries / total_deliveries) if total_deliveries > 0 else 1.0
            quality_score = max(0, 1 - (quality_issues / max(total_deliveries, 1)))
            
            # Price competitiveness (compare to market average - simplified)
            price_competitiveness = await self._calculate_price_competitiveness(vendor_id, total_spend)
            
            # Negotiation leverage
            negotiation_leverage = self._determine_negotiation_leverage(
                total_spend, on_time_delivery_rate, quality_score, renewal_date
            )
            
            # Cost reduction opportunity
            cost_reduction_opportunity = await self._calculate_vendor_cost_reduction_opportunity(
                vendor_id, total_spend, price_competitiveness, negotiation_leverage
            )
            
            performance = VendorPerformance(
                vendor_id=vendor_id,
                vendor_name=vendor_name,
                total_spend=total_spend,
                on_time_delivery_rate=on_time_delivery_rate,
                quality_score=quality_score,
                price_competitiveness=price_competitiveness,
                contract_renewal_date=renewal_date,
                negotiation_leverage=negotiation_leverage,
                cost_reduction_opportunity=cost_reduction_opportunity
            )
            vendor_performances.append(performance)
        
        # Sort by cost reduction opportunity
        vendor_performances.sort(key=lambda x: x.cost_reduction_opportunity, reverse=True)
        
        return vendor_performances
    
    async def generate_comprehensive_optimization_report(self) -> Dict[str, Any]:
        """Generate comprehensive cost optimization report"""
        
        # Get all analyses
        cost_trends = await self.analyze_cost_trends()
        energy_consumption = await self.analyze_energy_consumption()
        vendor_performances = await self.analyze_vendor_performance()
        
        # Get inventory optimizations
        inventory_optimizations = []
        if self.inventory_service:
            inventory_optimizations = await self.inventory_service.optimize_costs()
        
        # Calculate total optimization potential
        total_energy_savings = sum(e.optimization_potential for e in energy_consumption)
        total_vendor_savings = sum(v.cost_reduction_opportunity for v in vendor_performances)
        total_inventory_savings = sum(o.potential_savings for o in inventory_optimizations)
        
        total_optimization_potential = total_energy_savings + total_vendor_savings + total_inventory_savings
        
        # Generate actionable recommendations
        recommendations = []
        
        # Energy recommendations
        for energy in energy_consumption:
            if energy.optimization_potential > 1000:  # More than $1000 potential
                recommendations.extend([
                    {
                        "category": "ENERGY",
                        "department": energy.department_name,
                        "potential_savings": energy.optimization_potential,
                        "actions": energy.recommendations,
                        "priority": "HIGH" if energy.optimization_potential > 5000 else "MEDIUM"
                    }
                ])
        
        # Vendor recommendations
        for vendor in vendor_performances[:5]:  # Top 5 opportunities
            if vendor.cost_reduction_opportunity > 500:
                recommendations.append({
                    "category": "VENDOR_NEGOTIATION",
                    "vendor": vendor.vendor_name,
                    "potential_savings": vendor.cost_reduction_opportunity,
                    "leverage": vendor.negotiation_leverage,
                    "actions": [
                        f"Schedule contract renewal discussion by {vendor.contract_renewal_date.strftime('%Y-%m-%d')}",
                        "Request volume discounts",
                        "Explore alternative suppliers",
                        "Negotiate better payment terms"
                    ],
                    "priority": "HIGH" if vendor.negotiation_leverage == "HIGH" else "MEDIUM"
                })
        
        # Inventory recommendations
        for inventory in inventory_optimizations[:5]:  # Top 5 opportunities
            if inventory.potential_savings > 200:
                recommendations.append({
                    "category": "INVENTORY_OPTIMIZATION",
                    "inventory_id": inventory.inventory_id,
                    "potential_savings": inventory.potential_savings,
                    "strategies": inventory.optimization_strategies,
                    "priority": "HIGH" if inventory.potential_savings > 1000 else "MEDIUM"
                })
        
        # Identify cost trends needing attention
        concerning_trends = [
            trend for trend in cost_trends
            if trend.trend_direction == "INCREASING" and trend.trend_percentage > 10
        ]
        
        for trend in concerning_trends:
            recommendations.append({
                "category": "COST_CONTAINMENT",
                "trend_category": trend.category.value,
                "trend_percentage": trend.trend_percentage,
                "current_monthly_cost": trend.monthly_average,
                "forecast_next_month": trend.forecast_next_month,
                "actions": [
                    f"Investigate cause of {trend.trend_percentage:.1f}% increase",
                    "Implement immediate cost control measures",
                    "Review budget allocations",
                    "Set up monitoring alerts"
                ],
                "priority": "HIGH"
            })
        
        # Sort recommendations by priority and potential savings
        recommendations.sort(key=lambda x: (
            {"HIGH": 0, "MEDIUM": 1, "LOW": 2}[x["priority"]],
            -x.get("potential_savings", 0)
        ))
        
        report = {
            "report_date": datetime.now().isoformat(),
            "analysis_period": "12 months historical + 3 months forecast",
            "total_optimization_potential": total_optimization_potential,
            "breakdown": {
                "energy_optimization": total_energy_savings,
                "vendor_negotiation": total_vendor_savings,
                "inventory_optimization": total_inventory_savings
            },
            "cost_trends": [
                {
                    "category": trend.category.value,
                    "direction": trend.trend_direction,
                    "percentage_change": trend.trend_percentage,
                    "monthly_average": trend.monthly_average,
                    "forecast": trend.forecast_next_month
                }
                for trend in cost_trends
            ],
            "top_opportunities": recommendations[:10],  # Top 10 recommendations
            "detailed_analyses": {
                "energy_consumption": [e.dict() for e in energy_consumption],
                "vendor_performance": [v.dict() for v in vendor_performances],
                "inventory_optimizations": [i.dict() for i in inventory_optimizations[:10]]
            },
            "implementation_roadmap": self._create_implementation_roadmap(recommendations)
        }
        
        return report
    
    async def _get_historical_costs(self, category: CostCategory, months_back: int) -> List[float]:
        """Get historical costs for a specific category"""
        
        query = f"""
        MATCH (c:CostCategory {{name: $category}})
        MATCH (c)-[:HAS_COST]->(cost:Cost)
        WHERE cost.timestamp >= datetime() - duration('P{months_back}M')
        WITH date(cost.timestamp) as cost_month, sum(cost.amount) as monthly_total
        RETURN monthly_total
        ORDER BY cost_month
        """
        
        result = await self.neo4j.execute_query(
            query, 
            {"category": category.value}
        )
        
        return [record["monthly_total"] for record in result]
    
    def _calculate_cost_trend(self, historical_costs: List[float]) -> Tuple[str, float]:
        """Calculate trend direction and percentage"""
        
        if len(historical_costs) < 2:
            return "STABLE", 0.0
        
        # Simple linear regression to calculate trend
        x = np.arange(len(historical_costs))
        y = np.array(historical_costs)
        
        # Calculate slope
        slope = np.polyfit(x, y, 1)[0]
        
        # Calculate percentage change based on slope
        avg_cost = np.mean(historical_costs)
        trend_percentage = (slope / avg_cost * 100) if avg_cost > 0 else 0
        
        # Determine direction
        if abs(trend_percentage) < 5:
            return "STABLE", trend_percentage
        elif trend_percentage > 0:
            return "INCREASING", trend_percentage
        else:
            return "DECREASING", trend_percentage
    
    async def _forecast_next_cost(self, historical_costs: List[float], category: CostCategory) -> float:
        """Forecast next month's cost"""
        
        if len(historical_costs) < 3:
            return np.mean(historical_costs) if historical_costs else 0
        
        # Use analytics engine for forecasting
        try:
            forecast = await self.analytics.forecast_next_value(historical_costs, category.value)
            return forecast
        except Exception:
            # Fallback to simple moving average
            return np.mean(historical_costs[-3:])  # Last 3 months average
    
    async def _get_category_budget(self, category: CostCategory) -> float:
        """Get budget for a cost category"""
        
        query = """
        MATCH (c:CostCategory {name: $category})-[:HAS_BUDGET]->(b:Budget)
        RETURN b.monthly_amount as budget
        """
        
        result = await self.neo4j.execute_query(query, {"category": category.value})
        
        return result[0]["budget"] if result else 0.0
    
    async def _calculate_energy_optimization_potential(
        self, 
        department_id: str, 
        current_kwh: float, 
        cost_per_kwh: float
    ) -> float:
        """Calculate energy optimization potential for a department"""
        
        # Base optimization potential (10-25% reduction typical)
        base_potential_rate = 0.15  # 15% base reduction
        
        # Get department characteristics that affect optimization potential
        characteristics_query = """
        MATCH (d:Department {id: $department_id})
        OPTIONAL MATCH (d)-[:HAS_ROOM]->(r:Room)
        OPTIONAL MATCH (r)-[:EQUIPPED_WITH]->(e:Equipment)
        RETURN 
            count(r) as room_count,
            count(e) as equipment_count,
            d.operating_hours as operating_hours
        """
        
        result = await self.neo4j.execute_query(characteristics_query, {"department_id": department_id})
        
        if result:
            record = result[0]
            room_count = record.get("room_count", 1)
            equipment_count = record.get("equipment_count", 0)
            operating_hours = record.get("operating_hours", 24)
            
            # Adjust potential based on characteristics
            if equipment_count > room_count * 5:  # High equipment density
                base_potential_rate += 0.05
            
            if operating_hours > 16:  # Long operating hours
                base_potential_rate += 0.03
        
        # Calculate potential savings
        monthly_savings = current_kwh * cost_per_kwh * base_potential_rate
        
        return monthly_savings
    
    async def _generate_energy_recommendations(
        self, 
        department_id: str, 
        percentage_change: float, 
        optimization_potential: float
    ) -> List[str]:
        """Generate energy optimization recommendations"""
        
        recommendations = []
        
        # Base recommendations
        recommendations.extend([
            "Install smart thermostats for temperature optimization",
            "Upgrade to LED lighting throughout the department",
            "Implement equipment scheduling to reduce standby consumption"
        ])
        
        # Specific recommendations based on usage patterns
        if percentage_change > 10:
            recommendations.append("Investigate sudden increase - potential equipment malfunction or operational changes")
        
        if optimization_potential > 1000:  # More than $1000 potential
            recommendations.extend([
                "Consider renewable energy options (solar panels)",
                "Conduct professional energy audit",
                "Install energy management system for real-time monitoring"
            ])
        
        return recommendations
    
    async def _calculate_price_competitiveness(self, vendor_id: str, total_spend: float) -> float:
        """Calculate vendor price competitiveness score"""
        
        # Get average market price for similar items
        query = """
        MATCH (v:Vendor {id: $vendor_id})-[:SUPPLIED]->(i:Inventory)
        OPTIONAL MATCH (i)-[:ALSO_SUPPLIED_BY]->(other_v:Vendor)-[:SUPPLIED]->(similar_i:Inventory)
        WHERE similar_i.type = i.type
        RETURN 
            avg(i.unit_cost) as vendor_avg_cost,
            avg(similar_i.unit_cost) as market_avg_cost
        """
        
        result = await self.neo4j.execute_query(query, {"vendor_id": vendor_id})
        
        if result:
            record = result[0]
            vendor_avg_cost = record.get("vendor_avg_cost", 0)
            market_avg_cost = record.get("market_avg_cost", 1)
            
            if market_avg_cost > 0:
                return min(1.0, market_avg_cost / vendor_avg_cost)
        
        # Default competitiveness based on spend (higher spend = better rates)
        return min(1.0, total_spend / 10000)  # Normalize to 0-1
    
    def _determine_negotiation_leverage(
        self, 
        total_spend: float, 
        on_time_rate: float, 
        quality_score: float,
        renewal_date: datetime
    ) -> str:
        """Determine negotiation leverage level"""
        
        # Time to renewal (more time = more leverage)
        days_to_renewal = (renewal_date - datetime.now()).days
        
        # High spend and good performance = high leverage
        if total_spend > 50000 and on_time_rate > 0.95 and quality_score > 0.9:
            return "HIGH"
        
        # Moderate spend or performance = medium leverage
        elif total_spend > 10000 or (days_to_renewal > 180 and on_time_rate > 0.9):
            return "MEDIUM"
        
        # Low spend or poor performance = low leverage
        else:
            return "LOW"
    
    async def _calculate_vendor_cost_reduction_opportunity(
        self, 
        vendor_id: str, 
        total_spend: float, 
        price_competitiveness: float, 
        negotiation_leverage: str
    ) -> float:
        """Calculate potential cost reduction from vendor negotiation"""
        
        base_reduction = 0.0
        
        # Reduction based on price competitiveness
        if price_competitiveness < 0.8:
            base_reduction += 0.10  # 10% if not competitive
        elif price_competitiveness < 0.9:
            base_reduction += 0.05  # 5% if somewhat competitive
        
        # Reduction based on negotiation leverage
        leverage_multipliers = {
            "HIGH": 1.5,
            "MEDIUM": 1.0,
            "LOW": 0.5
        }
        
        base_reduction *= leverage_multipliers.get(negotiation_leverage, 1.0)
        
        # Volume-based additional reduction
        if total_spend > 100000:
            base_reduction += 0.03  # 3% for high volume
        elif total_spend > 50000:
            base_reduction += 0.02  # 2% for medium volume
        
        return total_spend * base_reduction
    
    def _create_implementation_roadmap(self, recommendations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create implementation roadmap for cost optimization recommendations"""
        
        # Group recommendations by priority
        high_priority = [r for r in recommendations if r["priority"] == "HIGH"]
        medium_priority = [r for r in recommendations if r["priority"] == "MEDIUM"]
        low_priority = [r for r in recommendations if r["priority"] == "LOW"]
        
        # Calculate implementation timeline
        roadmap = {
            "immediate_actions": {  # Next 30 days
                "priority": "HIGH",
                "items": high_priority[:5],  # Top 5 high priority
                "estimated_savings": sum(r.get("potential_savings", 0) for r in high_priority[:5]),
                "implementation_complexity": "MEDIUM"
            },
            "short_term_goals": {  # 30-90 days
                "priority": "MEDIUM",
                "items": medium_priority[:10],  # Top 10 medium priority
                "estimated_savings": sum(r.get("potential_savings", 0) for r in medium_priority[:10]),
                "implementation_complexity": "MEDIUM"
            },
            "long_term_initiatives": {  # 90+ days
                "priority": "LOW",
                "items": low_priority[:5] + high_priority[5:] + medium_priority[10:],  # Remaining items
                "estimated_savings": sum(r.get("potential_savings", 0) for r in (low_priority[:5] + high_priority[5:] + medium_priority[10:])),
                "implementation_complexity": "HIGH"
            }
        }
        
        # Add implementation best practices
        roadmap["implementation_best_practices"] = [
            "Start with highest ROI opportunities",
            "Establish baseline metrics before implementation",
            "Assign clear ownership for each initiative",
            "Set up regular progress monitoring",
            "Celebrate quick wins to build momentum",
            "Adjust strategies based on actual results"
        ]
        
        return roadmap