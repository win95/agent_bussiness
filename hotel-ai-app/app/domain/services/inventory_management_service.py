from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any, Tuple
from pydantic import BaseModel, Field
from enum import Enum
import numpy as np
from collections import defaultdict

from app.domain.models.room import Room
from app.core.neo4j_db import Neo4jConnection
from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
from app.infrastructure.business_tools.base_business_tool import BaseBusinessTool


class InventoryType(str, Enum):
    ROOM_SUPPLIES = "ROOM_SUPPLIES"
    FOOD_BEVERAGE = "FOOD_BEVERAGE"
    CLEANING_SUPPLIES = "CLEANING_SUPPLIES"
    LINEN = "LINEN"
    AMENITIES = "AMENITIES"
    MAINTENANCE_PARTS = "MAINTENANCE_PARTS"
    OFFICE_SUPPLIES = "OFFICE_SUPPLIES"
    EQUIPMENT = "EQUIPMENT"


class ReorderPoint(BaseModel):
    inventory_id: str
    current_stock: int
    reorder_point: int
    safety_stock: int
    economic_order_quantity: int
    lead_time_days: int
    daily_usage_rate: float


class InventoryForecast(BaseModel):
    inventory_id: str
    inventory_type: InventoryType
    current_stock: int
    predicted_demand_7d: float
    predicted_demand_30d: float
    predicted_demand_90d: float
    seasonal_factor: float
    confidence_score: float
    recommended_order: Optional[int] = None
    cost_impact: float


class AssetLifecycle(BaseModel):
    asset_id: str
    asset_type: str
    purchase_date: datetime
    purchase_cost: float
    current_value: float
    expected_lifespan_years: float
    age_years: float
    maintenance_cost_ytd: float
    downtime_hours: int
    health_score: float
    replacement_date: datetime
    replacement_cost: float


class CostOptimization(BaseModel):
    inventory_id: str
    current_annual_cost: float
    optimized_annual_cost: float
    potential_savings: float
    savings_percentage: float
    optimization_strategies: List[str]


class InventoryManagementService(BaseBusinessTool):
    """Intelligent inventory management with predictive analytics and cost optimization"""
    
    def __init__(self, neo4j_conn: Neo4jConnection, analytics_engine: AdvancedAnalyticsEngine):
        super().__init__("InventoryManagementService")
        self.neo4j = neo4j_conn
        self.analytics = analytics_engine
    
    async def predict_inventory_needs(
        self, 
        inventory_type: Optional[InventoryType] = None,
        forecast_days: int = 30
    ) -> List[InventoryForecast]:
        """Predict inventory needs using historical data and ML models"""
        
        # Get historical inventory usage data
        usage_query = """
        MATCH (i:Inventory)
        """
        if inventory_type:
            usage_query += "WHERE i.type = $inventory_type"
        
        usage_query += """
        MATCH (i)-[:USED_IN]->(t:Transaction)
        WHERE t.timestamp >= datetime() - duration('P180D')
        WITH i, date(t.timestamp) as transaction_date, 
             sum(t.quantity) as daily_usage
        RETURN i.id as inventory_id,
               i.type as inventory_type,
               i.current_stock as current_stock,
               collect({date: transaction_date, usage: daily_usage}) as usage_history
        ORDER BY inventory_id
        """
        
        params = {}
        if inventory_type:
            params["inventory_type"] = inventory_type.value
        
        result = await self.neo4j.execute_query(usage_query, params)
        forecasts = []
        
        for record in result:
            inventory_id = record["inventory_id"]
            inventory_type = InventoryType(record["inventory_type"])
            current_stock = record["current_stock"]
            usage_history = record["usage_history"]
            
            # Use analytics engine to predict future demand
            predicted_demand = await self.analytics.predict_inventory_demand(
                inventory_id, usage_history, forecast_days
            )
            
            # Calculate seasonal factors
            seasonal_factor = await self._calculate_seasonal_factor(usage_history)
            
            # Determine recommended order
            recommended_order = await self._calculate_recommended_order(
                current_stock, predicted_demand, forecast_days
            )
            
            # Calculate cost impact
            cost_impact = await self._calculate_order_cost_impact(inventory_id, recommended_order)
            
            forecast = InventoryForecast(
                inventory_id=inventory_id,
                inventory_type=inventory_type,
                current_stock=current_stock,
                predicted_demand_7d=predicted_demand.get("7_days", 0),
                predicted_demand_30d=predicted_demand.get("30_days", 0),
                predicted_demand_90d=predicted_demand.get("90_days", 0),
                seasonal_factor=seasonal_factor,
                confidence_score=predicted_demand.get("confidence", 0.5),
                recommended_order=recommended_order,
                cost_impact=cost_impact
            )
            forecasts.append(forecast)
        
        return forecasts
    
    async def optimize_reorder_points(self) -> List[ReorderPoint]:
        """Optimize reorder points for all inventory items"""
        
        query = """
        MATCH (i:Inventory)
        MATCH (i)-[:USED_IN]->(t:Transaction)
        WHERE t.timestamp >= datetime() - duration('P90D')
        WITH i, 
             avg(t.quantity) as avg_daily_usage,
             count(t) as transaction_count
        OPTIONAL MATCH (i)-[:SUPPLIED_BY]->(s:Supplier)
        RETURN 
            i.id as inventory_id,
            i.current_stock as current_stock,
            avg_daily_usage,
            s.lead_time_days as lead_time_days,
            i.unit_cost as unit_cost
        """
        
        result = await self.neo4j.execute_query(query)
        reorder_points = []
        
        for record in result:
            inventory_id = record["inventory_id"]
            current_stock = record["current_stock"]
            avg_daily_usage = record["avg_daily_usage"] or 0.1  # Minimum usage
            lead_time_days = record.get("lead_time_days", 7)  # Default 7 days
            unit_cost = record.get("unit_cost", 1.0)
            
            # Calculate optimal reorder parameters
            safety_stock = avg_daily_usage * lead_time_days * 1.5  # 1.5 safety factor
            reorder_point = avg_daily_usage * lead_time_days + safety_stock
            
            # Economic Order Quantity (EOQ)
            annual_demand = avg_daily_usage * 365
            holding_cost_rate = 0.25  # 25% of item cost per year
            ordering_cost = 50.0  # Fixed ordering cost
            
            if annual_demand > 0 and unit_cost > 0:
                eoq = np.sqrt((2 * annual_demand * ordering_cost) / 
                            (unit_cost * holding_cost_rate))
            else:
                eoq = 100  # Default
            
            reorder_point_obj = ReorderPoint(
                inventory_id=inventory_id,
                current_stock=current_stock,
                reorder_point=int(reorder_point),
                safety_stock=int(safety_stock),
                economic_order_quantity=int(eoq),
                lead_time_days=lead_time_days,
                daily_usage_rate=avg_daily_usage
            )
            reorder_points.append(reorder_point_obj)
        
        return reorder_points
    
    async def track_asset_lifecycles(self) -> List[AssetLifecycle]:
        """Track and analyze asset lifecycles for maintenance and replacement planning"""
        
        query = """
        MATCH (a:Asset)
        OPTIONAL MATCH (a)-[:MAINTENANCE]->(m:Maintenance)
        WHERE m.timestamp >= datetime() - duration('P365D')
        OPTIONAL MATCH (a)-[:DOWNTIME]->(d:Downtime)
        WHERE d.start_time >= datetime() - duration('P365D')
        RETURN 
            a.id as asset_id,
            a.type as asset_type,
            a.purchase_date as purchase_date,
            a.purchase_cost as purchase_cost,
            a.expected_lifespan_years as expected_lifespan,
            sum(m.cost) as maintenance_cost_ytd,
            sum(duration.between(d.end_time, d.start_time).hours) as downtime_hours,
            count(m) as maintenance_count
        """
        
        result = await self.neo4j.execute_query(query)
        asset_lifecycles = []
        
        for record in result:
            asset_id = record["asset_id"]
            asset_type = record["asset_type"]
            purchase_date = datetime.fromisoformat(record["purchase_date"])
            purchase_cost = record["purchase_cost"]
            expected_lifespan = record.get("expected_lifespan", 10)
            maintenance_cost_ytd = record.get("maintenance_cost_ytd", 0) or 0
            downtime_hours = record.get("downtime_hours", 0) or 0
            maintenance_count = record.get("maintenance_count", 0) or 0
            
            # Calculate current age and value
            age_years = (datetime.now() - purchase_date).days / 365.25
            depreciation_rate = 1 / expected_lifespan
            current_value = max(0, purchase_cost * (1 - depreciation_rate * age_years))
            
            # Calculate health score
            health_score = self._calculate_asset_health(
                age_years, expected_lifespan, maintenance_cost_ytd, 
                downtime_hours, maintenance_count
            )
            
            # Calculate replacement timeline
            replacement_date = self._calculate_replacement_date(
                purchase_date, expected_lifespan, health_score, maintenance_cost_ytd
            )
            
            # Estimate replacement cost
            replacement_cost = purchase_cost * (1 + 0.03) ** age_years  # 3% annual inflation
            
            lifecycle = AssetLifecycle(
                asset_id=asset_id,
                asset_type=asset_type,
                purchase_date=purchase_date,
                purchase_cost=purchase_cost,
                current_value=current_value,
                expected_lifespan_years=expected_lifespan,
                age_years=age_years,
                maintenance_cost_ytd=maintenance_cost_ytd,
                downtime_hours=downtime_hours,
                health_score=health_score,
                replacement_date=replacement_date,
                replacement_cost=replacement_cost
            )
            asset_lifecycles.append(lifecycle)
        
        return asset_lifecycles
    
    async def optimize_costs(self) -> List[CostOptimization]:
        """Identify cost optimization opportunities across inventory"""
        
        # Get all inventory items with their cost data
        query = """
        MATCH (i:Inventory)
        MATCH (i)-[:USED_IN]->(t:Transaction)
        WHERE t.timestamp >= datetime() - duration('P365D')
        OPTIONAL MATCH (i)-[:SUPPLIED_BY]->(s:Supplier)
        WITH i, 
             sum(t.quantity * i.unit_cost) as annual_usage_cost,
             count(t) as transaction_count,
             s.cost_per_order as supplier_order_cost
        RETURN 
            i.id as inventory_id,
            i.type as inventory_type,
            i.current_stock as current_stock,
            i.unit_cost as unit_cost,
            annual_usage_cost,
            transaction_count,
            supplier_order_cost
        """
        
        result = await self.neo4j.execute_query(query)
        cost_optimizations = []
        
        for record in result:
            inventory_id = record["inventory_id"]
            inventory_type = record["inventory_type"]
            current_stock = record["current_stock"]
            unit_cost = record["unit_cost"]
            annual_usage_cost = record["annual_usage_cost"]
            transaction_count = record["transaction_count"]
            supplier_order_cost = record.get("supplier_order_cost", 50.0)
            
            # Calculate current annual cost
            current_annual_cost = annual_usage_cost
            
            # Apply optimization strategies
            optimized_cost, strategies = await self._apply_cost_optimization_strategies(
                inventory_id, inventory_type, current_stock, unit_cost, 
                transaction_count, supplier_order_cost, annual_usage_cost
            )
            
            # Calculate potential savings
            potential_savings = current_annual_cost - optimized_cost
            savings_percentage = (potential_savings / current_annual_cost * 100) if current_annual_cost > 0 else 0
            
            optimization = CostOptimization(
                inventory_id=inventory_id,
                current_annual_cost=current_annual_cost,
                optimized_annual_cost=optimized_cost,
                potential_savings=potential_savings,
                savings_percentage=savings_percentage,
                optimization_strategies=strategies
            )
            cost_optimizations.append(optimization)
        
        # Sort by potential savings
        cost_optimizations.sort(key=lambda x: x.potential_savings, reverse=True)
        
        return cost_optimizations
    
    async def generate_automated_reorder_suggestions(self) -> List[Dict[str, Any]]:
        """Generate automated reorder suggestions for immediate action"""
        
        # Get reorder points and current stock levels
        reorder_points = await self.optimize_reorder_points()
        
        suggestions = []
        for rp in reorder_points:
            if rp.current_stock <= rp.reorder_point:
                # Urgent reorder needed
                urgency = "CRITICAL" if rp.current_stock <= rp.safety_stock else "HIGH"
                
                suggestion = {
                    "inventory_id": rp.inventory_id,
                    "urgency": urgency,
                    "current_stock": rp.current_stock,
                    "reorder_point": rp.reorder_point,
                    "recommended_quantity": rp.economic_order_quantity,
                    "lead_time_days": rp.lead_time_days,
                    "daily_usage_rate": rp.daily_usage_rate,
                    "estimated_stockout_date": self._estimate_stockout_date(
                        rp.current_stock, rp.daily_usage_rate
                    ),
                    "total_cost": rp.economic_order_quantity * await self._get_unit_cost(rp.inventory_id),
                    "action_required": "PLACE_ORDER_IMMEDIATELY" if urgency == "CRITICAL" else "SCHEDULE_ORDER"
                }
                suggestions.append(suggestion)
        
        # Sort by urgency and stockout date
        suggestions.sort(key=lambda x: (
            {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}[x["urgency"]],
            x["estimated_stockout_date"]
        ))
        
        return suggestions
    
    async def analyze_waste_patterns(self) -> Dict[str, Any]:
        """Analyze waste patterns and identify reduction opportunities"""
        
        # Get waste data
        waste_query = """
        MATCH (i:Inventory)-[:WASTED]->(w:Waste)
        WHERE w.timestamp >= datetime() - duration('P180D')
        WITH i, date(w.timestamp) as waste_date, 
             w.quantity as waste_quantity, 
             w.reason as waste_reason
        RETURN 
            i.id as inventory_id,
            i.type as inventory_type,
            sum(waste_quantity) as total_waste,
            count(w) as waste_incidents,
            collect(DISTINCT w.reason) as waste_reasons,
            avg(waste_quantity) as avg_waste_per_incident
        ORDER BY total_waste DESC
        """
        
        result = await self.neo4j.execute_query(waste_query)
        
        waste_analysis = {
            "total_waste_value": 0,
            "high_waste_items": [],
            "waste_reasons_breakdown": defaultdict(lambda: {"count": 0, "quantity": 0}),
            "reduction_opportunities": [],
            "cost_impact": 0
        }
        
        for record in result:
            inventory_id = record["inventory_id"]
            inventory_type = record["inventory_type"]
            total_waste = record["total_waste"]
            waste_incidents = record["waste_incidents"]
            waste_reasons = record["waste_reasons"]
            avg_waste = record["avg_waste_per_incident"] or 0
            
            # Calculate waste value
            unit_cost = await self._get_unit_cost(inventory_id)
            waste_value = total_waste * unit_cost
            
            waste_analysis["total_waste_value"] += waste_value
            
            # High waste items (top 10% by waste value)
            if total_waste > 10:  # Threshold for significant waste
                waste_analysis["high_waste_items"].append({
                    "inventory_id": inventory_id,
                    "inventory_type": inventory_type,
                    "total_waste": total_waste,
                    "waste_value": waste_value,
                    "waste_incidents": waste_incidents,
                    "avg_waste_per_incident": avg_waste,
                    "common_reasons": waste_reasons
                })
            
            # Breakdown waste reasons
            for reason in waste_reasons:
                waste_analysis["waste_reasons_breakdown"][reason]["count"] += 1
                waste_analysis["waste_reasons_breakdown"][reason]["quantity"] += total_waste
        
        # Generate reduction opportunities
        waste_analysis["reduction_opportunities"] = await self._generate_waste_reduction_opportunities(
            waste_analysis["high_waste_items"], waste_analysis["waste_reasons_breakdown"]
        )
        
        waste_analysis["cost_impact"] = waste_analysis["total_waste_value"]
        
        return waste_analysis
    
    async def _calculate_seasonal_factor(self, usage_history: List[Dict[str, Any]]) -> float:
        """Calculate seasonal factor based on historical usage patterns"""
        
        if not usage_history:
            return 1.0
        
        # Group by month and calculate average usage
        monthly_usage = defaultdict(list)
        for entry in usage_history:
            date_obj = datetime.strptime(str(entry["date"]), "%Y-%m-%d")
            month = date_obj.month
            monthly_usage[month].append(entry["usage"])
        
        # Calculate monthly averages
        monthly_averages = {}
        for month, usages in monthly_usage.items():
            monthly_averages[month] = np.mean(usages)
        
        # Current month
        current_month = datetime.now().month
        current_month_avg = monthly_averages.get(current_month, 0)
        
        # Overall average
        overall_avg = np.mean(list(monthly_averages.values())) if monthly_averages else 1
        
        # Seasonal factor
        seasonal_factor = current_month_avg / overall_avg if overall_avg > 0 else 1.0
        
        return max(0.5, min(2.0, seasonal_factor))  # Bound between 0.5 and 2.0
    
    async def _calculate_recommended_order(
        self, 
        current_stock: int, 
        predicted_demand: Dict[str, float], 
        forecast_days: int
    ) -> Optional[int]:
        """Calculate recommended order quantity"""
        
        # Get predicted demand for forecast period
        if forecast_days <= 7:
            demand = predicted_demand.get("7_days", 0)
        elif forecast_days <= 30:
            demand = predicted_demand.get("30_days", 0)
        else:
            demand = predicted_demand.get("90_days", 0)
        
        # Calculate shortage
        shortage = max(0, demand - current_stock)
        
        # Add safety stock (20% of demand)
        safety_stock = demand * 0.2
        
        # Recommended order
        recommended_order = shortage + safety_stock
        
        return int(recommended_order) if recommended_order > 1 else None
    
    async def _calculate_order_cost_impact(self, inventory_id: str, order_quantity: Optional[int]) -> float:
        """Calculate cost impact of recommended order"""
        
        if not order_quantity:
            return 0.0
        
        unit_cost = await self._get_unit_cost(inventory_id)
        return order_quantity * unit_cost
    
    async def _get_unit_cost(self, inventory_id: str) -> float:
        """Get unit cost for inventory item"""
        
        query = "MATCH (i:Inventory {id: $inventory_id}) RETURN i.unit_cost as unit_cost"
        result = await self.neo4j.execute_query(query, {"inventory_id": inventory_id})
        
        return result[0]["unit_cost"] if result else 1.0
    
    def _calculate_asset_health(
        self, 
        age_years: float, 
        expected_lifespan: float, 
        maintenance_cost_ytd: float,
        downtime_hours: int, 
        maintenance_count: int
    ) -> float:
        """Calculate asset health score (0-100)"""
        
        # Age factor (0-40 points)
        age_factor = max(0, 40 * (1 - age_years / expected_lifespan))
        
        # Maintenance cost factor (0-30 points)
        maintenance_factor = max(0, 30 - min(30, maintenance_cost_ytd / 100))
        
        # Downtime factor (0-20 points)
        downtime_factor = max(0, 20 - min(20, downtime_hours / 10))
        
        # Maintenance frequency factor (0-10 points)
        frequency_factor = max(0, 10 - min(10, maintenance_count))
        
        health_score = age_factor + maintenance_factor + downtime_factor + frequency_factor
        
        return min(100, max(0, health_score))
    
    def _calculate_replacement_date(
        self, 
        purchase_date: datetime, 
        expected_lifespan: float, 
        health_score: float, 
        maintenance_cost_ytd: float
    ) -> datetime:
        """Calculate optimal replacement date"""
        
        base_replacement_date = purchase_date + timedelta(days=expected_lifespan * 365.25)
        
        # Adjust based on health score
        if health_score < 30:
            # Poor health - replace early
            early_replacement = purchase_date + timedelta(days=expected_lifespan * 365.25 * 0.8)
            return min(base_replacement_date, early_replacement)
        elif health_score < 50:
            # Fair health - consider earlier replacement
            early_replacement = purchase_date + timedelta(days=expected_lifespan * 365.25 * 0.9)
            return min(base_replacement_date, early_replacement)
        
        # High maintenance cost indicates replacement needed
        if maintenance_cost_ytd > 1000:  # Threshold
            return base_replacement_date - timedelta(days=365)  # Replace 1 year early
        
        return base_replacement_date
    
    async def _apply_cost_optimization_strategies(
        self, 
        inventory_id: str, 
        inventory_type: InventoryType, 
        current_stock: int,
        unit_cost: float, 
        transaction_count: int, 
        supplier_order_cost: float,
        annual_usage_cost: float
    ) -> Tuple[float, List[str]]:
        """Apply cost optimization strategies"""
        
        strategies = []
        optimized_cost = annual_usage_cost
        
        # Strategy 1: Bulk ordering optimization
        if transaction_count > 24:  # More than twice monthly
            # Calculate optimal order quantity
            daily_usage = annual_usage_cost / (365 * unit_cost)
            eoq = np.sqrt((2 * daily_usage * 365 * supplier_order_cost) / 
                        (unit_cost * 0.25))  # 25% holding cost
            
            if eoq > current_stock:
                savings = (transaction_count - 12) * supplier_order_cost * 0.7  # 70% reduction in ordering
                optimized_cost -= savings
                strategies.append(f"Implement bulk ordering with EOQ of {int(eoq)} units")
        
        # Strategy 2: Supplier negotiation
        if annual_usage_cost > 10000:  # High spend items
            potential_savings = annual_usage_cost * 0.05  # 5% volume discount
            optimized_cost -= potential_savings
            strategies.append("Negotiate volume discounts with suppliers")
        
        # Strategy 3: Inventory holding reduction
        if current_stock > annual_usage_cost / (unit_cost * 12):  # More than 1 month stock
            holding_cost_reduction = current_stock * unit_cost * 0.1  # 10% holding cost
            optimized_cost -= holding_cost_reduction
            strategies.append("Reduce safety stock levels to optimize holding costs")
        
        # Strategy 4: Alternative sourcing
        if inventory_type in [InventoryType.CLEANING_SUPPLIES, InventoryType.OFFICE_SUPPLIES]:
            potential_savings = annual_usage_cost * 0.15  # 15% alternative sourcing
            optimized_cost -= potential_savings
            strategies.append("Explore alternative suppliers for cost reduction")
        
        return max(0, optimized_cost), strategies
    
    def _estimate_stockout_date(self, current_stock: int, daily_usage_rate: float) -> datetime:
        """Estimate when stock will run out"""
        
        if daily_usage_rate <= 0:
            return datetime.now() + timedelta(days=365)  # Far future
        
        days_until_stockout = current_stock / daily_usage_rate
        return datetime.now() + timedelta(days=days_until_stockout)
    
    async def _generate_waste_reduction_opportunities(
        self, 
        high_waste_items: List[Dict[str, Any]], 
        waste_reasons_breakdown: Dict[str, Dict[str, int]]
    ) -> List[Dict[str, Any]]:
        """Generate specific waste reduction opportunities"""
        
        opportunities = []
        
        # Opportunities for high waste items
        for item in high_waste_items[:5]:  # Top 5 items
            opportunities.append({
                "type": "ITEM_SPECIFIC",
                "inventory_id": item["inventory_id"],
                "inventory_type": item["inventory_type"],
                "opportunity": f"Reduce waste for {item['inventory_type']} by 50%",
                "potential_savings": item["waste_value"] * 0.5,
                "actions": [
                    "Implement just-in-time ordering",
                    "Review storage conditions",
                    "Optimize usage protocols",
                    "Train staff on proper handling"
                ],
                "priority": "HIGH" if item["waste_value"] > 1000 else "MEDIUM"
            })
        
        # Opportunities based on waste reasons
        common_reasons = sorted(
            waste_reasons_breakdown.items(), 
            key=lambda x: x[1]["quantity"], 
            reverse=True
        )[:3]
        
        for reason, data in common_reasons:
            opportunities.append({
                "type": "SYSTEMIC",
                "waste_reason": reason,
                "opportunity": f"Address {reason} waste across inventory",
                "affected_items": data["count"],
                "total_waste_quantity": data["quantity"],
                "actions": self._get_waste_reduction_actions(reason),
                "priority": "HIGH" if data["quantity"] > 100 else "MEDIUM"
            })
        
        return opportunities
    
    def _get_waste_reduction_actions(self, waste_reason: str) -> List[str]:
        """Get specific actions to reduce waste based on reason"""
        
        action_map = {
            "EXPIRED": ["Implement FIFO rotation", "Monitor expiry dates", "Adjust ordering quantities"],
            "DAMAGED": ["Improve storage conditions", "Better handling procedures", "Quality control checks"],
            "OVERSTOCK": ["Implement demand forecasting", "Reduce safety stock levels", "Just-in-time ordering"],
            "SPOILAGE": ["Temperature monitoring", "Regular quality inspections", "Proper storage guidelines"],
            "QUALITY_ISSUES": ["Supplier quality review", "Incoming inspection protocols", "Staff training"]
        }
        
        return action_map.get(waste_reason, ["Review inventory management processes", "Implement better tracking", "Staff training"])