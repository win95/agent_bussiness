from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
import numpy as np
from enum import Enum

from app.domain.models.employee import Employee, Department
from app.core.neo4j_db import Neo4jConnection
from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
from app.infrastructure.business_tools.base_business_tool import BaseBusinessTool


class PerformanceMetric(str, Enum):
    PRODUCTIVITY = "PRODUCTIVITY"
    QUALITY = "QUALITY"
    EFFICIENCY = "EFFICIENCY"
    ATTENDANCE = "ATTENDANCE"
    SATISFACTION = "SATISFACTION"
    COLLABORATION = "COLLABORATION"


class EmployeePerformance(BaseModel):
    employee_id: str
    employee_name: str
    department_id: str
    position: str
    metrics: Dict[PerformanceMetric, float]
    trend_scores: Dict[PerformanceMetric, float]  # Positive = improving, Negative = declining
    peer_comparison: Dict[PerformanceMetric, float]  # Percentile ranking
    strengths: List[str]
    improvement_areas: List[str]
    performance_score: float
    last_updated: datetime


class DepartmentPerformance(BaseModel):
    department_id: str
    department_name: str
    total_employees: int
    average_performance_score: float
    top_performers: List[str]  # Employee IDs
    improvement_candidates: List[str]  # Employee IDs
    key_metrics: Dict[PerformanceMetric, float]
    efficiency_trends: Dict[str, float]  # Monthly trends
    resource_utilization: float
    collaboration_score: float


class StaffPerformanceAnalytics(BaseBusinessTool):
    """Advanced staff performance analytics and insights service"""
    
    def __init__(self, neo4j_conn: Neo4jConnection, analytics_engine: AdvancedAnalyticsEngine):
        super().__init__("StaffPerformanceAnalytics")
        self.neo4j = neo4j_conn
        self.analytics = analytics_engine
    
    async def analyze_employee_performance(
        self, 
        employee_id: str, 
        days_back: int = 30
    ) -> EmployeePerformance:
        """Comprehensive performance analysis for individual employee"""
        
        # Get employee data
        emp_query = """
        MATCH (e:Employee {id: $employee_id})-[:EMPLOYEE_OF]->(d:Department)
        RETURN e, d
        """
        
        emp_result = await self.neo4j.execute_query(emp_query, {"employee_id": employee_id})
        if not emp_result:
            raise ValueError(f"Employee {employee_id} not found")
        
        employee_data = emp_result[0]["e"]
        department_data = emp_result[0]["d"]
        
        # Get performance metrics from various sources
        metrics = await self._calculate_performance_metrics(employee_id, days_back)
        trends = await self._calculate_performance_trends(employee_id, days_back)
        peer_comparison = await self._calculate_peer_ranking(employee_id, department_data["id"], metrics)
        strengths, improvement_areas = await self._identify_strengths_weaknesses(metrics, peer_comparison)
        
        # Calculate overall performance score
        performance_score = self._calculate_overall_performance_score(metrics)
        
        return EmployeePerformance(
            employee_id=employee_id,
            employee_name=employee_data["name"],
            department_id=department_data["id"],
            position=employee_data.get("position", "Staff"),
            metrics=metrics,
            trend_scores=trends,
            peer_comparison=peer_comparison,
            strengths=strengths,
            improvement_areas=improvement_areas,
            performance_score=performance_score,
            last_updated=datetime.now()
        )
    
    async def analyze_department_performance(
        self, 
        department_id: str, 
        days_back: int = 30
    ) -> DepartmentPerformance:
        """Comprehensive department performance analysis"""
        
        # Get department data
        dept_query = """
        MATCH (d:Department {id: $department_id})
        OPTIONAL MATCH (d)-[:HAS_EMPLOYEE]->(e:Employee)
        WHERE e.status = 'ACTIVE'
        RETURN d, collect(e) as employees
        """
        
        dept_result = await self.neo4j.execute_query(dept_query, {"department_id": department_id})
        if not dept_result:
            raise ValueError(f"Department {department_id} not found")
        
        department_data = dept_result[0]["d"]
        employees = dept_result[0]["employees"]
        
        # Analyze each employee
        employee_performances = []
        for employee in employees:
            try:
                perf = await self.analyze_employee_performance(employee["id"], days_back)
                employee_performances.append(perf)
            except Exception as e:
                print(f"Error analyzing employee {employee['id']}: {e}")
                continue
        
        if not employee_performances:
            return DepartmentPerformance(
                department_id=department_id,
                department_name=department_data["name"],
                total_employees=0,
                average_performance_score=0.0,
                top_performers=[],
                improvement_candidates=[],
                key_metrics={},
                efficiency_trends={},
                resource_utilization=0.0,
                collaboration_score=0.0
            )
        
        # Calculate department metrics
        avg_performance = np.mean([p.performance_score for p in employee_performances])
        top_performers = sorted(employee_performances, key=lambda x: x.performance_score, reverse=True)[:3]
        improvement_candidates = sorted(employee_performances, key=lambda x: x.performance_score)[:3]
        
        # Key metrics aggregation
        key_metrics = {}
        for metric in PerformanceMetric:
            values = []
            for perf in employee_performances:
                if metric in perf.metrics:
                    values.append(perf.metrics[metric])
            key_metrics[metric] = np.mean(values) if values else 0.0
        
        # Efficiency trends
        efficiency_trends = await self._calculate_department_efficiency_trends(department_id, days_back)
        
        # Resource utilization
        resource_utilization = await self._calculate_resource_utilization(department_id, days_back)
        
        # Collaboration score
        collaboration_score = await self._calculate_collaboration_score(department_id, days_back)
        
        return DepartmentPerformance(
            department_id=department_id,
            department_name=department_data["name"],
            total_employees=len(employees),
            average_performance_score=avg_performance,
            top_performers=[p.employee_id for p in top_performers],
            improvement_candidates=[p.employee_id for p in improvement_candidates],
            key_metrics=key_metrics,
            efficiency_trends=efficiency_trends,
            resource_utilization=resource_utilization,
            collaboration_score=collaboration_score
        )
    
    async def _calculate_performance_metrics(
        self, 
        employee_id: str, 
        days_back: int
    ) -> Dict[PerformanceMetric, float]:
        """Calculate performance metrics from various data sources"""
        
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        # Get task performance data
        task_query = """
        MATCH (e:Employee {id: $employee_id})-[:PERFORMED]->(t:Task)
        WHERE t.timestamp >= datetime($cutoff_date)
        RETURN 
            count(t) as total_tasks,
            avg(t.completion_time_hours) as avg_completion_time,
            avg(t.quality_score) as avg_quality_score,
            sum(t.rework_count) as total_rework
        """
        
        task_result = await self.neo4j.execute_query(
            task_query, 
            {"employee_id": employee_id, "cutoff_date": cutoff_date.isoformat()}
        )
        
        # Get attendance data
        attendance_query = """
        MATCH (e:Employee {id: $employee_id})-[:HAS_SCHEDULE]->(s:Schedule)
        WHERE s.date >= datetime($cutoff_date)
        RETURN 
            count(s) as scheduled_shifts,
            sum(CASE WHEN s.actual_arrival <= s.scheduled_arrival + duration('PT15M') THEN 1 ELSE 0 END) as on_time_shifts,
            sum(s.hours_worked) as total_hours
        """
        
        attendance_result = await self.neo4j.execute_query(
            attendance_query,
            {"employee_id": employee_id, "cutoff_date": cutoff_date.isoformat()}
        )
        
        # Get collaboration data
        collaboration_query = """
        MATCH (e:Employee {id: $employee_id})-[:COLLABORATES_WITH]->(colleague:Employee)
        MATCH (e)-[:PARTICIPATED_IN]->(m:Meeting)<-[:PARTICIPATED_IN]-(colleague)
        WHERE m.timestamp >= datetime($cutoff_date)
        RETURN count(DISTINCT colleague) as collaboration_count
        """
        
        collaboration_result = await self.neo4j.execute_query(
            collaboration_query,
            {"employee_id": employee_id, "cutoff_date": cutoff_date.isoformat()}
        )
        
        # Calculate metrics
        task_data = task_result[0] if task_result else {}
        attendance_data = attendance_result[0] if attendance_result else {}
        collab_data = collaboration_result[0] if collaboration_result else {}
        
        metrics = {}
        
        # Productivity: Tasks completed per hour
        total_hours = attendance_data.get("total_hours", 1)
        metrics[PerformanceMetric.PRODUCTIVITY] = task_data.get("total_tasks", 0) / max(total_hours, 1)
        
        # Quality: Average quality score (normalized to 0-1)
        metrics[PerformanceMetric.QUALITY] = (task_data.get("avg_quality_score", 0) or 0) / 100
        
        # Efficiency: Inverse of average completion time + rework penalty
        avg_completion = task_data.get("avg_completion_time", 1) or 1
        total_rework = task_data.get("total_rework", 0) or 0
        rework_penalty = total_rework * 0.1
        metrics[PerformanceMetric.EFFICIENCY] = max(0, 1 / (avg_completion + rework_penalty))
        
        # Attendance: Punctuality rate
        scheduled_shifts = attendance_data.get("scheduled_shifts", 1)
        on_time_shifts = attendance_data.get("on_time_shifts", 0)
        metrics[PerformanceMetric.ATTENDANCE] = on_time_shifts / max(scheduled_shifts, 1)
        
        # Satisfaction: Simulated from performance consistency and quality
        consistency_score = 1 - abs(np.std([metrics[PerformanceMetric.PRODUCTIVITY], 
                                           metrics[PerformanceMetric.QUALITY]]))
        metrics[PerformanceMetric.SATISFACTION] = (metrics[PerformanceMetric.QUALITY] + consistency_score) / 2
        
        # Collaboration: Number of collaboration partners
        metrics[PerformanceMetric.COLLABORATION] = min(1.0, collab_data.get("collaboration_count", 0) / 10)
        
        return metrics
    
    async def _calculate_performance_trends(
        self, 
        employee_id: str, 
        days_back: int
    ) -> Dict[PerformanceMetric, float]:
        """Calculate performance trends over time"""
        
        # Get performance data in time buckets (weeks)
        weeks = days_back // 7 + 1
        weekly_metrics = []
        
        for week in range(weeks):
            start_date = datetime.now() - timedelta(days=(week + 1) * 7)
            end_date = datetime.now() - timedelta(days=week * 7)
            
            week_metrics = await self._calculate_performance_metrics(employee_id, 7)
            weekly_metrics.append(week_metrics)
        
        # Calculate trends (simple linear regression slope)
        trends = {}
        for metric in PerformanceMetric:
            values = [week.get(metric, 0) for week in weekly_metrics if week.get(metric) is not None]
            if len(values) >= 2:
                # Simple trend calculation
                trend = (values[-1] - values[0]) / len(values) if values else 0
                trends[metric] = trend
            else:
                trends[metric] = 0.0
        
        return trends
    
    async def _calculate_peer_ranking(
        self, 
        employee_id: str, 
        department_id: str, 
        metrics: Dict[PerformanceMetric, float]
    ) -> Dict[PerformanceMetric, float]:
        """Calculate percentile ranking against peers"""
        
        # Get all employees in department
        peer_query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        WHERE e.status = 'ACTIVE' AND e.id <> $employee_id
        RETURN e.id as peer_id
        """
        
        peer_result = await self.neo4j.execute_query(
            peer_query, 
            {"department_id": department_id, "employee_id": employee_id}
        )
        
        # Calculate metrics for all peers
        all_values = {metric: [metrics[metric]] for metric in PerformanceMetric}
        
        for peer in peer_result:
            try:
                peer_metrics = await self._calculate_performance_metrics(peer["peer_id"], 30)
                for metric in PerformanceMetric:
                    if metric in peer_metrics:
                        all_values[metric].append(peer_metrics[metric])
            except Exception:
                continue
        
        # Calculate percentiles
        percentiles = {}
        for metric, values in all_values.items():
            if len(values) > 1:
                employee_value = metrics.get(metric, 0)
                percentile = sum(1 for v in values if v <= employee_value) / len(values)
                percentiles[metric] = percentile
            else:
                percentiles[metric] = 1.0
        
        return percentiles
    
    async def _identify_strengths_weaknesses(
        self, 
        metrics: Dict[PerformanceMetric, float], 
        peer_comparison: Dict[PerformanceMetric, float]
    ) -> tuple[List[str], List[str]]:
        """Identify employee strengths and areas for improvement"""
        
        strengths = []
        improvement_areas = []
        
        for metric, value in metrics.items():
            percentile = peer_comparison.get(metric, 0.5)
            
            if value >= 0.8 and percentile >= 0.75:
                strengths.append(metric.value)
            elif value < 0.6 or percentile < 0.25:
                improvement_areas.append(metric.value)
        
        return strengths, improvement_areas
    
    def _calculate_overall_performance_score(
        self, 
        metrics: Dict[PerformanceMetric, float]
    ) -> float:
        """Calculate overall performance score with weighted metrics"""
        
        weights = {
            PerformanceMetric.PRODUCTIVITY: 0.25,
            PerformanceMetric.QUALITY: 0.25,
            PerformanceMetric.EFFICIENCY: 0.20,
            PerformanceMetric.ATTENDANCE: 0.15,
            PerformanceMetric.SATISFACTION: 0.10,
            PerformanceMetric.COLLABORATION: 0.05
        }
        
        weighted_score = sum(
            metrics.get(metric, 0) * weight 
            for metric, weight in weights.items()
        )
        
        return min(1.0, weighted_score)
    
    async def _calculate_department_efficiency_trends(
        self, 
        department_id: str, 
        days_back: int
    ) -> Dict[str, float]:
        """Calculate monthly efficiency trends for department"""
        
        trends = {}
        months = days_back // 30 + 1
        
        for month in range(months):
            start_date = datetime.now() - timedelta(days=(month + 1) * 30)
            end_date = datetime.now() - timedelta(days=month * 30)
            
            # Get monthly metrics
            monthly_query = """
            MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
            MATCH (e)-[:PERFORMED]->(t:Task)
            WHERE t.timestamp >= datetime($start_date) AND t.timestamp < datetime($end_date)
            RETURN 
                count(t) as total_tasks,
                avg(t.completion_time_hours) as avg_completion_time,
                avg(t.quality_score) as avg_quality_score
            """
            
            result = await self.neo4j.execute_query(
                monthly_query,
                {
                    "department_id": department_id,
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat()
                }
            )
            
            if result:
                data = result[0]
                efficiency = data.get("avg_quality_score", 0) / max(data.get("avg_completion_time", 1), 1)
                trends[f"month_{month}"] = efficiency or 0
            else:
                trends[f"month_{month}"] = 0
        
        return trends
    
    async def _calculate_resource_utilization(
        self, 
        department_id: str, 
        days_back: int
    ) -> float:
        """Calculate resource utilization rate"""
        
        utilization_query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        WHERE e.status = 'ACTIVE'
        MATCH (e)-[:HAS_SCHEDULE]->(s:Schedule)
        WHERE s.date >= datetime() - duration('P%dD')
        RETURN 
            sum(s.scheduled_hours) as total_scheduled_hours,
            sum(s.hours_worked) as total_worked_hours
        """ % days_back
        
        result = await self.neo4j.execute_query(utilization_query, {"department_id": department_id})
        
        if result:
            data = result[0]
            scheduled = data.get("total_scheduled_hours", 1)
            worked = data.get("total_worked_hours", 0)
            return min(1.0, worked / max(scheduled, 1))
        
        return 0.0
    
    async def _calculate_collaboration_score(
        self, 
        department_id: str, 
        days_back: int
    ) -> float:
        """Calculate department collaboration score"""
        
        collab_query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        MATCH (e)-[:COLLABORATES_WITH]->(colleague:Employee)
        WHERE e.id < colleague.id  // Avoid double counting
        MATCH (e)-[:PARTICIPATED_IN]->(m:Meeting)<-[:PARTICIPATED_IN]-(colleague)
        WHERE m.timestamp >= datetime() - duration('P%dD')
        WITH e, colleague, count(m) as meeting_count
        RETURN count(DISTINCT [e.id, colleague.id]) as collaboration_pairs,
            avg(meeting_count) as avg_meetings_per_pair
        """ % days_back
        
        result = await self.neo4j.execute_query(collab_query, {"department_id": department_id})
        
        if result:
            data = result[0]
            pairs = data.get("collaboration_pairs", 0)
            avg_meetings = data.get("avg_meetings_per_pair", 0)
            return min(1.0, (pairs * 0.3 + avg_meetings * 0.1) / 10)  # Normalize to 0-1
        
        return 0.0
    
    async def get_performance_insights(
        self, 
        department_id: Optional[str] = None,
        top_n: int = 10
    ) -> Dict[str, Any]:
        """Get comprehensive performance insights and recommendations"""
        
        if department_id:
            departments = [{"id": department_id}]
        else:
            # Get all departments
            dept_query = "MATCH (d:Department) RETURN d.id as id"
            dept_result = await self.neo4j.execute_query(dept_query)
            departments = dept_result
        
        insights = {
            "analysis_period": "30 days",
            "departments": [],
            "overall_insights": {
                "top_performers": [],
                "improvement_opportunities": [],
                "key_trends": {},
                "recommendations": []
            }
        }
        
        all_employees = []
        
        for dept in departments:
            try:
                dept_perf = await self.analyze_department_performance(dept["id"])
                
                # Get all employees for cross-department ranking
                for emp_id in dept_perf.top_performers + dept_perf.improvement_candidates:
                    try:
                        emp_perf = await self.analyze_employee_performance(emp_id)
                        all_employees.append(emp_perf)
                    except Exception:
                        continue
                
                insights["departments"].append(dept_perf.dict())
            except Exception as e:
                print(f"Error analyzing department {dept['id']}: {e}")
                continue
        
        # Overall insights
        if all_employees:
            # Top performers across all departments
            top_overall = sorted(all_employees, key=lambda x: x.performance_score, reverse=True)[:top_n]
            insights["overall_insights"]["top_performers"] = [
                {
                    "employee_id": emp.employee_id,
                    "employee_name": emp.employee_name,
                    "department_id": emp.department_id,
                    "performance_score": emp.performance_score
                }
                for emp in top_overall
            ]
            
            # Employees needing improvement
            improvement_needed = sorted(all_employees, key=lambda x: x.performance_score)[:top_n]
            insights["overall_insights"]["improvement_opportunities"] = [
                {
                    "employee_id": emp.employee_id,
                    "employee_name": emp.employee_name,
                    "department_id": emp.department_id,
                    "performance_score": emp.performance_score,
                    "improvement_areas": emp.improvement_areas
                }
                for emp in improvement_needed
            ]
        
        # Generate recommendations
        insights["overall_insights"]["recommendations"] = await self._generate_recommendations(insights)
        
        return insights
    
    async def _generate_recommendations(self, insights: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on insights"""
        
        recommendations = []
        
        # Analyze department performance
        for dept in insights.get("departments", []):
            if dept["average_performance_score"] < 0.7:
                recommendations.append(
                    f"Department '{dept['department_name']}' requires performance improvement intervention"
                )
            
            if dept["resource_utilization"] < 0.6:
                recommendations.append(
                    f"Optimize resource allocation in '{dept['department_name']}' - low utilization detected"
                )
            
            if dept["collaboration_score"] < 0.5:
                recommendations.append(
                    f"Improve cross-team collaboration in '{dept['department_name']}'"
                )
        
        # Analyze overall trends
        for emp in insights.get("overall_insights", {}).get("improvement_opportunities", []):
            if "QUALITY" in emp["improvement_areas"]:
                recommendations.append(
                    f"Provide quality training for {emp['employee_name']}"
                )
            if "PRODUCTIVITY" in emp["improvement_areas"]:
                recommendations.append(
                    f"Review workload and processes for {emp['employee_name']}"
                )
        
        return recommendations[:10]  # Return top 10 recommendations