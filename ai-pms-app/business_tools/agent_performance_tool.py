"""
Agent Performance Analytics Tool

Provides comprehensive analytics and reporting on agent performance,
efficiency metrics, and improvement recommendations.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
from enum import Enum
from pydantic import BaseModel, Field

from app.agents.database import AIAgent
from app.core.neo4j_db import neo4j_manager
from core.langchain_compat import tool, warn_if_unavailable

logger = logging.getLogger(__name__)

class PerformanceMetricType(str, Enum):
    """Types of performance metrics"""
    TASK_COMPLETION_RATE = "task_completion_rate"
    AVERAGE_HANDLE_TIME = "average_handle_time"
    FIRST_RESOLUTION_RATE = "first_resolution_rate"
    CUSTOMER_SATISFACTION = "customer_satisfaction"
    ERROR_RATE = "error_rate"
    UTILIZATION_RATE = "utilization_rate"
    RESPONSE_TIME = "response_time"

class PerformancePeriod(str, Enum):
    """Performance analysis periods"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"

class PerformanceMetrics(BaseModel):
    """Performance metrics data structure"""
    agent_id: str
    period: PerformancePeriod
    start_date: datetime
    end_date: datetime
    metrics: Dict[PerformanceMetricType, Union[float, int, Dict[str, Any]]]
    benchmarks: Optional[Dict[str, Any]] = None
    trends: Optional[List[Dict[str, Any]]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class PerformanceReport(BaseModel):
    """Performance report data structure"""
    report_id: str
    agent_id: Optional[str] = None  # None for team-wide report
    report_type: PerformancePeriod
    generated_at: datetime
    metrics: PerformanceMetrics
    insights: List[str]
    recommendations: List[str]
    comparison_to_team: Optional[Dict[str, Any]] = None
    goals_progress: Optional[Dict[str, Any]] = None

class AgentPerformanceAnalyticsTool:
    """Advanced agent performance analytics tool"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    async def generate_agent_metrics(
        self,
        agent_id: str,
        period: PerformancePeriod,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> PerformanceMetrics:
        """Generate comprehensive performance metrics for an agent"""
        
        if not start_date:
            start_date = self._get_period_start_date(period)
        if not end_date:
            end_date = datetime.utcnow()
        
        # Fetch agent data
        async with neo4j_manager.get_session() as session:
            # Get agent info
            agent_query = """
                MATCH (a:Agent {id: $agent_id})
                RETURN a.name as name, a.skills as skills, a.status as status
            """
            agent_result = await session.run(agent_query, agent_id=agent_id)
            agent_data = await agent_result.single()
            
            if not agent_data:
                raise ValueError(f"Agent {agent_id} not found")
            
            # Get completed tasks metrics
            tasks_query = """
                MATCH (a:Agent {id: $agent_id})-[r:EXECUTED]->(t:Task)
                WHERE r.completed_at >= $start_date 
                  AND r.completed_at <= $end_date
                  AND r.status = 'completed'
                RETURN 
                    count(t) as completed_tasks,
                    avg(duration.between(r.started_at, r.completed_at)) as avg_handle_time,
                    r.success_rate as success_rate,
                    r.customer_satisfaction as customer_satisfaction
            """
            tasks_result = await session.run(
                tasks_query, 
                agent_id=agent_id,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat()
            )
            tasks_data = await tasks_result.single()
            
            # Get error data
            errors_query = """
                MATCH (a:Agent {id: $agent_id})-[r:EXECUTED]->(t:Task)
                WHERE r.started_at >= $start_date 
                  AND r.started_at <= $end_date
                  AND r.status = 'failed'
                RETURN count(t) as failed_tasks, r.error_type as error_types
            """
            errors_result = await session.run(
                errors_query,
                agent_id=agent_id,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat()
            )
            errors_data = await errors_result.single()
            
            # Get availability/utilization data
            availability_query = """
                MATCH (a:Agent {id: $agent_id})
                WHERE a.last_seen >= $start_date
                RETURN 
                    a.total_available_time as available_time,
                    a.total_busy_time as busy_time,
                    a.total_tasks as total_tasks
            """
            availability_result = await session.run(
                availability_query,
                start_date=start_date.isoformat()
            )
            availability_data = await availability_result.single()
        
        # Calculate metrics
        metrics = self._calculate_metrics(
            tasks_data,
            errors_data,
            availability_data,
            period
        )
        
        # Get benchmarks
        benchmarks = await self._get_team_benchmarks(period, start_date, end_date)
        
        # Calculate trends
        trends = await self._calculate_trends(agent_id, period, start_date, end_date)
        
        return PerformanceMetrics(
            agent_id=agent_id,
            period=period,
            start_date=start_date,
            end_date=end_date,
            metrics=metrics,
            benchmarks=benchmarks,
            trends=trends
        )
    
    def _calculate_metrics(
        self,
        tasks_data: Dict[str, Any],
        errors_data: Dict[str, Any],
        availability_data: Dict[str, Any],
        period: PerformancePeriod
    ) -> Dict[PerformanceMetricType, Union[float, int, Dict[str, Any]]]:
        """Calculate various performance metrics"""
        
        completed_tasks = tasks_data['completed_tasks'] if tasks_data else 0
        failed_tasks = errors_data['failed_tasks'] if errors_data else 0
        total_tasks = completed_tasks + failed_tasks
        
        metrics = {}
        
        # Task Completion Rate
        if total_tasks > 0:
            metrics[PerformanceMetricType.TASK_COMPLETION_RATE] = (completed_tasks / total_tasks) * 100
        else:
            metrics[PerformanceMetricType.TASK_COMPLETION_RATE] = 0.0
        
        # Average Handle Time (in minutes)
        if tasks_data and tasks_data['avg_handle_time']:
            avg_duration = tasks_data['avg_handle_time']
            metrics[PerformanceMetricType.AVERAGE_HANDLE_TIME] = avg_duration.total_seconds() / 60
        else:
            metrics[PerformanceMetricType.AVERAGE_HANDLE_TIME] = 0.0
        
        # Error Rate
        if total_tasks > 0:
            metrics[PerformanceMetricType.ERROR_RATE] = (failed_tasks / total_tasks) * 100
        else:
            metrics[PerformanceMetricType.ERROR_RATE] = 0.0
        
        # Utilization Rate
        if availability_data:
            available_time = availability_data['available_time'] or 0
            busy_time = availability_data['busy_time'] or 0
            if available_time > 0:
                metrics[PerformanceMetricType.UTILIZATION_RATE] = (busy_time / available_time) * 100
            else:
                metrics[PerformanceMetricType.UTILIZATION_RATE] = 0.0
        else:
            metrics[PerformanceMetricType.UTILIZATION_RATE] = 0.0
        
        # Customer Satisfaction (if available)
        if tasks_data and tasks_data['customer_satisfaction']:
            metrics[PerformanceMetricType.CUSTOMER_SATISFACTION] = tasks_data['customer_satisfaction']
        else:
            metrics[PerformanceMetricType.CUSTOMER_SATISFACTION] = 0.0
        
        return metrics
    
    async def _get_team_benchmarks(
        self,
        period: PerformancePeriod,
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Get team-level benchmarks for comparison"""
        
        async with neo4j_manager.get_session() as session:
            query = """
                MATCH (a:Agent)-[r:EXECUTED]->(t:Task)
                WHERE r.completed_at >= $start_date 
                  AND r.completed_at <= $end_date
                  AND r.status = 'completed'
                WITH a, 
                     count(t) as completed_tasks,
                     avg(duration.between(r.started_at, r.completed_at)) as avg_handle_time
                RETURN 
                    avg(completed_tasks) as avg_completed_tasks,
                    avg(avg_handle_time) as team_avg_handle_time
            """
            result = await session.run(
                query,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat()
            )
            data = await result.single()
            
            if data:
                return {
                    "team_avg_completion_rate": 85.0,  # Sample benchmark
                    "team_avg_handle_time": data['team_avg_handle_time'].total_seconds() / 60 if data['team_avg_handle_time'] else 0,
                    "team_avg_satisfaction": 4.2
                }
            
            return {}
    
    async def _calculate_trends(
        self,
        agent_id: str,
        period: PerformancePeriod,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Calculate performance trends over time"""
        
        trends = []
        
        # Get historical data points
        async with neo4j_manager.get_session() as session:
            query = """
                MATCH (a:Agent {id: $agent_id})-[r:EXECUTED]->(t:Task)
                WHERE r.completed_at >= $start_date 
                  AND r.completed_at <= $end_date
                  AND r.status = 'completed'
                RETURN 
                    date(r.completed_at) as completion_date,
                    count(t) as daily_tasks,
                    avg(duration.between(r.started_at, r.completed_at)) as avg_handle_time
                ORDER BY completion_date
            """
            result = await session.run(
                query,
                agent_id=agent_id,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat()
            )
            
            async for record in result:
                trends.append({
                    "date": record["completion_date"].isoformat(),
                    "task_count": record["daily_tasks"],
                    "avg_handle_time": record["avg_handle_time"].total_seconds() / 60 if record["avg_handle_time"] else 0
                })
        
        return trends
    
    def _get_period_start_date(self, period: PerformancePeriod) -> datetime:
        """Get start date for a given period"""
        now = datetime.utcnow()
        
        if period == PerformancePeriod.DAILY:
            return now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == PerformancePeriod.WEEKLY:
            days_since_monday = now.weekday()
            return (now - timedelta(days=days_since_monday)).replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == PerformancePeriod.MONTHLY:
            return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif period == PerformancePeriod.QUARTERLY:
            quarter_start_month = ((now.month - 1) // 3) * 3 + 1
            return now.replace(month=quarter_start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
        
        return now - timedelta(days=30)  # Default to last 30 days
    
    async def generate_performance_report(
        self,
        agent_id: Optional[str] = None,
        period: PerformancePeriod = PerformancePeriod.WEEKLY,
        include_recommendations: bool = True
    ) -> PerformanceReport:
        """Generate comprehensive performance report"""
        
        start_date = self._get_period_start_date(period)
        end_date = datetime.utcnow()
        
        # Generate metrics
        if agent_id:
            metrics = await self.generate_agent_metrics(agent_id, period, start_date, end_date)
        else:
            # Team-wide metrics (simplified for now)
            metrics = await self._generate_team_metrics(period, start_date, end_date)
        
        # Generate insights and recommendations
        insights = await self._generate_insights(metrics, agent_id)
        recommendations = []
        if include_recommendations:
            recommendations = await self._generate_recommendations(metrics, agent_id)
        
        # Get team comparison
        comparison_to_team = None
        if agent_id and metrics.benchmarks:
            comparison_to_team = await self._compare_to_team(metrics, metrics.benchmarks)
        
        return PerformanceReport(
            report_id=f"perf_{agent_id or 'team'}_{period.value}_{int(datetime.utcnow().timestamp())}",
            agent_id=agent_id,
            report_type=period,
            generated_at=datetime.utcnow(),
            metrics=metrics,
            insights=insights,
            recommendations=recommendations,
            comparison_to_team=comparison_to_team
        )
    
    async def _generate_insights(
        self,
        metrics: PerformanceMetrics,
        agent_id: Optional[str] = None
    ) -> List[str]:
        """Generate performance insights"""
        
        insights = []
        metrics_data = metrics.metrics
        
        # Completion rate insights
        completion_rate = metrics_data.get(PerformanceMetricType.TASK_COMPLETION_RATE, 0)
        if completion_rate >= 95:
            insights.append("Excellent task completion rate - consistently high performance")
        elif completion_rate >= 85:
            insights.append("Good task completion rate - meeting expectations")
        elif completion_rate < 70:
            insights.append("Task completion rate below target - may need additional support")
        
        # Handle time insights
        avg_handle_time = metrics_data.get(PerformanceMetricType.AVERAGE_HANDLE_TIME, 0)
        if avg_handle_time > 0:
            if avg_handle_time < 5:
                insights.append("Very efficient task handling - excellent time management")
            elif avg_handle_time > 30:
                insights.append("Extended task handling time - may need process optimization")
        
        # Error rate insights
        error_rate = metrics_data.get(PerformanceMetricType.ERROR_RATE, 0)
        if error_rate > 15:
            insights.append("Elevated error rate - review training and process documentation")
        elif error_rate < 5:
            insights.append("Low error rate - high quality work")
        
        # Utilization insights
        utilization = metrics_data.get(PerformanceMetricType.UTILIZATION_RATE, 0)
        if utilization > 90:
            insights.append("High utilization - consider workload balancing")
        elif utilization < 50:
            insights.append("Low utilization - opportunity for increased task allocation")
        
        return insights
    
    async def _generate_recommendations(
        self,
        metrics: PerformanceMetrics,
        agent_id: Optional[str] = None
    ) -> List[str]:
        """Generate performance improvement recommendations"""
        
        recommendations = []
        metrics_data = metrics.metrics
        
        # Completion rate recommendations
        completion_rate = metrics_data.get(PerformanceMetricType.TASK_COMPLETION_RATE, 0)
        if completion_rate < 85:
            recommendations.append("Consider additional training on complex task handling")
            recommendations.append("Review and optimize task workflows")
        
        # Handle time recommendations
        avg_handle_time = metrics_data.get(PerformanceMetricType.AVERAGE_HANDLE_TIME, 0)
        if avg_handle_time > 20:
            recommendations.append("Implement time management training")
            recommendations.append("Review task complexity and agent skill matching")
        
        # Error rate recommendations
        error_rate = metrics_data.get(PerformanceMetricType.ERROR_RATE, 0)
        if error_rate > 10:
            recommendations.append("Enhance error handling protocols")
            recommendations.append("Provide targeted training on common error scenarios")
        
        # Utilization recommendations
        utilization = metrics_data.get(PerformanceMetricType.UTILIZATION_RATE, 0)
        if utilization < 60:
            recommendations.append("Increase task allocation or cross-train for broader skill coverage")
        elif utilization > 85:
            recommendations.append("Consider load balancing to prevent burnout")
        
        return recommendations
    
    async def _compare_to_team(
        self,
        agent_metrics: PerformanceMetrics,
        benchmarks: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compare agent performance to team benchmarks"""
        
        comparison = {}
        agent_data = agent_metrics.metrics
        
        # Compare completion rate
        agent_completion = agent_data.get(PerformanceMetricType.TASK_COMPLETION_RATE, 0)
        team_completion = benchmarks.get("team_avg_completion_rate", 0)
        comparison["completion_rate_vs_team"] = agent_completion - team_completion
        
        # Compare handle time
        agent_handle_time = agent_data.get(PerformanceMetricType.AVERAGE_HANDLE_TIME, 0)
        team_handle_time = benchmarks.get("team_avg_handle_time", 0)
        comparison["handle_time_vs_team"] = agent_handle_time - team_handle_time
        
        # Compare satisfaction
        agent_satisfaction = agent_data.get(PerformanceMetricType.CUSTOMER_SATISFACTION, 0)
        team_satisfaction = benchmarks.get("team_avg_satisfaction", 0)
        comparison["satisfaction_vs_team"] = agent_satisfaction - team_satisfaction
        
        return comparison
    
    async def _generate_team_metrics(
        self,
        period: PerformancePeriod,
        start_date: datetime,
        end_date: datetime
    ) -> PerformanceMetrics:
        """Generate team-wide performance metrics"""
        
        async with neo4j_manager.get_session() as session:
            query = """
                MATCH (a:Agent)-[r:EXECUTED]->(t:Task)
                WHERE r.completed_at >= $start_date 
                  AND r.completed_at <= $end_date
                  AND r.status = 'completed'
                RETURN 
                    count(t) as total_completed,
                    avg(duration.between(r.started_at, r.completed_at)) as avg_handle_time,
                    avg(r.customer_satisfaction) as avg_satisfaction
            """
            result = await session.run(
                query,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat()
            )
            data = await result.single()
        
        metrics = {}
        if data:
            metrics[PerformanceMetricType.TASK_COMPLETION_RATE] = 85.0  # Team average
            metrics[PerformanceMetricType.AVERAGE_HANDLE_TIME] = data['avg_handle_time'].total_seconds() / 60 if data['avg_handle_time'] else 0
            metrics[PerformanceMetricType.CUSTOMER_SATISFACTION] = data['avg_satisfaction'] or 0
        
        return PerformanceMetrics(
            agent_id="team",
            period=period,
            start_date=start_date,
            end_date=end_date,
            metrics=metrics
        )
    
    async def track_goal_progress(
        self,
        agent_id: str,
        goal_type: PerformanceMetricType,
        target_value: float,
        current_value: Optional[float] = None
    ) -> Dict[str, Any]:
        """Track progress towards performance goals"""
        
        if current_value is None:
            # Get current value from latest metrics
            metrics = await self.generate_agent_metrics(
                agent_id, 
                PerformancePeriod.MONTHLY
            )
            current_value = metrics.metrics.get(goal_type, 0)
        
        progress_percentage = (current_value / target_value) * 100 if target_value > 0 else 0
        
        return {
            "agent_id": agent_id,
            "goal_type": goal_type.value,
            "target_value": target_value,
            "current_value": current_value,
            "progress_percentage": min(progress_percentage, 100),
            "on_track": progress_percentage >= 80,
            "updated_at": datetime.utcnow().isoformat()
        }

# Initialize the analytics tool
performance_analytics = AgentPerformanceAnalyticsTool()

# Tool definitions for LangChain integration
@tool
async def generate_agent_performance_metrics(
    agent_id: str,
    period: str = "weekly",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Generate comprehensive performance metrics for an agent.
    
    Args:
        agent_id: ID of the agent to analyze
        period: Analysis period (daily, weekly, monthly, quarterly)
        start_date: Optional start date (ISO format)
        end_date: Optional end date (ISO format)
    
    Returns:
        Performance metrics including completion rate, handle time, error rate, etc.
    """
    try:
        period_enum = PerformancePeriod(period)
        start_dt = datetime.fromisoformat(start_date) if start_date else None
        end_dt = datetime.fromisoformat(end_date) if end_date else None
        
        metrics = await performance_analytics.generate_agent_metrics(
            agent_id, period_enum, start_dt, end_dt
        )
        
        return {
            "success": True,
            "metrics": metrics.model_dump(),
            "message": f"Generated {period} performance metrics for agent {agent_id}"
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": f"Failed to generate metrics for agent {agent_id}"}

@tool
async def generate_performance_report(
    agent_id: Optional[str] = None,
    period: str = "weekly",
    include_recommendations: bool = True
) -> Dict[str, Any]:
    """
    Generate comprehensive performance report with insights and recommendations.
    
    Args:
        agent_id: ID of the agent (None for team-wide report)
        period: Report period (daily, weekly, monthly, quarterly)
        include_recommendations: Whether to include improvement recommendations
    
    Returns:
        Performance report with metrics, insights, and recommendations
    """
    try:
        period_enum = PerformancePeriod(period)
        
        report = await performance_analytics.generate_performance_report(
            agent_id, period_enum, include_recommendations
        )
        
        return {
            "success": True,
            "report": report.model_dump(),
            "message": f"Generated {period} performance report for {agent_id or 'team'}"
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to generate performance report"}

@tool
async def track_performance_goal(
    agent_id: str,
    goal_type: str,
    target_value: float,
    current_value: Optional[float] = None
) -> Dict[str, Any]:
    """
    Track progress towards performance goals.
    
    Args:
        agent_id: ID of the agent
        goal_type: Type of performance goal (task_completion_rate, average_handle_time, etc.)
        target_value: Target value to achieve
        current_value: Current value (calculated if not provided)
    
    Returns:
        Goal progress information including percentage and status
    """
    try:
        metric_type = PerformanceMetricType(goal_type)
        
        progress = await performance_analytics.track_goal_progress(
            agent_id, metric_type, target_value, current_value
        )
        
        return {
            "success": True,
            "progress": progress,
            "message": f"Tracked {goal_type} goal progress for agent {agent_id}"
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to track performance goal"}

@tool
async def compare_agent_performance(
    agent_ids: List[str],
    period: str = "weekly",
    metrics: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Compare performance across multiple agents.
    
    Args:
        agent_ids: List of agent IDs to compare
        period: Analysis period (daily, weekly, monthly, quarterly)
        metrics: Specific metrics to compare (all if not provided)
    
    Returns:
        Comparative performance analysis across agents
    """
    try:
        period_enum = PerformancePeriod(period)
        comparison = {}
        
        for agent_id in agent_ids:
            agent_metrics = await performance_analytics.generate_agent_metrics(
                agent_id, period_enum
            )
            
            comparison[agent_id] = {
                "agent_id": agent_id,
                "metrics": agent_metrics.metrics
            }
        
        return {
            "success": True,
            "comparison": comparison,
            "period": period,
            "message": f"Compared performance for {len(agent_ids)} agents"
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to compare agent performance"}