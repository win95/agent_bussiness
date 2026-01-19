from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any, Tuple
from pydantic import BaseModel, Field
from enum import Enum
import asyncio

from app.domain.models.employee import Employee, Department, Skill
from app.domain.services.staff_scheduling_service import StaffSchedulingService, SchedulingOptimizationResult
from app.application.analytics.staff_performance_analytics import StaffPerformanceAnalytics, EmployeePerformance
from app.core.neo4j_db import Neo4jConnection
from app.infrastructure.business_tools.base_business_tool import BaseBusinessTool


class TaskType(str, Enum):
    HOUSEKEEPING = "HOUSEKEEPING"
    FRONT_DESK = "FRONT_DESK"
    MAINTENANCE = "MAINTENANCE"
    FOOD_SERVICE = "FOOD_SERVICE"
    SECURITY = "SECURITY"
    CONCIERGE = "CONCIERGE"


class TaskPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class StaffingTask(BaseModel):
    task_id: str
    task_type: TaskType
    priority: TaskPriority
    department_id: str
    required_skills: List[str]
    estimated_duration_hours: float
    deadline: Optional[datetime] = None
    location: str
    description: str
    created_at: datetime = Field(default_factory=datetime.now)


class TaskAssignment(BaseModel):
    task_id: str
    employee_id: str
    assigned_at: datetime = Field(default_factory=datetime.now)
    expected_completion: datetime
    confidence_score: float
    assignment_reason: str


class WorkloadBalance(BaseModel):
    employee_id: str
    current_hours: float
    capacity_hours: float
    utilization_rate: float
    stress_level: float
    recommended_adjustments: List[str]


class OptimizationResult(BaseModel):
    task_assignments: List[TaskAssignment]
    workload_balances: List[WorkloadBalance]
    optimization_score: float
    efficiency_improvement: float
    cost_reduction: float
    completion_time_improvement: float


class StaffOptimizationTool(BaseBusinessTool):
    """AI-powered staff optimization for task assignment and workload balancing"""
    
    def __init__(self, neo4j_conn: Neo4jConnection):
        super().__init__("StaffOptimizationTool")
        self.neo4j = neo4j_conn
        self.scheduling_service = None  # Will be injected via ServiceRegistry
        self.performance_analytics = None  # Will be injected via ServiceRegistry
    
    def set_dependencies(self, scheduling_service: StaffSchedulingService, performance_analytics: StaffPerformanceAnalytics):
        """Inject required services"""
        self.scheduling_service = scheduling_service
        self.performance_analytics = performance_analytics
    
    async def optimize_task_assignment(
        self, 
        tasks: List[StaffingTask],
        department_id: Optional[str] = None
    ) -> OptimizationResult:
        """Optimize task assignment based on skills, workload, and performance"""
        
        # Get available employees
        available_employees = await self._get_available_employees(department_id)
        
        # Get employee performance data
        employee_performances = {}
        for emp in available_employees:
            try:
                perf = await self.performance_analytics.analyze_employee_performance(emp.id, days_back=7)
                employee_performances[emp.id] = perf
            except Exception as e:
                print(f"Error getting performance for {emp.id}: {e}")
                continue
        
        # Sort tasks by priority and deadline
        sorted_tasks = sorted(tasks, key=lambda t: (self._priority_score(t.priority), t.deadline or datetime.max))
        
        # Initialize workload tracking
        workloads = {emp.id: 0.0 for emp in available_employees}
        assignments = []
        
        # Assign tasks
        for task in sorted_tasks:
            best_assignment = await self._find_best_employee_for_task(
                task, available_employees, employee_performances, workloads
            )
            
            if best_assignment:
                assignment = TaskAssignment(
                    task_id=task.task_id,
                    employee_id=best_assignment["employee_id"],
                    expected_completion=best_assignment["completion_time"],
                    confidence_score=best_assignment["confidence"],
                    assignment_reason=best_assignment["reason"]
                )
                assignments.append(assignment)
                workloads[best_assignment["employee_id"]] += task.estimated_duration_hours
        
        # Calculate workload balances
        workload_balances = []
        emp_dict = {emp.id: emp for emp in available_employees}
        
        for emp_id, hours in workloads.items():
            if emp_id in emp_dict:
                emp = emp_dict[emp_id]
                capacity = self._get_employee_capacity(emp)
                utilization = hours / max(capacity, 1)
                stress = self._calculate_stress_level(utilization, employee_performances.get(emp_id))
                
                balance = WorkloadBalance(
                    employee_id=emp_id,
                    current_hours=hours,
                    capacity_hours=capacity,
                    utilization_rate=utilization,
                    stress_level=stress,
                    recommended_adjustments=self._generate_adjustments(utilization, stress)
                )
                workload_balances.append(balance)
        
        # Calculate optimization metrics
        optimization_score = await self._calculate_optimization_score(assignments, tasks, available_employees)
        efficiency_improvement = await self._estimate_efficiency_improvement(assignments)
        cost_reduction = await self._estimate_cost_reduction(assignments)
        completion_time_improvement = await self._estimate_completion_improvement(assignments, tasks)
        
        return OptimizationResult(
            task_assignments=assignments,
            workload_balances=workload_balances,
            optimization_score=optimization_score,
            efficiency_improvement=efficiency_improvement,
            cost_reduction=cost_reduction,
            completion_time_improvement=completion_time_improvement
        )
    
    async def balance_workload(
        self, 
        department_id: str,
        target_utilization: float = 0.8
    ) -> Dict[str, Any]:
        """Balance workload across department employees"""
        
        # Get current workload distribution
        current_workloads = await self._get_current_workloads(department_id)
        
        # Get employee capacities and performance
        employees_query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        WHERE e.status = 'ACTIVE'
        RETURN e
        """
        
        result = await self.neo4j.execute_query(employees_query, {"department_id": department_id})
        employees = [Employee(**record["e"]) for record in result]
        
        # Calculate rebalancing recommendations
        recommendations = []
        total_hours = sum(wl["hours"] for wl in current_workloads)
        target_per_employee = total_hours / len(employees) * target_utilization
        
        for emp in employees:
            current_workload = next((wl for wl in current_workloads if wl["employee_id"] == emp.id), {"hours": 0})
            current_hours = current_workload["hours"]
            
            if current_hours > target_per_employee * 1.2:  # Overloaded
                excess_hours = current_hours - target_per_employee
                recommendations.append({
                    "employee_id": emp.id,
                    "action": "REDUCE_WORKLOAD",
                    "hours_to_redistribute": excess_hours,
                    "suggested_actions": [
                        f"Transfer {excess_hours:.1f} hours to other team members",
                        "Postpone non-urgent tasks",
                        "Request temporary assistance"
                    ]
                })
            elif current_hours < target_per_employee * 0.6:  # Underutilized
                capacity_increase = target_per_employee - current_hours
                recommendations.append({
                    "employee_id": emp.id,
                    "action": "INCREASE_WORKLOAD",
                    "available_capacity": capacity_increase,
                    "suggested_actions": [
                        f"Assign additional {capacity_increase:.1f} hours of work",
                        "Cross-train for additional task types",
                        "Mentor junior team members"
                    ]
                })
        
        # Find potential task reallocations
        reallocations = await self._suggest_task_reallocations(current_workloads, employees)
        
        return {
            "department_id": department_id,
            "target_utilization": target_utilization,
            "current_workloads": current_workloads,
            "target_per_employee": target_per_employee,
            "recommendations": recommendations,
            "potential_reallocations": reallocations,
            "efficiency_gain": await self._calculate_rebalancing_efficiency(recommendations)
        }
    
    async def optimize_shift_coverage(
        self, 
        department_id: str,
        date_range_start: datetime,
        date_range_end: datetime
    ) -> Dict[str, Any]:
        """Optimize shift coverage based on demand patterns"""
        
        # Get historical demand patterns
        demand_query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        MATCH (e)-[:PERFORMED]->(t:Task)
        WHERE t.timestamp >= datetime($start_date) - duration('P30D')
          AND t.timestamp < datetime($start_date)
        WITH date(t.timestamp) as task_date, 
             hour(t.timestamp) as task_hour,
             count(t) as task_count
        RETURN task_date, task_hour, task_count
        ORDER BY task_date, task_hour
        """
        
        result = await self.neo4j.execute_query(
            demand_query,
            {
                "department_id": department_id,
                "start_date": date_range_start.isoformat()
            }
        )
        
        # Analyze demand patterns
        demand_patterns = self._analyze_demand_patterns(result)
        
        # Get current shift assignments
        current_shifts = await self._get_current_shift_assignments(department_id, date_range_start, date_range_end)
        
        # Generate optimization recommendations
        recommendations = []
        
        for pattern in demand_patterns:
            date = pattern["date"]
            hour = pattern["hour"]
            demand = pattern["demand"]
            current_coverage = self._get_current_coverage(current_shifts, date, hour)
            
            if demand > current_coverage * 1.2:  # Understaffed
                recommendations.append({
                    "date": date,
                    "hour": hour,
                    "issue": "UNDERSTAFFED",
                    "demand": demand,
                    "current_coverage": current_coverage,
                    "recommendation": f"Add {demand - current_coverage:.0f} staff members"
                })
            elif demand < current_coverage * 0.6:  # Overstaffed
                recommendations.append({
                    "date": date,
                    "hour": hour,
                    "issue": "OVERSTAFFED",
                    "demand": demand,
                    "current_coverage": current_coverage,
                    "recommendation": f"Can reduce staff by {current_coverage - demand:.0f} members"
                })
        
        return {
            "department_id": department_id,
            "date_range": {
                "start": date_range_start.isoformat(),
                "end": date_range_end.isoformat()
            },
            "demand_patterns": demand_patterns,
            "coverage_optimization": recommendations,
            "efficiency_improvement": await self._calculate_coverage_efficiency(recommendations)
        }
    
    async def _get_available_employees(self, department_id: Optional[str] = None) -> List[Employee]:
        """Get list of available employees"""
        
        query = """
        MATCH (e:Employee)
        WHERE e.status = 'ACTIVE'
        """
        params = {}
        
        if department_id:
            query += """
            MATCH (e)-[:EMPLOYEE_OF]->(d:Department {id: $department_id})
            """
            params["department_id"] = department_id
        
        query += "RETURN e"
        
        result = await self.neo4j.execute_query(query, params)
        return [Employee(**record["e"]) for record in result]
    
    async def _find_best_employee_for_task(
        self,
        task: StaffingTask,
        employees: List[Employee],
        performances: Dict[str, EmployeePerformance],
        current_workloads: Dict[str, float]
    ) -> Optional[Dict[str, Any]]:
        """Find best employee for a specific task"""
        
        candidates = []
        
        for emp in employees:
            # Check skill match
            emp_skills = {skill.name.lower() for skill in emp.skills}
            required_skills = {skill.lower() for skill in task.required_skills}
            
            if required_skills and not required_skills.issubset(emp_skills):
                continue
            
            # Calculate suitability score
            skill_score = len(required_skills.intersection(emp_skills)) / max(len(required_skills), 1)
            workload_score = max(0, 1 - current_workloads.get(emp.id, 0) / 40)  # 40 hours per week
            
            performance_score = 0.5  # Default
            if emp.id in performances:
                perf = performances[emp.id]
                performance_score = perf.performance_score
            
            # Priority adjustment
            priority_multiplier = self._priority_multiplier(task.priority)
            
            # Overall score
            total_score = (skill_score * 0.4 + workload_score * 0.3 + performance_score * 0.3) * priority_multiplier
            
            # Calculate completion time
            completion_time = datetime.now() + timedelta(hours=task.estimated_duration_hours)
            
            candidates.append({
                "employee_id": emp.id,
                "score": total_score,
                "confidence": min(1.0, total_score),
                "reason": f"Skill match: {skill_score:.2f}, Workload: {workload_score:.2f}, Performance: {performance_score:.2f}",
                "completion_time": completion_time
            })
        
        if not candidates:
            return None
        
        # Return best candidate
        best = max(candidates, key=lambda x: x["score"])
        return best
    
    def _priority_score(self, priority: TaskPriority) -> int:
        """Convert priority to numeric score"""
        priority_scores = {
            TaskPriority.LOW: 1,
            TaskPriority.MEDIUM: 2,
            TaskPriority.HIGH: 3,
            TaskPriority.URGENT: 4
        }
        return priority_scores.get(priority, 2)
    
    def _priority_multiplier(self, priority: TaskPriority) -> float:
        """Get priority multiplier for task assignment"""
        multipliers = {
            TaskPriority.LOW: 0.7,
            TaskPriority.MEDIUM: 1.0,
            TaskPriority.HIGH: 1.3,
            TaskPriority.URGENT: 1.6
        }
        return multipliers.get(priority, 1.0)
    
    def _get_employee_capacity(self, employee: Employee) -> float:
        """Get employee work capacity"""
        # Default 40 hours per week, adjusted by employee factors
        base_capacity = 40.0
        
        # Adjust based on employee factors (could be extended)
        if employee.status != "ACTIVE":
            return 0.0
        
        # Could consider part-time status, experience level, etc.
        return base_capacity
    
    def _calculate_stress_level(self, utilization: float, performance: Optional[EmployeePerformance] = None) -> float:
        """Calculate employee stress level based on workload and performance"""
        
        base_stress = max(0, (utilization - 0.7) * 2)  # Stress increases after 70% utilization
        
        if performance:
            # Consider performance metrics that might indicate stress
            if performance.metrics.get("ATTENDANCE", 1.0) < 0.9:
                base_stress += 0.2
            if performance.metrics.get("SATISFACTION", 1.0) < 0.6:
                base_stress += 0.3
        
        return min(1.0, base_stress)
    
    def _generate_adjustments(self, utilization: float, stress: float) -> List[str]:
        """Generate workload adjustment recommendations"""
        
        adjustments = []
        
        if utilization > 0.9:
            adjustments.append("Consider redistributing excess workload")
            adjustments.append("Offer overtime or temporary assistance")
        elif utilization < 0.5:
            adjustments.append("Increase task assignment")
            adjustments.append("Provide training or cross-deployment opportunities")
        
        if stress > 0.7:
            adjustments.append("Schedule wellness activities")
            adjustments.append("Consider temporary workload reduction")
        
        return adjustments
    
    async def _calculate_optimization_score(
        self, 
        assignments: List[TaskAssignment], 
        tasks: List[StaffingTask],
        employees: List[Employee]
    ) -> float:
        """Calculate overall optimization score"""
        
        if not assignments:
            return 0.0
        
        # Coverage score
        coverage = len(assignments) / len(tasks)
        
        # Workload balance
        workloads = {}
        for assignment in assignments:
            workloads[assignment.employee_id] = workloads.get(assignment.employee_id, 0) + 1
        
        if workloads:
            avg_workload = sum(workloads.values()) / len(workloads)
            workload_balance = 1 - (max(workloads.values()) - min(workloads.values())) / max(avg_workload, 1)
        else:
            workload_balance = 0.0
        
        # Confidence score
        avg_confidence = sum(a.confidence_score for a in assignments) / len(assignments)
        
        # Weighted score
        return (coverage * 0.4 + workload_balance * 0.3 + avg_confidence * 0.3)
    
    async def _estimate_efficiency_improvement(self, assignments: List[TaskAssignment]) -> float:
        """Estimate efficiency improvement from optimization"""
        
        if not assignments:
            return 0.0
        
        # Simplified: higher confidence assignments lead to better efficiency
        avg_confidence = sum(a.confidence_score for a in assignments) / len(assignments)
        return max(0.0, (avg_confidence - 0.5) * 2)  # Convert to percentage
    
    async def _estimate_cost_reduction(self, assignments: List[TaskAssignment]) -> float:
        """Estimate cost reduction from optimal assignments"""
        
        # Simplified calculation based on task duration and efficiency
        total_tasks = len(assignments)
        if total_tasks == 0:
            return 0.0
        
        # Assume 10% cost reduction for optimally assigned tasks
        return 0.1 * (sum(a.confidence_score for a in assignments) / total_tasks)
    
    async def _estimate_completion_improvement(
        self, 
        assignments: List[TaskAssignment], 
        tasks: List[StaffingTask]
    ) -> float:
        """Estimate completion time improvement"""
        
        # Calculate average confidence-weighted duration reduction
        if not assignments:
            return 0.0
        
        total_duration = sum(task.estimated_duration_hours for task in tasks)
        weighted_reduction = sum(
            task.estimated_duration_hours * assignment.confidence_score * 0.15  # 15% max reduction
            for task, assignment in zip(tasks, assignments)
        )
        
        return min(0.3, weighted_reduction / max(total_duration, 1))  # Cap at 30% improvement
    
    async def _get_current_workloads(self, department_id: str) -> List[Dict[str, Any]]:
        """Get current workload distribution"""
        
        query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        MATCH (e)-[:ASSIGNED]->(t:Task)
        WHERE t.status = 'IN_PROGRESS' OR t.status = 'ASSIGNED'
        RETURN 
            e.id as employee_id,
            sum(t.estimated_duration) as hours,
            count(t) as task_count
        """
        
        result = await self.neo4j.execute_query(query, {"department_id": department_id})
        return [
            {
                "employee_id": record["employee_id"],
                "hours": record.get("hours", 0) or 0,
                "task_count": record.get("task_count", 0) or 0
            }
            for record in result
        ]
    
    async def _suggest_task_reallocations(
        self, 
        current_workloads: List[Dict[str, Any]], 
        employees: List[Employee]
    ) -> List[Dict[str, Any]]:
        """Suggest task reallocations to balance workload"""
        
        # Sort employees by workload
        sorted_workloads = sorted(current_workloads, key=lambda x: x["hours"], reverse=True)
        
        reallocations = []
        
        # Get tasks from overloaded employees
        for i, workload in enumerate(sorted_workloads[:len(sorted_workloads)//2]):
            if workload["hours"] > 40:  # Over 40 hours
                # Find underutilized employees
                for potential in sorted_workloads[len(sorted_workloads)//2:]:
                    if potential["hours"] < 30:  # Under 30 hours
                        reallocations.append({
                            "from_employee": workload["employee_id"],
                            "to_employee": potential["employee_id"],
                            "suggested_hours": min(workload["hours"] - 40, 30 - potential["hours"]),
                            "reason": "Balance workload distribution"
                        })
                        break
        
        return reallocations
    
    async def _calculate_rebalancing_efficiency(self, recommendations: List[Dict[str, Any]]) -> float:
        """Calculate efficiency gain from workload rebalancing"""
        
        total_imbalance = sum(
            abs(rec.get("hours_to_redistribute", 0)) 
            for rec in recommendations 
            if rec.get("action") == "REDUCE_WORKLOAD"
        )
        
        # Estimate efficiency gain: 5% gain per hour rebalanced
        return min(0.5, total_imbalance * 0.05)  # Cap at 50% gain
    
    def _analyze_demand_patterns(self, demand_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze demand patterns from historical data"""
        
        patterns = []
        
        for record in demand_data:
            patterns.append({
                "date": record["task_date"],
                "hour": record["task_hour"],
                "demand": record.get("task_count", 0)
            })
        
        return patterns
    
    async def _get_current_shift_assignments(
        self, 
        department_id: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Get current shift assignments"""
        
        query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        MATCH (e)-[:HAS_SCHEDULE]->(s:Shift)
        WHERE s.date >= datetime($start_date) AND s.date <= datetime($end_date)
        RETURN 
            s.date as date,
            s.start_time as start_time,
            s.end_time as end_time,
            e.id as employee_id
        """
        
        result = await self.neo4j.execute_query(
            query,
            {
                "department_id": department_id,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            }
        )
        
        return [record for record in result]
    
    def _get_current_coverage(
        self, 
        shifts: List[Dict[str, Any]], 
        date: str, 
        hour: int
    ) -> float:
        """Get current staff coverage for specific date and hour"""
        
        coverage = 0
        for shift in shifts:
            if str(shift["date"]) == date:
                start_hour = int(shift["start_time"].split(":")[0])
                end_hour = int(shift["end_time"].split(":")[0])
                
                if start_hour <= hour < end_hour:
                    coverage += 1
        
        return coverage
    
    async def _calculate_coverage_efficiency(self, recommendations: List[Dict[str, Any]]) -> float:
        """Calculate efficiency improvement from coverage optimization"""
        
        if not recommendations:
            return 0.0
        
        # Count optimization opportunities
        optimizations = len(recommendations)
        
        # Estimate efficiency gain: 2% per optimization
        return min(0.4, optimizations * 0.02)  # Cap at 40% gain