# app/operations/apartment_analytics.py
"""
Comprehensive analytics dashboard for apartment management operations.
Provides insights, metrics, and reporting for residential properties.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json
from core.neo4j_db import neo4j_manager
from business_tools.apartment_tool import ApartmentTool


class ApartmentAnalytics:
    """Analytics engine for apartment management operations"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.apartment_tool = ApartmentTool()
    
    # ==================== PORTFOLIO OVERVIEW ====================
    
    async def get_portfolio_overview(self, company_id: Optional[str] = None) -> Dict[str, Any]:
        """High-level portfolio metrics for all properties"""
        try:
            query = """
                MATCH (p:Property)
                OPTIONAL MATCH (p)-[:HAS_UNIT]->(u:Unit)
                OPTIONAL MATCH (u)-[:CURRENT_LEASE]->(l:Lease {status: 'active'})
                WITH p, COUNT(u) as total_units, COUNT(l) as occupied_units
                RETURN 
                    COUNT(DISTINCT p) as total_properties,
                    SUM(total_units) as total_units,
                    SUM(occupied_units) as total_occupied_units,
                    AVG(TO_FLOAT(occupied_units) / total_units * 100) as avg_occupancy_rate,
                    COLLECT({
                        property_id: p.id,
                        property_name: p.name,
                        property_type: p.property_type,
                        total_units: total_units,
                        occupied_units: occupied_units,
                        occupancy_rate: (TOFLOAT(occupied_units) / total_units * 100)
                    }) as properties
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query)
                record = await result.single()
                
                if record:
                    portfolio_data = dict(record)
                    properties = portfolio_data["properties"]
                    
                    # Calculate additional metrics
                    total_revenue = 0
                    total_potential_revenue = 0
                    
                    for prop in properties:
                        # Get average rent for this property
                        rent_query = """
                        MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
                        RETURN AVG(u.base_rent) as avg_rent
                        """
                        
                        rent_result = await session.run(rent_query, property_id=prop["property_id"])
                        rent_record = await rent_result.single()
                        
                        if rent_record and rent_record["avg_rent"]:
                            avg_rent = rent_record["avg_rent"]
                            prop["average_rent"] = round(avg_rent, 2)
                            prop["potential_monthly_revenue"] = round(avg_rent * prop["total_units"], 2)
                            prop["actual_monthly_revenue"] = round(avg_rent * prop["occupied_units"], 2)
                            
                            total_revenue += prop["actual_monthly_revenue"]
                            total_potential_revenue += prop["potential_monthly_revenue"]
                    
                    portfolio_data["total_monthly_revenue"] = round(total_revenue, 2)
                    portfolio_data["potential_monthly_revenue"] = round(total_potential_revenue, 2)
                    portfolio_data["revenue_efficiency"] = round((total_revenue / total_potential_revenue * 100) if total_potential_revenue > 0 else 0, 2)
                    
                    return {
                        "success": True,
                        "portfolio_overview": portfolio_data,
                        "generated_at": datetime.utcnow().isoformat()
                    }
                
                return {
                    "success": False,
                    "message": "No properties found"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to generate portfolio overview"
            }
    
    # ==================== PROPERTY PERFORMANCE ANALYTICS ====================
    
    async def get_property_performance_comparison(self, property_ids: List[str]) -> Dict[str, Any]:
        """Compare performance across multiple properties"""
        try:
            comparison_data = {}
            
            for property_id in property_ids:
                # Get basic property metrics
                property_metrics = await self.get_property_occupancy_rate(property_id)
                
                if property_metrics["success"]:
                    # Get financial metrics
                    financial_metrics = await self.get_property_financials(property_id)
                    
                    # Get maintenance metrics
                    maintenance_metrics = await self.get_property_maintenance_metrics(property_id)
                    
                    # Get tenant satisfaction
                    satisfaction_metrics = await self.get_property_tenant_satisfaction(property_id)
                    
                    comparison_data[property_id] = {
                        "occupancy": property_metrics,
                        "financial": financial_metrics,
                        "maintenance": maintenance_metrics,
                        "satisfaction": satisfaction_metrics,
                        "overall_score": self.calculate_property_overall_score(
                            property_metrics, financial_metrics, maintenance_metrics, satisfaction_metrics
                        )
                    }
            
            # Rank properties by overall score
            ranked_properties = sorted(
                comparison_data.items(),
                key=lambda x: x[1]["overall_score"],
                reverse=True
            )
            
            return {
                "success": True,
                "property_comparison": dict(ranked_properties),
                "ranking": [{"property_id": pid, "score": data["overall_score"]} for pid, data in ranked_properties],
                "generated_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to generate property comparison"
            }
    
    async def get_property_occupancy_rate(self, property_id: str) -> Dict[str, Any]:
        """Calculate detailed occupancy rate with trends"""
        try:
            # Current occupancy
            current_query = """
                MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
                OPTIONAL MATCH (u)-[:CURRENT_LEASE]->(l:Lease {status: 'active'})
                WITH p, COUNT(u) as total_units, COUNT(l) as occupied_units
                RETURN 
                    p.name as property_name,
                    total_units,
                    occupied_units,
                    (TOFLOAT(occupied_units) / total_units * 100) as occupancy_rate
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(current_query, property_id=property_id)
                record = await result.single()
                
                if record:
                    current_data = dict(record)
                    
                    # Get historical occupancy trends (last 12 months)
                    trend_query = """
                    MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
                    OPTIONAL MATCH (u)-[:CURRENT_LEASE]->(l:Lease)
                    WHERE l.status = 'active'
                    WITH p, u, l
                    RETURN 
                        date(l.lease_start) as lease_month,
                        COUNT(l) as new_leases,
                        COUNT(DISTINCT u) as total_units
                    ORDER BY lease_month DESC
                    LIMIT 12
                    """
                    
                    trend_result = await session.run(trend_query, property_id=property_id)
                    trend_data = []
                    
                    async for trend_record in trend_result:
                        trend_data.append({
                            "month": trend_record["lease_month"],
                            "new_leases": trend_record["new_leases"],
                            "total_units": trend_record["total_units"]
                        })
                    
                    current_data["occupancy_trends"] = trend_data
                    current_data["property_id"] = property_id
                    
                    return {
                        "success": True,
                        "occupancy_data": current_data
                    }
                
                return {
                    "success": False,
                    "message": f"Property {property_id} not found"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to calculate occupancy rate"
            }
    
    # ==================== FINANCIAL ANALYTICS ====================
    
    async def get_property_financials(self, property_id: str) -> Dict[str, Any]:
        """Comprehensive financial analysis for a property"""
        try:
            query = """
            MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
            OPTIONAL MATCH (u)-[:CURRENT_LEASE]->(l:Lease {status: 'active'})
            WITH p, u, l
            RETURN 
                p.name as property_name,
                COUNT(u) as total_units,
                COUNT(l) as occupied_units,
                SUM(u.base_rent) as total_potential_rent,
                SUM(l.monthly_rent) as actual_monthly_rent,
                AVG(u.base_rent) as avg_unit_rent,
                AVG(l.monthly_rent) as avg_actual_rent
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query, property_id=property_id)
                record = await result.single()
                
                if record:
                    data = dict(record)
                    
                    # Calculate financial metrics
                    potential_revenue = data["total_potential_rent"] or 0
                    actual_revenue = data["actual_monthly_rent"] or 0
                    
                    data["monthly_revenue_gap"] = potential_revenue - actual_revenue
                    data["revenue_efficiency"] = round((actual_revenue / potential_revenue * 100) if potential_revenue > 0 else 0, 2)
                    data["annual_potential_revenue"] = round(potential_revenue * 12, 2)
                    data["annual_actual_revenue"] = round(actual_revenue * 12, 2)
                    
                    # Get rent collection rate
                    collection_query = """
                    MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
                    MATCH (u)-[:CURRENT_LEASE]->(l:Lease {status: 'active'})
                    RETURN 
                        COUNT(l) as total_leases,
                        SUM(CASE WHEN l.payment_status = 'current' THEN 1 ELSE 0 END) as current_payments
                    """
                    
                    collection_result = await session.run(collection_query, property_id=property_id)
                    collection_record = await collection_result.single()
                    
                    if collection_record:
                        total_leases = collection_record["total_leases"] or 0
                        current_payments = collection_record["current_payments"] or 0
                        data["rent_collection_rate"] = round((current_payments / total_leases * 100) if total_leases > 0 else 0, 2)
                    else:
                        data["rent_collection_rate"] = 0
                    
                    data["property_id"] = property_id
                    
                    return {
                        "success": True,
                        "financial_data": data
                    }
                
                return {
                    "success": False,
                    "message": f"Property {property_id} not found"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to generate financial analysis"
            }
    
    # ==================== MAINTENANCE ANALYTICS ====================
    
    async def get_property_maintenance_metrics(self, property_id: str) -> Dict[str, Any]:
        """Maintenance performance metrics and analytics"""
        try:
            query = """
            MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
            OPTIONAL MATCH (u)-[:HAS_MAINTENANCE]->(mr:MaintenanceRequest)
            WITH p, u, mr
            RETURN 
                p.name as property_name,
                COUNT(u) as total_units,
                COUNT(mr) as total_requests,
                AVG(mr.priority_score) as avg_priority,
                SUM(CASE WHEN mr.status = 'completed' THEN 1 ELSE 0 END) as completed_requests,
                SUM(CASE WHEN mr.status = 'open' THEN 1 ELSE 0 END) as open_requests
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query, property_id=property_id)
                record = await result.single()
                
                if record:
                    data = dict(record)
                    
                    # Calculate maintenance metrics
                    total_requests = data["total_requests"] or 0
                    completed_requests = data["completed_requests"] or 0
                    
                    data["completion_rate"] = round((completed_requests / total_requests * 100) if total_requests > 0 else 0, 2)
                    data["requests_per_unit"] = round(total_requests / data["total_units"], 2) if data["total_units"] > 0 else 0
                    
                    # Get average response time
                    response_time_query = """
                    MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
                    MATCH (u)-[:HAS_MAINTENANCE]->(mr:MaintenanceRequest)
                    WHERE mr.status = 'completed' AND mr.completed_at IS NOT NULL
                    RETURN 
                        AVG(duration.between(mr.completed_at, mr.created_at).hours) as avg_response_hours
                    """
                    
                    response_result = await session.run(response_time_query, property_id=property_id)
                    response_record = await response_result.single()
                    
                    if response_record and response_record["avg_response_hours"]:
                        data["avg_response_time_hours"] = round(response_record["avg_response_hours"], 2)
                    else:
                        data["avg_response_time_hours"] = 0
                    
                    data["property_id"] = property_id
                    
                    return {
                        "success": True,
                        "maintenance_data": data
                    }
                
                return {
                    "success": False,
                    "message": f"Property {property_id} not found"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to generate maintenance metrics"
            }
    
    # ==================== TENANT SATISFACTION ANALYTICS ====================
    
    async def get_property_tenant_satisfaction(self, property_id: str) -> Dict[str, Any]:
        """Tenant satisfaction metrics and analysis"""
        try:
            query = """
            MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
            OPTIONAL MATCH (u)-[:CURRENT_LEASE]->(l:Lease)-[:LEASED_TO]->(t:Tenant)
            OPTIONAL MATCH (t)-[:SUBMITTED]->(mr:MaintenanceRequest)
            OPTIONAL MATCH (t)-[:HAS_REVIEW]->(r:Review)
            WITH p, u, l, t, mr, r
            RETURN 
                p.name as property_name,
                COUNT(DISTINCT t) as total_tenants,
                COUNT(DISTINCT r) as total_reviews,
                AVG(r.rating) as avg_review_rating,
                COUNT(DISTINCT mr) as total_maintenance_requests,
                SUM(CASE WHEN mr.priority = 'emergency' THEN 1 ELSE 0 END) as emergency_requests
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query, property_id=property_id)
                record = await result.single()
                
                if record:
                    data = dict(record)
                    
                    # Calculate satisfaction metrics
                    total_tenants = data["total_tenants"] or 0
                    total_reviews = data["total_reviews"] or 0
                    
                    data["review_participation_rate"] = round((total_reviews / total_tenants * 100) if total_tenants > 0 else 0, 2)
                    data["avg_satisfaction_score"] = data["avg_review_rating"] or 0
                    
                    # Calculate tenant retention rate
                    retention_query = """
                    MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
                    MATCH (u)-[:CURRENT_LEASE]->(l:Lease)-[:LEASED_TO]->(t:Tenant)
                    WHERE l.lease_start < date() - duration('P6M')
                    RETURN 
                        COUNT(DISTINCT t) as long_term_tenants,
                        COUNT(DISTINCT t) as total_active_tenants
                    """
                    
                    retention_result = await session.run(retention_query, property_id=property_id)
                    retention_record = await retention_result.single()
                    
                    if retention_record:
                        long_term = retention_record["long_term_tenants"] or 0
                        total_active = retention_record["total_active_tenants"] or 0
                        data["tenant_retention_rate"] = round((long_term / total_active * 100) if total_active > 0 else 0, 2)
                    else:
                        data["tenant_retention_rate"] = 0
                    
                    data["property_id"] = property_id
                    
                    return {
                        "success": True,
                        "satisfaction_data": data
                    }
                
                return {
                    "success": False,
                    "message": f"Property {property_id} not found"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to generate tenant satisfaction metrics"
            }
    
    # ==================== PREDICTIVE ANALYTICS ====================
    
    async def predict_occupancy_trends(self, property_id: str, months_ahead: int = 6) -> Dict[str, Any]:
        """ML-based occupancy predictions for future months"""
        try:
            # Get historical occupancy data
            historical_query = """
            MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
            OPTIONAL MATCH (u)-[:CURRENT_LEASE]->(l:Lease)
            WHERE l.status = 'active'
            WITH p, u, l
            RETURN 
                date(l.lease_start) as lease_month,
                COUNT(l) as active_leases,
                COUNT(DISTINCT u) as total_units
            ORDER BY lease_month ASC
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(historical_query, property_id=property_id)
                historical_data = []
                
                async for record in result:
                    historical_data.append({
                        "month": record["lease_month"],
                        "active_leases": record["active_leases"],
                        "total_units": record["total_units"],
                        "occupancy_rate": (record["active_leases"] / record["total_units"] * 100) if record["total_units"] > 0 else 0
                    })
                
                if not historical_data:
                    return {
                        "success": False,
                        "message": "No historical data available for predictions"
                    }
                
                # Simple linear regression for trend prediction
                predictions = []
                current_occupancy = historical_data[-1]["occupancy_rate"]
                
                # Calculate trend from last 3 months
                if len(historical_data) >= 3:
                    recent_data = historical_data[-3:]
                    trend = sum([d["occupancy_rate"] for d in recent_data]) / len(recent_data) - current_occupancy
                else:
                    trend = 0
                
                # Generate predictions
                for month in range(1, months_ahead + 1):
                    # Apply trend with seasonal adjustment
                    seasonal_factor = self.get_seasonal_factor(month)
                    predicted_occupancy = current_occupancy + (trend * month) * seasonal_factor
                    
                    # Ensure occupancy stays within realistic bounds
                    predicted_occupancy = max(0, min(100, predicted_occupancy))
                    
                    predictions.append({
                        "month": month,
                        "predicted_occupancy": round(predicted_occupancy, 2),
                        "confidence": max(0.5, 0.9 - (month * 0.1)),  # Decreasing confidence over time
                        "trend_direction": "increasing" if trend > 0 else "decreasing" if trend < 0 else "stable"
                    })
                
                return {
                    "success": True,
                    "property_id": property_id,
                    "predictions": predictions,
                    "historical_data_points": len(historical_data),
                    "trend_analysis": {
                        "current_occupancy": current_occupancy,
                        "trend": round(trend, 2),
                        "trend_direction": "increasing" if trend > 0 else "decreasing" if trend < 0 else "stable"
                    },
                    "generated_at": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to generate occupancy predictions"
            }
    
    # ==================== UTILITY METHODS ====================
    
    def calculate_property_overall_score(self, occupancy: Dict, financial: Dict, maintenance: Dict, satisfaction: Dict) -> float:
        """Calculate overall property performance score"""
        try:
            # Weight different categories
            weights = {
                "occupancy": 0.3,
                "financial": 0.3,
                "maintenance": 0.2,
                "satisfaction": 0.2
            }
            
            # Extract scores (normalize to 0-100)
            occupancy_score = occupancy.get("occupancy_data", {}).get("occupancy_rate", 0)
            financial_score = financial.get("financial_data", {}).get("revenue_efficiency", 0)
            maintenance_score = 100 - maintenance.get("maintenance_data", {}).get("requests_per_unit", 0) * 10  # Inverse: fewer requests = better
            satisfaction_score = satisfaction.get("satisfaction_data", {}).get("avg_satisfaction_score", 0)
            
            # Calculate weighted average
            overall_score = (
                occupancy_score * weights["occupancy"] +
                financial_score * weights["financial"] +
                maintenance_score * weights["maintenance"] +
                satisfaction_score * weights["satisfaction"]
            )
            
            return round(min(100, max(0, overall_score)), 2)
            
        except Exception:
            return 0.0
    
    def get_seasonal_factor(self, month: int) -> float:
        """Get seasonal adjustment factor for predictions"""
        # Simple seasonal factors (can be enhanced with real data)
        seasonal_factors = {
            1: 0.95,   # January - post-holiday dip
            2: 0.90,   # February - winter low
            3: 0.95,   # March - spring start
            4: 1.05,   # April - moving season
            5: 1.10,   # May - peak moving season
            6: 1.05,   # June - summer start
            7: 1.00,   # July - summer stable
            8: 1.00,   # August - summer stable
            9: 1.05,   # September - back to school
            10: 1.10,  # October - fall moving
            11: 1.05,  # November - pre-holiday
            12: 0.95   # December - holidays
        }
        
        return seasonal_factors.get(month, 1.0)


# Global analytics instance
apartment_analytics = ApartmentAnalytics()