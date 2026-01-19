from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from pydantic import BaseModel, Field
from enum import Enum
import asyncio
import numpy as np

from app.domain.models.employee import Employee, Department, Skill
from app.domain.services.service_registry import ServiceRegistry
from app.core.neo4j_db import Neo4jConnection
from app.application.analytics.advanced_analytics_engine import AdvancedAnalyticsEngine
from app.infrastructure.business_tools.base_business_tool import BaseBusinessTool


class ShiftType(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    EVENING = "EVENING"
    NIGHT = "NIGHT"


class SchedulingConstraint(BaseModel):
    max_hours_per_week: int = 40
    min_rest_hours: int = 11
    max_consecutive_days: int = 6
    skill_coverage_requirements: Dict[str, int] = {}
    compliance_rules: Dict[str, any] = {}


class StaffingRequirement(BaseModel):
    department_id: str
    shift_type: ShiftType
    date: datetime
    required_staff: int
    required_skills: List[str] = []
    priority: int = 1


class ScheduleAssignment(BaseModel):
    employee_id: str
    department_id: str
    shift_type: ShiftType
    start_time: datetime
    end_time: datetime
    role: str
    is_predicted: bool = False
    confidence_score: float = 1.0


class SchedulingOptimizationResult(BaseModel):
    assignments: List[ScheduleAssignment]
    coverage_score: float
    cost_efficiency: float
    staff_satisfaction_score: float
    compliance_score: float


class StaffSchedulingService(BaseBusinessTool):
    """AI-powered staff scheduling and optimization service"""
    
    def __init__(self, neo4j_conn: Neo4jConnection, analytics_engine: AdvancedAnalyticsEngine):
        super().__init__("StaffSchedulingService")
        self.neo4j = neo4j_conn
        self.analytics = analytics_engine
        self.constraints = SchedulingConstraint()
        
    async def predict_staffing_needs(
        self, 
        department_id: str, 
        start_date: datetime, 
        days_ahead: int = 7
    ) -> List[StaffingRequirement]:
        """Predict staffing requirements using historical data and ML models"""
        
        # Get historical occupancy and staffing data
        query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        MATCH (e)-[:PERFORMED]->(t:Task)
        WHERE t.timestamp >= datetime($start_date) - duration('P90D')
          AND t.timestamp < $start_date
        RETURN 
            date(t.timestamp) as date,
            count(t) as task_count,
            collect(DISTINCT t.required_skill) as required_skills
        ORDER BY date
        """
        
        historical_data = await self.neo4j.execute_query(
            query, 
            {"department_id": department_id, "start_date": start_date.isoformat()}
        )
        
        # Use analytics engine to predict future needs
        predicted_needs = await self.analytics.predict_staffing_demand(
            historical_data, days_ahead
        )
        
        requirements = []
        for i, prediction in enumerate(predicted_needs):
            for shift_type in ShiftType:
                req = StaffingRequirement(
                    department_id=department_id,
                    shift_type=shift_type,
                    date=start_date + timedelta(days=i),
                    required_staff=prediction.get(f"{shift_type}_staff", 1),
                    required_skills=prediction.get(f"{shift_type}_skills", []),
                    priority=prediction.get("priority", 1)
                )
                requirements.append(req)
        
        return requirements
    
    async def find_optimal_assignments(
        self, 
        requirements: List[StaffingRequirement],
        available_employees: List[Employee]
    ) -> SchedulingOptimizationResult:
        """Optimize staff assignments using genetic algorithm"""
        
        # Initialize population
        population_size = 50
        generations = 100
        mutation_rate = 0.1
        
        best_solution = None
        best_fitness = 0
        
        for generation in range(generations):
            # Generate potential assignments
            solutions = []
            for _ in range(population_size):
                assignments = self._generate_random_assignments(requirements, available_employees)
                fitness = await self._evaluate_fitness(assignments, requirements, available_employees)
                solutions.append((assignments, fitness))
            
            # Sort by fitness
            solutions.sort(key=lambda x: x[1], reverse=True)
            
            # Track best solution
            if solutions[0][1] > best_fitness:
                best_fitness = solutions[0][1]
                best_solution = solutions[0][0]
            
            # Selection and crossover (simplified for this implementation)
            next_generation = []
            for i in range(population_size // 2):
                parent1, parent2 = solutions[i][0], solutions[i+1][0] if i+1 < len(solutions) else solutions[0][0]
                child1, child2 = self._crossover(parent1, parent2)
                
                # Mutation
                if np.random.random() < mutation_rate:
                    child1 = self._mutate(child1, available_employees)
                if np.random.random() < mutation_rate:
                    child2 = self._mutate(child2, available_employees)
                
                next_generation.extend([child1, child2])
        
        # Calculate final metrics
        coverage_score = await self._calculate_coverage_score(best_solution, requirements)
        cost_efficiency = await self._calculate_cost_efficiency(best_solution, available_employees)
        staff_satisfaction = await self._calculate_staff_satisfaction(best_solution, available_employees)
        compliance_score = await self._calculate_compliance_score(best_solution, available_employees)
        
        return SchedulingOptimizationResult(
            assignments=best_solution,
            coverage_score=coverage_score,
            cost_efficiency=cost_efficiency,
            staff_satisfaction_score=staff_satisfaction,
            compliance_score=compliance_score
        )
    
    def _generate_random_assignments(
        self, 
        requirements: List[StaffingRequirement],
        available_employees: List[Employee]
    ) -> List[ScheduleAssignment]:
        """Generate random valid assignments"""
        assignments = []
        employee_workload = {emp.id: [] for emp in available_employees}
        
        for req in requirements:
            # Find eligible employees
            eligible_employees = [
                emp for emp in available_employees
                if self._is_employee_eligible(emp, req, employee_workload[emp.id])
            ]
            
            # Assign required number of staff
            for _ in range(min(req.required_staff, len(eligible_employees))):
                if eligible_employees:
                    emp = eligible_employees.pop(0)
                    assignment = ScheduleAssignment(
                        employee_id=emp.id,
                        department_id=req.department_id,
                        shift_type=req.shift_type,
                        start_time=self._get_shift_start_time(req.date, req.shift_type),
                        end_time=self._get_shift_end_time(req.date, req.shift_type),
                        role=self._assign_role(emp, req.required_skills),
                        is_predicted=True,
                        confidence_score=0.8
                    )
                    assignments.append(assignment)
                    employee_workload[emp.id].append(assignment)
        
        return assignments
    
    def _is_employee_eligible(
        self, 
        employee: Employee, 
        requirement: StaffingRequirement,
        current_assignments: List[ScheduleAssignment]
    ) -> bool:
        """Check if employee is eligible for assignment"""
        
        # Check skills match
        employee_skills = {skill.name for skill in employee.skills}
        required_skills = set(requirement.required_skills)
        if required_skills and not required_skills.issubset(employee_skills):
            return False
        
        # Check workload constraints
        weekly_hours = sum(
            (assign.end_time - assign.start_time).total_seconds() / 3600
            for assign in current_assignments
            if assign.start_time >= datetime.now() - timedelta(days=7)
        )
        
        if weekly_hours + 8 > self.constraints.max_hours_per_week:
            return False
        
        # Check rest hours
        for assign in current_assignments:
            if abs((assign.start_time - self._get_shift_start_time(requirement.date, requirement.shift_type)).total_seconds() / 3600) < self.constraints.min_rest_hours:
                return False
        
        return True
    
    async def _evaluate_fitness(
        self, 
        assignments: List[ScheduleAssignment],
        requirements: List[StaffingRequirement],
        available_employees: List[Employee]
    ) -> float:
        """Evaluate fitness of a solution"""
        coverage = await self._calculate_coverage_score(assignments, requirements)
        efficiency = await self._calculate_cost_efficiency(assignments, available_employees)
        satisfaction = await self._calculate_staff_satisfaction(assignments, available_employees)
        compliance = await self._calculate_compliance_score(assignments, available_employees)
        
        # Weighted fitness function
        return (coverage * 0.4 + efficiency * 0.3 + satisfaction * 0.2 + compliance * 0.1)
    
    def _crossover(
        self, 
        parent1: List[ScheduleAssignment], 
        parent2: List[ScheduleAssignment]
    ) -> Tuple[List[ScheduleAssignment], List[ScheduleAssignment]]:
        """Crossover two parent solutions"""
        # Simple crossover: mix assignments from both parents
        cutoff = len(parent1) // 2
        child1 = parent1[:cutoff] + parent2[cutoff:]
        child2 = parent2[:cutoff] + parent1[cutoff:]
        return child1, child2
    
    def _mutate(
        self, 
        assignments: List[ScheduleAssignment], 
        available_employees: List[Employee]
    ) -> List[ScheduleAssignment]:
        """Mutate assignments"""
        if assignments:
            # Randomly change one assignment
            idx = np.random.randint(0, len(assignments))
            emp = np.random.choice(available_employees)
            assignments[idx].employee_id = emp.id
        return assignments
    
    async def _calculate_coverage_score(
        self, 
        assignments: List[ScheduleAssignment], 
        requirements: List[StaffingRequirement]
    ) -> float:
        """Calculate how well requirements are covered"""
        covered = 0
        for req in requirements:
            assigned_count = sum(
                1 for assign in assignments
                if assign.department_id == req.department_id
                and assign.shift_type == req.shift_type
                and assign.start_time.date() == req.date.date()
            )
            if assigned_count >= req.required_staff:
                covered += 1
        
        return covered / len(requirements) if requirements else 0
    
    async def _calculate_cost_efficiency(
        self, 
        assignments: List[ScheduleAssignment], 
        available_employees: List[Employee]
    ) -> float:
        """Calculate cost efficiency of assignments"""
        total_cost = 0
        emp_dict = {emp.id: emp for emp in available_employees}
        
        for assign in assignments:
            emp = emp_dict.get(assign.employee_id)
            if emp:
                hours = (assign.end_time - assign.start_time).total_seconds() / 3600
                total_cost += emp.hourly_rate * hours
        
        # Normalize (lower cost is better)
        return max(0, 1 - (total_cost / (len(assignments) * 100))) if assignments else 1
    
    async def _calculate_staff_satisfaction(
        self, 
        assignments: List[ScheduleAssignment], 
        available_employees: List[Employee]
    ) -> float:
        """Calculate staff satisfaction based on preferences"""
        satisfaction_scores = []
        emp_assignments = {}
        
        for assign in assignments:
            if assign.employee_id not in emp_assignments:
                emp_assignments[assign.employee_id] = []
            emp_assignments[assign.employee_id].append(assign)
        
        for emp_id, emp_assigns in emp_assignments.items():
            emp = next((e for e in available_employees if e.id == emp_id), None)
            if emp:
                # Calculate satisfaction based on shift preferences and workload
                score = 0.8  # Base satisfaction
                if len(emp_assigns) > 5:  # Too many shifts
                    score -= 0.2
                satisfaction_scores.append(score)
        
        return np.mean(satisfaction_scores) if satisfaction_scores else 1
    
    async def _calculate_compliance_score(
        self, 
        assignments: List[ScheduleAssignment], 
        available_employees: List[Employee]
    ) -> float:
        """Calculate compliance with labor laws and rules"""
        violations = 0
        emp_assignments = {}
        
        for assign in assignments:
            if assign.employee_id not in emp_assignments:
                emp_assignments[assign.employee_id] = []
            emp_assignments[assign.employee_id].append(assign)
        
        for emp_id, emp_assigns in emp_assignments.items():
            # Check consecutive days
            dates = sorted(set(assign.start_time.date() for assign in emp_assigns))
            consecutive_days = 1
            for i in range(1, len(dates)):
                if (dates[i] - dates[i-1]).days == 1:
                    consecutive_days += 1
                else:
                    consecutive_days = 1
                
                if consecutive_days > self.constraints.max_consecutive_days:
                    violations += 1
        
        return max(0, 1 - (violations / len(assignments))) if assignments else 1
    
    def _get_shift_start_time(self, date: datetime, shift_type: ShiftType) -> datetime:
        """Get shift start time"""
        base_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
        if shift_type == ShiftType.MORNING:
            return base_date.replace(hour=6)
        elif shift_type == ShiftType.AFTERNOON:
            return base_date.replace(hour=14)
        elif shift_type == ShiftType.EVENING:
            return base_date.replace(hour=22)
        else:  # NIGHT
            return base_date.replace(hour=22)  # Overnight shifts
    
    def _get_shift_end_time(self, date: datetime, shift_type: ShiftType) -> datetime:
        """Get shift end time"""
        start = self._get_shift_start_time(date, shift_type)
        if shift_type == ShiftType.NIGHT:
            return start + timedelta(hours=8)  # Overnight 8-hour shift
        return start + timedelta(hours=8)  # Standard 8-hour shifts
    
    def _assign_role(self, employee: Employee, required_skills: List[str]) -> str:
        """Assign role based on employee skills and requirements"""
        if not required_skills:
            return employee.position or "Staff"
        
        # Find best matching skill
        emp_skills = {skill.name.lower(): skill.name for skill in employee.skills}
        for required in required_skills:
            if required.lower() in emp_skills:
                return emp_skills[required.lower()]
        
        return employee.position or "Staff"
    
    async def optimize_schedule(
        self, 
        department_id: str, 
        start_date: datetime, 
        days_ahead: int = 7
    ) -> SchedulingOptimizationResult:
        """Main method to optimize schedule for a department"""
        
        # Step 1: Predict staffing needs
        requirements = await self.predict_staffing_needs(department_id, start_date, days_ahead)
        
        # Step 2: Get available employees
        query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        WHERE e.status = 'ACTIVE'
        RETURN e
        """
        
        result = await self.neo4j.execute_query(query, {"department_id": department_id})
        available_employees = [Employee(**record["e"]) for record in result]
        
        # Step 3: Find optimal assignments
        return await self.find_optimal_assignments(requirements, available_employees)
    
    async def get_staff_performance_analytics(self, department_id: str, days: int = 30) -> Dict:
        """Get comprehensive staff performance analytics"""
        
        query = """
        MATCH (d:Department {id: $department_id})-[:HAS_EMPLOYEE]->(e:Employee)
        MATCH (e)-[:PERFORMED]->(t:Task)
        WHERE t.timestamp >= datetime() - duration('P%dD')
        RETURN 
            e.id as employee_id,
            e.name as employee_name,
            e.position as position,
            count(t) as total_tasks,
            avg(t.completion_time) as avg_completion_time,
            avg(t.quality_score) as avg_quality_score,
            sum(t.hours_worked) as total_hours,
            collect(DISTINCT t.type) as task_types
        """ % days
        
        result = await self.neo4j.execute_query(query, {"department_id": department_id})
        
        analytics = {
            "department_id": department_id,
            "period_days": days,
            "total_employees": len(result),
            "employees": [],
            "department_metrics": {
                "total_tasks": sum(record["total_tasks"] for record in result),
                "avg_completion_time": np.mean([record["avg_completion_time"] for record in result if record["avg_completion_time"]]),
                "avg_quality_score": np.mean([record["avg_quality_score"] for record in result if record["avg_quality_score"]]),
                "total_hours_worked": sum(record["total_hours"] for record in result)
            }
        }
        
        for record in result:
            employee_metrics = {
                "employee_id": record["employee_id"],
                "employee_name": record["employee_name"],
                "position": record["position"],
                "productivity_score": record["total_tasks"] / max(record["total_hours"], 1),
                "quality_score": record["avg_quality_score"] or 0,
                "efficiency_score": 1 / (record["avg_completion_time"] or 1),
                "task_diversity": len(record["task_types"]),
                "total_tasks": record["total_tasks"],
                "total_hours": record["total_hours"]
            }
            analytics["employees"].append(employee_metrics)
        
        return analytics