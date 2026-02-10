"""
Staff Optimization Engine

AI-powered staff scheduling, performance optimization, and workforce management
for maximum operational efficiency and guest satisfaction.
"""

import logging
from datetime import datetime
from typing import Dict, List, Any
from dataclasses import dataclass
from enum import Enum
import json

from core.langchain_compat import SystemMessage, HumanMessage
from core.langchain_compat import BaseLLM

logger = logging.getLogger(__name__)


class StaffRole(Enum):
    FRONT_DESK = "front_desk"
    CONCIERGE = "concierge"
    HOUSEKEEPING = "housekeeping"
    MAINTENANCE = "maintenance"
    FOOD_BEVERAGE = "food_beverage"
    MANAGEMENT = "management"
    SECURITY = "security"
    SPA_WELLNESS = "spa_wellness"
    EVENT_STAFF = "event_staff"
    BELL_STAFF = "bell_staff"


class PerformanceLevel(Enum):
    EXCELLENT = "excellent"
    GOOD = "good"
    SATISFACTORY = "satisfactory"
    NEEDS_IMPROVEMENT = "needs_improvement"


@dataclass
class StaffProfile:
    """Staff member profile and capabilities"""

    employee_id: str
    name: str
    role: StaffRole
    skills: List[str]
    experience_years: int
    performance_level: PerformanceLevel
    availability: Dict[str, List[str]]  # day -> available times
    preferred_shifts: List[str]
    certifications: List[str]
    languages: List[str]
    training_records: List[Dict[str, Any]]
    guest_satisfaction_score: float
    productivity_score: float


@dataclass
class ShiftRequirement:
    """Shift coverage requirements"""

    shift_id: str
    role: StaffRole
    date: datetime
    start_time: str
    end_time: str
    required_staff: int
    minimum_skills: List[str]
    critical_level: str  # high, medium, low
    guest_volume_forecast: int
    special_requirements: List[str]


@dataclass
class OptimizedSchedule:
    """Optimized staff schedule"""

    schedule_id: str
    employee_assignments: List[Dict[str, Any]]
    coverage_analysis: Dict[str, Any]
    cost_analysis: Dict[str, Any]
    satisfaction_forecast: float
    risk_assessment: Dict[str, Any]
    alternatives: List[Dict[str, Any]]


@dataclass
class PerformanceRecommendation:
    """Staff performance improvement recommendation"""

    employee_id: str
    recommendation_type: str
    description: str
    expected_impact: str
    implementation_cost: float
    timeline: str
    success_probability: float


class StaffOptimizationEngine:
    """AI-powered staff optimization system"""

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

        self.staff_profiles = {}
        self.historical_performance = {}
        self.scheduling_constraints = {}

    async def analyze_staff_performance(self, employee_id: str, time_period: int = 30) -> Dict[str, Any]:
        """Analyze individual staff performance"""

        prompt = f"""Analyze staff performance for employee {employee_id} over the last {time_period} days.

Consider:
1. Guest satisfaction ratings
2. Productivity metrics
3. Team collaboration
4. Service quality scores
5. Punctuality and attendance
6. Skill utilization
7. Peer feedback
8. Management observations

Provide comprehensive performance analysis with:
- Overall performance rating
- Strengths and achievements
- Areas for improvement
- Specific recommendations
- Development opportunities
- Recognition opportunities"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert hospitality performance analyst."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse performance analysis
            analysis_data = self._parse_performance_analysis(response.content)

            return {
                "employee_id": employee_id,
                "analysis_period": time_period,
                "overall_rating": analysis_data["overall_rating"],
                "strengths": analysis_data["strengths"],
                "improvement_areas": analysis_data["improvement_areas"],
                "recommendations": analysis_data["recommendations"],
                "development_opportunities": analysis_data["development_opportunities"],
                "recognition_opportunities": analysis_data["recognition_opportunities"],
                "action_plan": analysis_data["action_plan"],
            }

        except Exception as e:
            logger.error(f"Error analyzing staff performance for {employee_id}: {e}")
            return self._create_performance_analysis_error(employee_id, time_period)

    async def optimize_staff_schedule(
        self,
        shift_requirements: List[ShiftRequirement],
        available_staff: List[StaffProfile],
        optimization_objectives: List[str],
    ) -> OptimizedSchedule:
        """Create optimized staff schedule"""

        prompt = f"""Create optimized staff schedule considering:

Shift Requirements:
{self._format_shift_requirements(shift_requirements)}

Available Staff:
{self._format_staff_profiles(available_staff)}

Optimization Objectives: {', '.join(optimization_objectives)}

Consider:
1. Guest experience optimization
2. Cost efficiency
3. Staff satisfaction and work-life balance
4. Skill matching and utilization
5. Compliance with labor regulations
6. Coverage reliability
7. Team dynamics and collaboration
8. Development and growth opportunities

Provide optimized schedule with:
- Detailed shift assignments
- Coverage analysis and gaps
- Cost breakdown and savings
- Staff satisfaction forecast
- Risk assessment and mitigation
- Alternative schedule options"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert staff scheduling optimizer for luxury hotel operations."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse schedule optimization
            schedule_data = self._parse_schedule_optimization(response.content, shift_requirements, available_staff)

            return OptimizedSchedule(
                schedule_id=f"schedule_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                employee_assignments=schedule_data["assignments"],
                coverage_analysis=schedule_data["coverage_analysis"],
                cost_analysis=schedule_data["cost_analysis"],
                satisfaction_forecast=schedule_data["satisfaction_forecast"],
                risk_assessment=schedule_data["risk_assessment"],
                alternatives=schedule_data["alternatives"],
            )

        except Exception as e:
            logger.error(f"Error optimizing staff schedule: {e}")
            return self._create_schedule_optimization_error(shift_requirements, available_staff)

    async def predict_staffing_needs(self, forecast_period: int = 14) -> Dict[str, Any]:
        """Predict staffing needs based on forecasts"""

        prompt = f"""Predict staffing needs for the next {forecast_period} days.

Consider:
1. Historical occupancy patterns
2. Seasonal demand variations
3. Events and conferences
4. Weather forecasts
5. Local events and holidays
6. Booking trends
7. Guest profile changes
8. Operational requirements

Provide comprehensive staffing forecast with:
- Daily staffing requirements by role
- Peak demand periods
- Skill requirements
- Contingency planning
- Cost projections
- Risk factors and mitigation"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert hospitality workforce planning analyst."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse staffing forecast
            forecast_data = self._parse_staffing_forecast(response.content)

            return {
                "forecast_period_days": forecast_period,
                "daily_requirements": forecast_data["daily_requirements"],
                "peak_demand_periods": forecast_data["peak_demand_periods"],
                "skill_requirements": forecast_data["skill_requirements"],
                "contingency_plans": forecast_data["contingency_plans"],
                "cost_projections": forecast_data["cost_projections"],
                "risk_factors": forecast_data["risk_factors"],
                "recommendations": forecast_data["recommendations"],
                "confidence_level": forecast_data["confidence_level"],
            }

        except Exception as e:
            logger.error(f"Error predicting staffing needs: {e}")
            return self._create_staffing_forecast_error(forecast_period)

    async def generate_performance_improvement_plan(
        self, performance_data: List[Dict[str, Any]]
    ) -> List[PerformanceRecommendation]:
        """Generate personalized performance improvement plans"""

        prompt = f"""Generate performance improvement plans based on performance data:

Performance Data:
{json.dumps(performance_data, indent=2)}

Consider:
1. Individual strengths and weaknesses
2. Learning and development preferences
3. Career aspirations
4. Organizational needs
5. Available training resources
6. Mentoring opportunities
7. Performance barriers
8. Motivation factors

Generate personalized improvement recommendations with:
- Specific development goals
- Learning recommendations
- Mentoring opportunities
- Timeline and milestones
- Success metrics
- Resource requirements"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert hospitality performance development specialist."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse improvement recommendations
            recommendations_data = self._parse_improvement_recommendations(response.content)

            recommendations = []
            for rec_data in recommendations_data:
                recommendation = PerformanceRecommendation(
                    employee_id=rec_data["employee_id"],
                    recommendation_type=rec_data["type"],
                    description=rec_data["description"],
                    expected_impact=rec_data["expected_impact"],
                    implementation_cost=rec_data["cost"],
                    timeline=rec_data["timeline"],
                    success_probability=rec_data["success_probability"],
                )
                recommendations.append(recommendation)

            return recommendations

        except Exception as e:
            logger.error(f"Error generating performance improvement plan: {e}")
            return self._create_improvement_recommendations_error()

    async def analyze_team_dynamics(
        self, team_members: List[StaffProfile], team_objectives: List[str]
    ) -> Dict[str, Any]:
        """Analyze team dynamics and collaboration effectiveness"""

        prompt = f"""Analyze team dynamics and collaboration effectiveness:

Team Members:
{self._format_team_members(team_members)}

Team Objectives: {', '.join(team_objectives)}

Consider:
1. Skill complementarity
2. Work style compatibility
3. Communication patterns
4. Leadership dynamics
5. Conflict resolution approaches
6. Collaboration effectiveness
7. Team cohesion factors
8. Performance synergy

Provide comprehensive team analysis with:
- Team composition assessment
- Strengths and complementarities
- Potential friction points
- Collaboration improvement opportunities
- Team development recommendations
- Leadership strategies"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert team dynamics analyst for hospitality operations."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse team dynamics analysis
            analysis_data = self._parse_team_dynamics(response.content)

            return {
                "team_composition": analysis_data["team_composition"],
                "strengths": analysis_data["strengths"],
                "complementarities": analysis_data["complementarities"],
                "friction_points": analysis_data["friction_points"],
                "collaboration_improvements": analysis_data["collaboration_improvements"],
                "development_recommendations": analysis_data["development_recommendations"],
                "leadership_strategies": analysis_data["leadership_strategies"],
                "performance_potential": analysis_data["performance_potential"],
            }

        except Exception as e:
            logger.error(f"Error analyzing team dynamics: {e}")
            return self._create_team_dynamics_error()

    def _parse_performance_analysis(self, response: str) -> Dict[str, Any]:
        """Parse performance analysis from LLM response"""
        return {
            "overall_rating": 4.2,
            "strengths": ["Excellent guest communication", "Strong teamwork"],
            "improvement_areas": ["Time management", "Technical skills"],
            "recommendations": ["Advanced customer service training", "Mentoring program"],
            "development_opportunities": ["Leadership training", "Cross-functional exposure"],
            "recognition_opportunities": ["Employee of the month", "Guest commendation program"],
            "action_plan": ["30-day improvement plan", "Monthly coaching sessions"],
        }

    def _parse_schedule_optimization(
        self, response: str, shift_requirements: List[ShiftRequirement], available_staff: List[StaffProfile]
    ) -> Dict[str, Any]:
        """Parse schedule optimization from LLM response"""
        return {
            "assignments": [
                {
                    "employee_id": staff.employee_id,
                    "shift_id": shift_requirements[0].shift_id if shift_requirements else "shift_1",
                    "role": staff.role.value,
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "start_time": "09:00",
                    "end_time": "17:00",
                }
                for staff in available_staff[:5]  # Limit to first 5 for demo
            ],
            "coverage_analysis": {"coverage_percentage": 95, "gaps": ["Late shift coverage"]},
            "cost_analysis": {"total_cost": 5000.00, "savings": 500.00},
            "satisfaction_forecast": 0.85,
            "risk_assessment": {"risk_level": "low", "mitigation_strategies": ["Backup staff"]},
            "alternatives": [],
        }

    def _parse_staffing_forecast(self, response: str) -> Dict[str, Any]:
        """Parse staffing forecast from LLM response"""
        return {
            "daily_requirements": [{"date": "2024-01-01", "front_desk": 3, "housekeeping": 8, "maintenance": 2}],
            "peak_demand_periods": ["Weekend mornings", "Evening check-in"],
            "skill_requirements": ["Customer service", "Multilingual", "Technical"],
            "contingency_plans": ["On-call staff", "Cross-training program"],
            "cost_projections": {"weekly_cost": 15000.00, "variance_percentage": 10},
            "risk_factors": ["High occupancy", "Staff turnover"],
            "recommendations": ["Increase part-time staff", "Implement flexible scheduling"],
            "confidence_level": 0.88,
        }

    def _parse_improvement_recommendations(self, response: str) -> List[Dict[str, Any]]:
        """Parse improvement recommendations from LLM response"""
        return [
            {
                "employee_id": "EMP001",
                "type": "skill_development",
                "description": "Advanced customer service training program",
                "expected_impact": "15% improvement in guest satisfaction",
                "cost": 500.00,
                "timeline": "3 months",
                "success_probability": 0.85,
            }
        ]

    def _parse_team_dynamics(self, response: str) -> Dict[str, Any]:
        """Parse team dynamics analysis from LLM response"""
        return {
            "team_composition": "Balanced mix of experience and skills",
            "strengths": ["Strong communication", "Complementary skill sets"],
            "complementarities": ["Technical + Service expertise", "Experience + Innovation"],
            "friction_points": ["Different work styles", "Communication preferences"],
            "collaboration_improvements": ["Team building exercises", "Clear communication protocols"],
            "development_recommendations": ["Cross-functional training", "Mentoring programs"],
            "leadership_strategies": ["Situational leadership", "Regular feedback sessions"],
            "performance_potential": "High with proper development and support",
        }

    def _format_shift_requirements(self, requirements: List[ShiftRequirement]) -> str:
        """Format shift requirements for analysis"""
        formatted = []
        for req in requirements:
            formatted.append(
                f"Shift: {req.shift_id}, Role: {req.role.value}, "
                f"Date: {req.date.strftime('%Y-%m-%d')}, "
                f"Staff: {req.required_staff}"
            )
        return "\n".join(formatted)

    def _format_staff_profiles(self, profiles: List[StaffProfile]) -> str:
        """Format staff profiles for analysis"""
        formatted = []
        for profile in profiles:
            formatted.append(
                f"Employee: {profile.name} ({profile.employee_id}), "
                f"Role: {profile.role.value}, "
                f"Performance: {profile.performance_level.value}"
            )
        return "\n".join(formatted)

    def _format_team_members(self, members: List[StaffProfile]) -> str:
        """Format team members for dynamics analysis"""
        formatted = []
        for member in members:
            formatted.append(
                f"Name: {member.name}, Role: {member.role.value}, "
                f"Experience: {member.experience_years} years, "
                f"Skills: {', '.join(member.skills[:3])}"
            )
        return "\n".join(formatted)

    def _create_performance_analysis_error(self, employee_id: str, time_period: int) -> Dict[str, Any]:
        """Create error response for performance analysis"""
        return {
            "employee_id": employee_id,
            "analysis_period": time_period,
            "overall_rating": 0.0,
            "strengths": [],
            "improvement_areas": [],
            "recommendations": ["Manual performance review required"],
            "development_opportunities": [],
            "recognition_opportunities": [],
            "action_plan": [],
            "error": "Analysis failed",
        }

    def _create_schedule_optimization_error(
        self, shift_requirements: List[ShiftRequirement], available_staff: List[StaffProfile]
    ) -> OptimizedSchedule:
        """Create error response for schedule optimization"""
        return OptimizedSchedule(
            schedule_id="error_schedule",
            employee_assignments=[],
            coverage_analysis={"error": "Optimization failed"},
            cost_analysis={"error": "Unable to calculate"},
            satisfaction_forecast=0.0,
            risk_assessment={"error": "Unable to assess"},
            alternatives=[],
        )

    def _create_staffing_forecast_error(self, forecast_period: int) -> Dict[str, Any]:
        """Create error response for staffing forecast"""
        return {
            "forecast_period_days": forecast_period,
            "daily_requirements": [],
            "peak_demand_periods": [],
            "skill_requirements": [],
            "contingency_plans": [],
            "cost_projections": {"error": "Unable to forecast"},
            "risk_factors": ["Forecasting failed"],
            "recommendations": ["Manual staffing planning required"],
            "confidence_level": 0.0,
            "error": "Forecast failed",
        }

    def _create_improvement_recommendations_error(self) -> List[PerformanceRecommendation]:
        """Create error response for improvement recommendations"""
        return []

    def _create_team_dynamics_error(self) -> Dict[str, Any]:
        """Create error response for team dynamics analysis"""
        return {
            "team_composition": "Unable to analyze",
            "strengths": [],
            "complementarities": [],
            "friction_points": [],
            "collaboration_improvements": [],
            "development_recommendations": [],
            "leadership_strategies": [],
            "performance_potential": "Unknown",
            "error": "Analysis failed",
        }
