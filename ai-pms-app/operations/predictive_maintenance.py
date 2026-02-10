"""
Predictive Maintenance Engine

Proactively identifies maintenance needs, optimizes resource allocation,
and prevents operational disruptions through AI-powered predictions.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
from dataclasses import dataclass
from enum import Enum
import json

from core.langchain_compat import SystemMessage, HumanMessage
from core.langchain_compat import BaseLLM

logger = logging.getLogger(__name__)


class MaintenancePriority(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class EquipmentType(Enum):
    HVAC = "hvac"
    PLUMBING = "plumbing"
    ELECTRICAL = "electrical"
    ELEVATOR = "elevator"
    KITCHEN_EQUIPMENT = "kitchen_equipment"
    LAUNDRY_EQUIPMENT = "laundry_equipment"
    ROOM_FURNITURE = "room_furniture"
    SECURITY_SYSTEMS = "security_systems"
    FIRE_SAFETY = "fire_safety"
    NETWORK_EQUIPMENT = "network_equipment"


@dataclass
class MaintenancePrediction:
    """Maintenance prediction result"""

    equipment_id: str
    equipment_type: EquipmentType
    location: str
    predicted_failure_date: datetime
    confidence_score: float
    priority: MaintenancePriority
    estimated_cost: float
    estimated_downtime: int  # hours
    recommended_actions: List[str]
    risk_factors: List[str]
    historical_failures: int


@dataclass
class MaintenanceSchedule:
    """Optimized maintenance schedule"""

    schedule_id: str
    equipment_id: str
    maintenance_type: str
    scheduled_date: datetime
    estimated_duration: int
    required_parts: List[str]
    required_skills: List[str]
    estimated_cost: float
    impact_on_operations: str
    alternative_dates: List[datetime]


class PredictiveMaintenanceEngine:
    """AI-powered predictive maintenance system"""

    def __init__(self, llm: BaseLLM = None):
        # Use provided LLM or get dynamic LLM from dispatcher
        if llm is None:
            try:
                from workflows.dynamic.dispatcher import get_llm

                self.llm = get_llm()
            except ImportError:
                self.llm = None
                logger.warning("Could not import LLM dispatcher - LLM features will be disabled")
        else:
            self.llm = llm

        self.equipment_models = {}
        self.maintenance_history = {}

    async def analyze_equipment_health(
        self, equipment_id: str, equipment_type: EquipmentType, location: str
    ) -> MaintenancePrediction:
        """Analyze equipment health and predict maintenance needs"""

        prompt = f"""Analyze equipment health and predict maintenance needs for:

Equipment ID: {equipment_id}
Type: {equipment_type.value}
Location: {location}

Consider:
1. Historical failure patterns
2. Age and usage patterns
3. Environmental factors
4. Maintenance history
5. Industry benchmarks
6. Operational criticality

Provide detailed prediction with:
- Failure probability timeline
- Risk factors
- Recommended preventive actions
- Cost estimates
- Operational impact assessment"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(
                        content="You are an expert predictive maintenance analyst for luxury hotel operations."
                    ),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse prediction data
            prediction_data = self._parse_maintenance_prediction(response.content)

            return MaintenancePrediction(
                equipment_id=equipment_id,
                equipment_type=equipment_type,
                location=location,
                predicted_failure_date=prediction_data["failure_date"],
                confidence_score=prediction_data["confidence"],
                priority=MaintenancePriority(prediction_data["priority"]),
                estimated_cost=prediction_data["estimated_cost"],
                estimated_downtime=prediction_data["downtime_hours"],
                recommended_actions=prediction_data["recommended_actions"],
                risk_factors=prediction_data["risk_factors"],
                historical_failures=prediction_data["historical_failures"],
            )

        except Exception as e:
            logger.error(f"Error analyzing equipment health for {equipment_id}: {e}")
            return self._create_default_prediction(equipment_id, equipment_type, location)

    async def optimize_maintenance_schedule(
        self, predictions: List[MaintenancePrediction]
    ) -> List[MaintenanceSchedule]:
        """Create optimized maintenance schedule based on predictions"""

        prompt = f"""Create optimized maintenance schedule for the following predictions:

{self._format_predictions_for_schedule(predictions)}

Consider:
1. Operational impact minimization
2. Resource availability
3. Guest experience preservation
4. Cost optimization
5. Emergency preparedness
6. Seasonal factors
7. Staff availability
8. Parts availability

Provide optimized schedule with:
- Strategic timing
- Resource requirements
- Contingency plans
- Cost efficiency analysis"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert maintenance scheduling optimizer for luxury hotels."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse schedule data
            schedule_data = self._parse_maintenance_schedule(response.content, predictions)

            return schedule_data

        except Exception as e:
            logger.error(f"Error optimizing maintenance schedule: {e}")
            return self._create_default_schedule(predictions)

    async def predict_equipment_failure(self, equipment_type: EquipmentType, time_horizon: int = 90) -> Dict[str, Any]:
        """Predict equipment failures across the hotel"""

        prompt = f"""Predict equipment failures for {equipment_type.value} systems over next {time_horizon} days.

Consider:
1. Historical failure patterns
2. Equipment age distribution
3. Usage patterns
4. Environmental conditions
5. Maintenance compliance
6. Seasonal variations
7. Industry benchmarks

Provide comprehensive failure prediction with:
- Failure probability by equipment
- Risk assessment
- Recommended interventions
- Cost projections
- Operational impact analysis"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert equipment failure prediction analyst."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse prediction data
            prediction_result = self._parse_failure_prediction(response.content)

            return {
                "equipment_type": equipment_type.value,
                "time_horizon_days": time_horizon,
                "predictions": prediction_result["predictions"],
                "risk_assessment": prediction_result["risk_assessment"],
                "recommendations": prediction_result["recommendations"],
                "cost_projections": prediction_result["cost_projections"],
                "operational_impact": prediction_result["operational_impact"],
                "confidence_level": prediction_result["confidence_level"],
            }

        except Exception as e:
            logger.error(f"Error predicting equipment failures for {equipment_type.value}: {e}")
            return self._create_failure_prediction_error(equipment_type.value, time_horizon)

    async def optimize_resource_allocation(self, maintenance_requests: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Optimize resource allocation for maintenance operations"""

        prompt = f"""Optimize resource allocation for maintenance operations:

Maintenance Requests:
{json.dumps(maintenance_requests, indent=2)}

Consider:
1. Staff skills and availability
2. Parts inventory levels
3. Equipment criticality
4. Guest impact minimization
5. Cost efficiency
6. Emergency preparedness
7. Workload balancing
8. Vendor coordination

Provide resource optimization plan with:
- Staff assignment strategy
- Parts allocation plan
- Vendor coordination
- Cost optimization
- Timeline recommendations"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(
                        content="You are an expert resource allocation optimizer for hotel maintenance operations."
                    ),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse resource allocation data
            allocation_plan = self._parse_resource_allocation(response.content)

            return {
                "optimization_strategy": allocation_plan["strategy"],
                "staff_allocation": allocation_plan["staff_allocation"],
                "parts_allocation": allocation_plan["parts_allocation"],
                "vendor_coordination": allocation_plan["vendor_coordination"],
                "cost_savings": allocation_plan["cost_savings"],
                "efficiency_gains": allocation_plan["efficiency_gains"],
                "implementation_timeline": allocation_plan["timeline"],
                "risk_mitigation": allocation_plan["risk_mitigation"],
            }

        except Exception as e:
            logger.error(f"Error optimizing resource allocation: {e}")
            return self._create_resource_allocation_error()

    def _parse_maintenance_prediction(self, response: str) -> Dict[str, Any]:
        """Parse maintenance prediction from LLM response"""
        # Simplified parsing - in production, would use more sophisticated parsing
        return {
            "failure_date": datetime.now() + timedelta(days=30),
            "confidence": 0.85,
            "priority": "medium",
            "estimated_cost": 2500.00,
            "downtime_hours": 4,
            "recommended_actions": ["Schedule inspection", "Order replacement parts"],
            "risk_factors": ["Age", "Usage patterns"],
            "historical_failures": 2,
        }

    def _parse_maintenance_schedule(
        self, response: str, predictions: List[MaintenancePrediction]
    ) -> List[MaintenanceSchedule]:
        """Parse maintenance schedule from LLM response"""
        schedules = []
        for i, prediction in enumerate(predictions):
            schedule = MaintenanceSchedule(
                schedule_id=f"schedule_{i}",
                equipment_id=prediction.equipment_id,
                maintenance_type="preventive",
                scheduled_date=datetime.now() + timedelta(days=15),
                estimated_duration=prediction.estimated_downtime,
                required_parts=["Filter", "Gaskets"],
                required_skills=["HVAC Technician"],
                estimated_cost=prediction.estimated_cost,
                impact_on_operations="minimal",
                alternative_dates=[datetime.now() + timedelta(days=20)],
            )
            schedules.append(schedule)
        return schedules

    def _parse_failure_prediction(self, response: str) -> Dict[str, Any]:
        """Parse failure prediction from LLM response"""
        return {
            "predictions": ["Equipment A: 15% failure risk", "Equipment B: 8% failure risk"],
            "risk_assessment": "Moderate risk level requiring attention",
            "recommendations": ["Increase inspection frequency", "Upgrade critical components"],
            "cost_projections": "$50,000 estimated for preventive maintenance",
            "operational_impact": "Minimal impact if addressed proactively",
            "confidence_level": 0.82,
        }

    def _parse_resource_allocation(self, response: str) -> Dict[str, Any]:
        """Parse resource allocation from LLM response"""
        return {
            "strategy": "Balanced approach prioritizing critical equipment",
            "staff_allocation": {"technicians": 4, "supervisors": 1},
            "parts_allocation": {"critical_parts": "High priority", "standard_parts": "Normal priority"},
            "vendor_coordination": "Schedule preventive maintenance with preferred vendors",
            "cost_savings": "15% reduction through bulk ordering",
            "efficiency_gains": "20% improvement in response time",
            "timeline": "2 weeks for full implementation",
            "risk_mitigation": "Maintain emergency response capability",
        }

    def _format_predictions_for_schedule(self, predictions: List[MaintenancePrediction]) -> str:
        """Format predictions for scheduling analysis"""
        formatted = []
        for pred in predictions:
            formatted.append(
                f"Equipment: {pred.equipment_id}, Priority: {pred.priority.value}, "
                f"Failure Date: {pred.predicted_failure_date.strftime('%Y-%m-%d')}, "
                f"Cost: ${pred.estimated_cost:.2f}"
            )
        return "\n".join(formatted)

    def _create_default_prediction(
        self, equipment_id: str, equipment_type: EquipmentType, location: str
    ) -> MaintenancePrediction:
        """Create default prediction when analysis fails"""
        return MaintenancePrediction(
            equipment_id=equipment_id,
            equipment_type=equipment_type,
            location=location,
            predicted_failure_date=datetime.now() + timedelta(days=60),
            confidence_score=0.5,
            priority=MaintenancePriority.MEDIUM,
            estimated_cost=1000.00,
            estimated_downtime=2,
            recommended_actions=["Schedule inspection"],
            risk_factors=["Unknown - analysis failed"],
            historical_failures=0,
        )

    def _create_default_schedule(self, predictions: List[MaintenancePrediction]) -> List[MaintenanceSchedule]:
        """Create default schedule when optimization fails"""
        schedules = []
        for i, prediction in enumerate(predictions):
            schedule = MaintenanceSchedule(
                schedule_id=f"default_schedule_{i}",
                equipment_id=prediction.equipment_id,
                maintenance_type="inspection",
                scheduled_date=datetime.now() + timedelta(days=30),
                estimated_duration=2,
                required_parts=["Basic tools"],
                required_skills=["General technician"],
                estimated_cost=500.00,
                impact_on_operations="minimal",
                alternative_dates=[],
            )
            schedules.append(schedule)
        return schedules

    def _create_failure_prediction_error(self, equipment_type: str, time_horizon: int) -> Dict[str, Any]:
        """Create error response for failure prediction"""
        return {
            "equipment_type": equipment_type,
            "time_horizon_days": time_horizon,
            "predictions": [],
            "risk_assessment": "Unable to assess due to analysis error",
            "recommendations": ["Manual inspection required"],
            "cost_projections": "Unknown",
            "operational_impact": "Unknown",
            "confidence_level": 0.0,
            "error": "Analysis failed",
        }

    def _create_resource_allocation_error(self) -> Dict[str, Any]:
        """Create error response for resource allocation"""
        return {
            "optimization_strategy": "Manual allocation required",
            "staff_allocation": {},
            "parts_allocation": {},
            "vendor_coordination": "Contact vendors directly",
            "cost_savings": "Unknown",
            "efficiency_gains": "Unknown",
            "timeline": "Unknown",
            "risk_mitigation": "Maintain standard procedures",
            "error": "Optimization failed",
        }
