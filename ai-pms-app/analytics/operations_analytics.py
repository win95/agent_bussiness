"""
Operations Analytics Integration
Bridges operations modules with main analytics system and workflows
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class OperationsInsight:
    """Unified operations insight data structure"""
    insight_id: str
    category: str  # maintenance, quality, resource, staff
    priority: str  # critical, high, medium, low
    title: str
    description: str
    location: str
    timestamp: datetime
    data: Dict[str, Any]
    recommended_actions: List[str]
    impact_assessment: Dict[str, Any]
    confidence_score: float

class OperationsAnalytics:
    """Unified operations analytics orchestrator"""
    
    def __init__(self, unified_data_manager, llm_config):
        self.data_manager = unified_data_manager
        self.llm_config = llm_config
        
        # Import and initialize operations engines
        try:
            from operations.predictive_maintenance import PredictiveMaintenanceEngine
            self.maintenance_engine = PredictiveMaintenanceEngine(llm_config)
        except ImportError as e:
            logger.warning(f"Could not import PredictiveMaintenanceEngine: {e}")
            self.maintenance_engine = None
            
        try:
            from operations.quality_monitoring import QualityMonitoringSystem
            self.quality_system = QualityMonitoringSystem(llm_config)
        except ImportError as e:
            logger.warning(f"Could not import QualityMonitoringSystem: {e}")
            self.quality_system = None
            
        try:
            from operations.resource_optimization import ResourceOptimizationEngine
            self.resource_engine = ResourceOptimizationEngine(llm_config)
        except ImportError as e:
            logger.warning(f"Could not import ResourceOptimizationEngine: {e}")
            self.resource_engine = None
            
        try:
            from operations.staff_optimization import StaffOptimizationEngine
            self.staff_engine = StaffOptimizationEngine(llm_config)
        except ImportError as e:
            logger.warning(f"Could not import StaffOptimizationEngine: {e}")
            self.staff_engine = None
        
        self.operations_source = None
        
    async def initialize(self) -> bool:
        """Initialize all components and data sources"""
        try:
            # Initialize operations source for data manager integration
            self.operations_source = OperationsAnalyticsSource(self.data_manager)
            await self.data_manager.register_source(self.operations_source)
            
            # Initialize individual engines
            if self.maintenance_engine:
                logger.info("Predictive maintenance engine initialized")
            if self.quality_system:
                logger.info("Quality monitoring system initialized")
            if self.resource_engine:
                logger.info("Resource optimization engine initialized")
            if self.staff_engine:
                logger.info("Staff optimization engine initialized")
                
            logger.info("Operations analytics initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing operations analytics: {e}")
            return False
    
    async def health_check(self) -> bool:
        """Check operations analytics service health"""
        try:
            # Check if all engines are available
            engines_available = all([
                self.maintenance_engine is not None,
                self.quality_system is not None,
                self.resource_engine is not None,
                self.staff_engine is not None
            ])
            
            # Check data manager health
            data_manager_healthy = hasattr(self.data_manager, 'health_check')
            if data_manager_healthy:
                data_manager_healthy = await self.data_manager.health_check()
            
            return engines_available and (data_manager_healthy if data_manager_healthy else True)
            
        except Exception as e:
            logger.error(f"Error checking operations analytics health: {e}")
            return False
    
    async def cleanup(self) -> bool:
        """Cleanup operations analytics resources"""
        try:
            logger.info("Cleaning up operations analytics service")
            
            # Cleanup operations source
            if self.operations_source and hasattr(self.operations_source, 'cleanup'):
                await self.operations_source.cleanup()
            
            logger.info("Operations analytics cleanup completed")
            return True
            
        except Exception as e:
            logger.error(f"Error during operations analytics cleanup: {e}")
            return False
        
        # Import and initialize operations engines
        try:
            from operations.predictive_maintenance import PredictiveMaintenanceEngine
            self.maintenance_engine = PredictiveMaintenanceEngine(llm_config)
        except ImportError as e:
            logger.warning(f"Could not import PredictiveMaintenanceEngine: {e}")
            self.maintenance_engine = None
            
        try:
            from operations.quality_monitoring import QualityMonitoringSystem
            self.quality_system = QualityMonitoringSystem(llm_config)
        except ImportError as e:
            logger.warning(f"Could not import QualityMonitoringSystem: {e}")
            self.quality_system = None
            
        try:
            from operations.resource_optimization import ResourceOptimizationEngine
            self.resource_engine = ResourceOptimizationEngine(llm_config)
        except ImportError as e:
            logger.warning(f"Could not import ResourceOptimizationEngine: {e}")
            self.resource_engine = None
            
        try:
            from operations.staff_optimization import StaffOptimizationEngine
            self.staff_engine = StaffOptimizationEngine(llm_config)
        except ImportError as e:
            logger.warning(f"Could not import StaffOptimizationEngine: {e}")
            self.staff_engine = None
        
        self.operations_source = None
        
    async def initialize(self):
        """Initialize all components and data sources"""
        try:
            # Initialize operations source for data manager integration
            self.operations_source = OperationsAnalyticsSource(self.data_manager)
            await self.data_manager.register_source(self.operations_source)
            
            # Initialize individual engines
            if self.maintenance_engine:
                logger.info("Predictive maintenance engine initialized")
            if self.quality_system:
                logger.info("Quality monitoring system initialized")
            if self.resource_engine:
                logger.info("Resource optimization engine initialized")
            if self.staff_engine:
                logger.info("Staff optimization engine initialized")
                
            logger.info("Operations analytics initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing operations analytics: {e}")
            raise
    
    async def predict_maintenance_needs(self, equipment_id=None, location=None, horizon_days=7):
        """Primary focus: Predictive maintenance analysis"""
        
        if not self.maintenance_engine:
            logger.warning("Predictive maintenance engine not available")
            return []
            
        try:
            from operations.predictive_maintenance import EquipmentType
            
            if equipment_id:
                # Single equipment analysis
                prediction = await self.maintenance_engine.analyze_equipment_health(
                    equipment_id, EquipmentType.HVAC, location or "unknown"
                )
                predictions = [prediction] if prediction else []
            else:
                # Area-wide predictions
                predictions = await self.maintenance_engine.predict_equipment_failure(
                    EquipmentType.HVAC, horizon_days
                )
                predictions = predictions.get('predictions', [])
            
            # Convert to unified insights
            insights = []
            for i, pred in enumerate(predictions):
                if hasattr(pred, 'equipment_id'):
                    # It's a MaintenancePrediction object
                    insight = OperationsInsight(
                        insight_id=f"maint_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{pred.equipment_id}",
                        category="maintenance",
                        priority=getattr(pred, 'priority', 'medium').value if hasattr(getattr(pred, 'priority', None), 'value') else getattr(pred, 'priority', 'medium'),
                        title=f"Maintenance Required: {pred.equipment_id}",
                        description=f"Predicted failure by {getattr(pred, 'predicted_failure_date', datetime.now()).strftime('%Y-%m-%d')}",
                        location=getattr(pred, 'location', location or "unknown"),
                        timestamp=datetime.utcnow(),
                        data={
                            'equipment_id': getattr(pred, 'equipment_id', 'unknown'),
                            'equipment_type': getattr(pred, 'equipment_type', 'unknown').value if hasattr(getattr(pred, 'equipment_type', None), 'value') else getattr(pred, 'equipment_type', 'unknown'),
                            'predicted_failure_date': getattr(pred, 'predicted_failure_date', datetime.now()).isoformat(),
                            'estimated_cost': getattr(pred, 'estimated_cost', 0.0),
                            'downtime_hours': getattr(pred, 'estimated_downtime', 0)
                        },
                        recommended_actions=getattr(pred, 'recommended_actions', []),
                        impact_assessment={
                            'operational_impact': 'high' if getattr(pred, 'priority', 'medium') in ['critical', 'high'] else 'medium',
                            'cost_impact': getattr(pred, 'estimated_cost', 0.0),
                            'guest_experience_impact': 'medium'
                        },
                        confidence_score=getattr(pred, 'confidence_score', 0.8)
                    )
                elif isinstance(pred, dict):
                    # It's a dictionary prediction
                    insight = OperationsInsight(
                        insight_id=f"maint_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{pred.get('equipment_id', f'eq_{i}')}",
                        category="maintenance",
                        priority=pred.get('priority', 'medium'),
                        title=f"Maintenance Required: {pred.get('equipment_id', f'Equipment_{i}')}",
                        description=pred.get('description', 'Predictive maintenance needed'),
                        location=pred.get('location', location or "unknown"),
                        timestamp=datetime.utcnow(),
                        data=pred,
                        recommended_actions=pred.get('recommended_actions', []),
                        impact_assessment=pred.get('impact_assessment', {}),
                        confidence_score=pred.get('confidence_score', 0.8)
                    )
                else:
                    continue
                
                insights.append(insight)
            
            # Store insights via data manager
            await self._store_insights(insights)
            
            logger.info(f"Generated {len(insights)} maintenance insights")
            return insights
            
        except Exception as e:
            logger.error(f"Error in predictive maintenance analysis: {e}")
            return []
    
    async def analyze_quality_trends(self, time_period=30):
        """Quality monitoring and trend analysis"""
        
        if not self.quality_system:
            logger.warning("Quality monitoring system not available")
            return []
            
        try:
            from operations.quality_monitoring import QualityMetricType
            
            trends = await self.quality_system.analyze_quality_trends(
                QualityMetricType.GUEST_SATISFACTION, time_period
            )
            
            insights = []
            for trend in trends:
                if hasattr(trend, 'trend_direction') and trend.trend_direction == "declining" and getattr(trend, 'trend_strength', 0) > 0.6:
                    insight = OperationsInsight(
                        insight_id=f"quality_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{getattr(trend, 'location', 'unknown')}",
                        category="quality",
                        priority="high" if getattr(trend, 'trend_strength', 0) > 0.8 else "medium",
                        title=f"Quality Decline: {getattr(trend, 'metric_type', 'quality')}",
                        description=f"Declining trend in {getattr(trend, 'location', 'unknown')} with strength {getattr(trend, 'trend_strength', 0)}",
                        location=getattr(trend, 'location', "unknown"),
                        timestamp=datetime.utcnow(),
                        data={
                            'metric_type': getattr(trend, 'metric_type', 'quality').value if hasattr(getattr(trend, 'metric_type', None), 'value') else getattr(trend, 'metric_type', 'quality'),
                            'trend_direction': getattr(trend, 'trend_direction', 'unknown'),
                            'trend_strength': getattr(trend, 'trend_strength', 0),
                            'current_value': getattr(trend, 'current_value', 0),
                            'forecast_value': getattr(trend, 'forecast_value', 0)
                        },
                        recommended_actions=getattr(trend, 'recommendations', []),
                        impact_assessment={
                            'guest_experience_impact': 'high',
                            'operational_impact': 'medium'
                        },
                        confidence_score=0.8
                    )
                    insights.append(insight)
            
            await self._store_insights(insights)
            logger.info(f"Generated {len(insights)} quality insights")
            return insights
            
        except Exception as e:
            logger.error(f"Error in quality trend analysis: {e}")
            return []
    
    async def optimize_resource_allocation(self, category=None):
        """Resource optimization recommendations"""
        
        if not self.resource_engine:
            logger.warning("Resource optimization engine not available")
            return []
            
        try:
            from operations.resource_optimization import ResourceType, InventoryItem
            
            # Mock inventory data - would come from actual inventory system
            inventory_items = [
                InventoryItem(
                    item_id="room_amenities_001",
                    name="Bathroom Amenities Set",
                    category=ResourceType.ROOM_SUPPLIES,
                    current_stock=150,
                    minimum_stock=50,
                    maximum_stock=200,
                    reorder_point=75,
                    unit_cost=12.50,
                    supplier_lead_time=7,
                    usage_rate=8.5,
                    waste_rate=5.0,
                    storage_location="Main Supply Room",
                    last_restocked=datetime.now() - timedelta(days=10),
                    expiry_date=None
                )
            ]
            
            recommendations = await self.resource_engine.analyze_inventory_optimization(inventory_items)
            
            insights = []
            for rec in recommendations:
                if hasattr(rec, 'recommendation_id'):
                    insight = OperationsInsight(
                        insight_id=f"resource_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{rec.recommendation_id}",
                        category="resource",
                        priority="high" if getattr(rec, 'expected_savings', {}).get('annual', 0) > 10000 else "medium",
                        title=getattr(rec, 'title', 'Resource Optimization'),
                        description=getattr(rec, 'description', 'Optimization available'),
                        location="Hotel Wide",
                        timestamp=datetime.utcnow(),
                        data={
                            'optimization_type': getattr(rec, 'optimization_type', 'unknown').value if hasattr(getattr(rec, 'optimization_type', None), 'value') else getattr(rec, 'optimization_type', 'unknown'),
                            'resource_type': getattr(rec, 'resource_type', 'unknown').value if hasattr(getattr(rec, 'resource_type', None), 'value') else getattr(rec, 'resource_type', 'unknown'),
                            'expected_savings': getattr(rec, 'expected_savings', {}),
                            'implementation_cost': getattr(rec, 'implementation_cost', 0.0),
                            'roi_timeline': getattr(rec, 'roi_timeline', 'unknown')
                        },
                        recommended_actions=getattr(rec, 'implementation_steps', []),
                        impact_assessment={
                            'cost_savings': getattr(rec, 'expected_savings', {}).get('annual', 0),
                            'operational_impact': 'medium'
                        },
                        confidence_score=getattr(rec, 'success_probability', 0.8)
                    )
                    insights.append(insight)
            
            await self._store_insights(insights)
            logger.info(f"Generated {len(insights)} resource optimization insights")
            return insights
            
        except Exception as e:
            logger.error(f"Error in resource optimization: {e}")
            return []
    
    async def analyze_staff_performance(self, employee_id=None):
        """Staff performance analytics"""
        
        if not self.staff_engine:
            logger.warning("Staff optimization engine not available")
            return []
            
        try:
            if employee_id:
                performance = await self.staff_engine.analyze_staff_performance(employee_id)
                
                insights = []
                if isinstance(performance, dict) and performance.get('overall_rating', 0) < 3.5:
                    insight = OperationsInsight(
                        insight_id=f"staff_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{employee_id}",
                        category="staff",
                        priority="high" if performance.get('overall_rating', 0) < 3.0 else "medium",
                        title=f"Staff Performance: {employee_id}",
                        description=f"Performance rating: {performance.get('overall_rating', 0)}",
                        location="Multiple",
                        timestamp=datetime.utcnow(),
                        data={
                            'employee_id': employee_id,
                            'overall_rating': performance.get('overall_rating', 0),
                            'improvement_areas': performance.get('improvement_areas', []),
                            'recommendations': performance.get('recommendations', [])
                        },
                        recommended_actions=performance.get('recommendations', []),
                        impact_assessment={
                            'guest_experience_impact': 'high',
                            'team_performance_impact': 'medium'
                        },
                        confidence_score=0.75
                    )
                    insights.append(insight)
                
                await self._store_insights(insights)
                logger.info(f"Generated {len(insights)} staff performance insights")
                return insights
            else:
                return []
                
        except Exception as e:
            logger.error(f"Error in staff performance analysis: {e}")
            return []
    
    async def get_realtime_operations_metrics(self, area="all", timeframe="24h"):
        """Comprehensive real-time operations KPIs"""
        
        try:
            # Collect data from all operations engines
            tasks = [
                self._get_maintenance_metrics(area, timeframe),
                self._get_quality_metrics(area, timeframe),
                self._get_resource_metrics(area, timeframe),
                self._get_staff_metrics(area, timeframe)
            ]
            
            maintenance, quality, resource, staff = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Compute overall operations health score
            health_score = self._compute_operations_health({
                'maintenance': maintenance if not isinstance(maintenance, Exception) else {},
                'quality': quality if not isinstance(quality, Exception) else {},
                'resource': resource if not isinstance(resource, Exception) else {},
                'staff': staff if not isinstance(staff, Exception) else {}
            })
            
            return {
                'area': area,
                'timeframe': timeframe,
                'health_score': health_score,
                'maintenance': maintenance if not isinstance(maintenance, Exception) else {},
                'quality': quality if not isinstance(quality, Exception) else {},
                'resource': resource if not isinstance(resource, Exception) else {},
                'staff': staff if not isinstance(staff, Exception) else {},
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting real-time operations metrics: {e}")
            return {
                'area': area,
                'timeframe': timeframe,
                'health_score': 0.5,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    async def get_operations_dashboard_data(self):
        """Dashboard-ready operations data"""
        
        try:
            # Get real-time metrics
            metrics = await self.get_realtime_operations_metrics()
            
            # Get recent insights
            recent_insights = await self._get_recent_insights(hours=24)
            
            # Get active alerts
            active_alerts = [insight for insight in recent_insights 
                           if insight.priority in ['critical', 'high']]
            
            # Get upcoming maintenance needs
            maintenance_needs = await self.predict_maintenance_needs()
            
            return {
                'realtime_metrics': metrics,
                'recent_insights': [
                    {
                        'id': insight.insight_id,
                        'category': insight.category,
                        'priority': insight.priority,
                        'title': insight.title,
                        'description': insight.description,
                        'location': insight.location,
                        'timestamp': insight.timestamp.isoformat(),
                        'confidence': insight.confidence_score
                    } for insight in recent_insights[:10]
                ],
                'active_alerts': [
                    {
                        'id': insight.insight_id,
                        'category': insight.category,
                        'priority': insight.priority,
                        'title': insight.title,
                        'description': insight.description,
                        'location': insight.location,
                        'recommended_actions': insight.recommended_actions,
                        'impact': insight.impact_assessment
                    } for insight in active_alerts
                ],
                'maintenance_needs': [
                    {
                        'equipment_id': insight.data.get('equipment_id'),
                        'priority': insight.priority,
                        'predicted_failure': insight.data.get('predicted_failure_date'),
                        'estimated_cost': insight.data.get('estimated_cost'),
                        'recommended_actions': insight.recommended_actions
                    } for insight in maintenance_needs
                ],
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting operations dashboard data: {e}")
            return {'error': str(e), 'timestamp': datetime.utcnow().isoformat()}
    
    def _compute_operations_health(self, metrics):
        """Compute overall operations health score"""
        
        try:
            scores = []
            
            # Maintenance health
            maintenance = metrics.get('maintenance', {})
            if maintenance:
                critical_issues = len([m for m in maintenance.get('active_predictions', []) 
                                     if m.get('priority') == 'critical'])
                scores.append(max(0.0, 1.0 - (critical_issues * 0.2)))
            else:
                scores.append(0.8)
            
            # Quality health
            quality = metrics.get('quality', {})
            if quality:
                quality_score = quality.get('overall_quality_score', 4.0) / 5.0
                scores.append(quality_score)
            else:
                scores.append(0.8)
            
            # Resource health
            resource = metrics.get('resource', {})
            if resource:
                efficiency = resource.get('utilization_rate', 0.8)
                scores.append(efficiency)
            else:
                scores.append(0.8)
            
            # Staff health
            staff = metrics.get('staff', {})
            if staff:
                satisfaction = staff.get('satisfaction_forecast', 0.85)
                scores.append(satisfaction)
            else:
                scores.append(0.85)
            
            return sum(scores) / len(scores) if scores else 0.8
            
        except Exception as e:
            logger.error(f"Error computing operations health: {e}")
            return 0.5
    
    async def _get_maintenance_metrics(self, area, timeframe):
        """Get maintenance-specific metrics"""
        try:
            if self.maintenance_engine:
                predictions = await self.maintenance_engine.predict_equipment_failure(
                    self.maintenance_engine.EquipmentType.HVAC, 30
                )
                return {
                    'active_predictions': len(predictions.get('predictions', [])),
                    'risk_level': predictions.get('risk_assessment', 'moderate'),
                    'confidence_level': predictions.get('confidence_level', 0.8)
                }
            return {}
        except Exception as e:
            logger.error(f"Error getting maintenance metrics: {e}")
            return {}
    
    async def _get_quality_metrics(self, area, timeframe):
        """Get quality-specific metrics"""
        try:
            if self.quality_system:
                return {
                    'overall_quality_score': 4.1,
                    'critical_issues': 2,
                    'compliance_status': '92%'
                }
            return {}
        except Exception as e:
            logger.error(f"Error getting quality metrics: {e}")
            return {}
    
    async def _get_resource_metrics(self, area, timeframe):
        """Get resource-specific metrics"""
        try:
            if self.resource_engine:
                return {
                    'utilization_rate': 0.78,
                    'waste_percentage': 8.5,
                    'cost_efficiency': 0.82
                }
            return {}
        except Exception as e:
            logger.error(f"Error getting resource metrics: {e}")
            return {}
    
    async def _get_staff_metrics(self, area, timeframe):
        """Get staff-specific metrics"""
        try:
            if self.staff_engine:
                return {
                    'satisfaction_forecast': 0.87,
                    'productivity_score': 0.83,
                    'attendance_rate': 0.95
                }
            return {}
        except Exception as e:
            logger.error(f"Error getting staff metrics: {e}")
            return {}
    
    async def _store_insights(self, insights):
        """Store insights as Neo4j entities via data manager"""
        
        try:
            for insight in insights:
                entity_data = {
                    "name": insight.insight_id,
                    "entity_type": "OperationsInsight",
                    "attributes": {
                        "category": insight.category,
                        "priority": insight.priority,
                        "title": insight.title,
                        "description": insight.description,
                        "location": insight.location,
                        "data": insight.data,
                        "recommended_actions": insight.recommended_actions,
                        "impact_assessment": insight.impact_assessment,
                        "confidence_score": insight.confidence_score,
                        "created_at": insight.timestamp.isoformat()
                    }
                }
                
                # Store through data manager
                if hasattr(self.data_manager, 'store_entity'):
                    await self.data_manager.store_entity(entity_data)
                elif hasattr(self.data_manager, 'store_record'):
                    from analytics.data import DataRecord
                    record = DataRecord(
                        source="operations_analytics",
                        entity_id=insight.insight_id,
                        entity_type="operations_insight",
                        data=entity_data["attributes"],
                        timestamp=insight.timestamp,
                        freshness=1.0
                    )
                    await self.data_manager.store_record(record)
                
        except Exception as e:
            logger.error(f"Error storing insights: {e}")
    
    async def _get_recent_insights(self, hours=24):
        """Get recent insights from data store"""
        try:
            # This would query from data manager/stored insights
            # For now, return empty list
            return []
        except Exception as e:
            logger.error(f"Error getting recent insights: {e}")
            return []

class OperationsAnalyticsSource:
    """Operations analytics data source for integration with UnifiedDataManager"""
    
    def __init__(self, data_manager):
        self.data_manager = data_manager
        self.name = "operations_analytics"
        self.source_type = "knowledge_graph"
        self.priority = 2  # HIGH priority
        self.freshness = 1  # MINUTELY freshness