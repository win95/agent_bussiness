"""
Multi-Agent Coordination Framework for Hotel AI Virtualization
Advanced coordination system for virtual agent collaboration and task distribution
"""

import asyncio
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict, deque
import heapq

from .virtual_data_architecture import (
    VirtualAgent, AgentDepartment, VirtualizationConfig, 
    AgentBehaviorEngine, SimulationComplexity
)

logger = logging.getLogger(__name__)

class CoordinationStrategy(Enum):
    """Agent coordination strategies"""
    LOAD_BALANCING = "load_balancing"          # Distribute based on workload
    SKILL_MATCHING = "skill_matching"          # Match tasks to agent skills
    AVAILABILITY_BASED = "availability_based"  # Prioritize available agents
    EXPERIENCE_WEIGHTED = "experience_weighted"  # Weight by experience
    HYBRID = "hybrid"                          # Combination of strategies

class TaskPriority(Enum):
    """Task priority levels"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4
    EMERGENCY = 5

class CoordinationEventType(Enum):
    """Coordination event types"""
    TASK_ASSIGNED = "task_assigned"
    TASK_COMPLETED = "task_completed"
    AGENT_BUSY = "agent_busy"
    AGENT_AVAILABLE = "agent_available"
    COORDINATION_REQUEST = "coordination_request"
    CONFLICT_DETECTED = "conflict_detected"
    CONFLICT_RESOLVED = "conflict_resolved"
    EMERGENCY_SITUATION = "emergency_situation"

@dataclass
class CoordinationTask:
    """Task for agent coordination"""
    id: str
    type: str
    priority: TaskPriority
    department: AgentDepartment
    required_skills: List[str] = field(default_factory=list)
    estimated_duration: timedelta = field(default_factory=lambda: timedelta(minutes=30))
    dependencies: List[str] = field(default_factory=list)  # Task IDs this depends on
    assignee: Optional[str] = None  # Agent ID
    status: str = "pending"  # pending, assigned, in_progress, completed, failed
    created_at: datetime = field(default_factory=datetime.now)
    assigned_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    coordination_requirements: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class CoordinationEvent:
    """Event in the coordination system"""
    id: str
    type: CoordinationEventType
    timestamp: datetime = field(default_factory=datetime.now)
    source_agent: Optional[str] = None
    target_agents: List[str] = field(default_factory=list)
    task_id: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AgentWorkload:
    """Agent workload tracking"""
    agent_id: str
    current_tasks: List[str] = field(default_factory=list)
    total_capacity: float = 1.0  # Maximum concurrent workload
    current_load: float = 0.0
    efficiency_factor: float = 1.0  # Individual efficiency modifier
    skill_levels: Dict[str, float] = field(default_factory=dict)
    coordination_score: float = 0.8
    last_activity: datetime = field(default_factory=datetime.now)

class ConflictResolution:
    """Conflict resolution strategies for agent coordination"""
    
    @staticmethod
    async def resolve_resource_conflict(agents: List[str], resource: str, 
                                       coordination_manager: 'CoordinationManager') -> str:
        """Resolve conflicts over shared resources"""
        resolution_strategies = [
            CoordinationManager._priority_based_resolution,
            CoordinationManager._workload_based_resolution,
            CoordinationManager._skill_based_resolution,
            CoordinationManager._random_resolution
        ]
        
        # Apply resolution strategy based on current system load
        strategy = random.choice(resolution_strategies)
        return await strategy(agents, resource, coordination_manager)
    
    @staticmethod
    async def resolve_task_conflict(task1: CoordinationTask, task2: CoordinationTask,
                                   agent: VirtualAgent) -> CoordinationTask:
        """Resolve conflicts between competing tasks for an agent"""
        
        # Priority-based resolution
        if task1.priority.value > task2.priority.value:
            return task1
        elif task2.priority.value > task1.priority.value:
            return task2
        
        # Skill match resolution
        task1_skill_match = CoordinationManager._calculate_skill_match(agent, task1.required_skills)
        task2_skill_match = CoordinationManager._calculate_skill_match(agent, task2.required_skills)
        
        if task1_skill_match > task2_skill_match:
            return task1
        elif task2_skill_match > task1_skill_match:
            return task2
        
        # Duration-based resolution (shorter task first)
        if task1.estimated_duration < task2.estimated_duration:
            return task1
        else:
            return task2

class CoordinationManager:
    """Main coordination manager for multi-agent system"""
    
    def __init__(self, config: VirtualizationConfig):
        self.config = config
        self.agents: Dict[str, VirtualAgent] = {}
        self.agent_workloads: Dict[str, AgentWorkload] = {}
        self.tasks: Dict[str, CoordinationTask] = {}
        self.task_queue: List[Tuple[int, str]] = []  # (priority, task_id) heap
        self.coordination_events: List[CoordinationEvent] = []
        self.active_coordinations: Dict[str, List[str]] = defaultdict(list)
        self.performance_metrics: Dict[str, Any] = defaultdict(list)
        
        # Coordination strategies
        self.coordination_strategy = CoordinationStrategy.HYBRID
        self.conflict_resolver = ConflictResolution()
        
        # Performance tracking
        self.coordination_history: deque = deque(maxlen=1000)
        self.load_balancing_efficiency: deque = deque(maxlen=100)
        
    async def register_agent(self, agent: VirtualAgent):
        """Register an agent in the coordination system"""
        self.agents[agent.id] = agent
        self.agent_workloads[agent.id] = AgentWorkload(
            agent_id=agent.id,
            total_capacity=agent.efficiency,
            current_load=0.0,
            efficiency_factor=agent.efficiency,
            skill_levels=self._generate_skill_levels(agent),
            coordination_score=agent.coordination_score
        )
        
        # Emit agent registration event
        await self._emit_event(CoordinationEvent(
            id=f"agent_registered_{agent.id}_{int(time.time())}",
            type=CoordinationEventType.AGENT_AVAILABLE,
            source_agent=agent.id,
            data={"department": agent.department.value}
        ))
        
        logger.info(f"Agent {agent.name} ({agent.id}) registered in coordination system")
    
    async def create_coordination_task(self, task_config: Dict[str, Any]) -> CoordinationTask:
        """Create and queue a coordination task"""
        task = CoordinationTask(
            id=task_config["id"],
            type=task_config["type"],
            priority=TaskPriority(task_config.get("priority", TaskPriority.MEDIUM.value)),
            department=AgentDepartment(task_config["department"]),
            required_skills=task_config.get("required_skills", []),
            estimated_duration=timedelta(minutes=task_config.get("duration_minutes", 30)),
            dependencies=task_config.get("dependencies", []),
            coordination_requirements=task_config.get("coordination_requirements", []),
            metadata=task_config.get("metadata", {})
        )
        
        self.tasks[task.id] = task
        
        # Add to priority queue
        heapq.heappush(self.task_queue, (-task.priority.value, task.id))
        
        logger.info(f"Created coordination task {task.id} with priority {task.priority.name}")
        return task
    
    async def assign_task(self, task_id: str, agent_id: Optional[str] = None) -> bool:
        """Assign a task to an agent"""
        if task_id not in self.tasks:
            logger.error(f"Task {task_id} not found")
            return False
        
        task = self.tasks[task_id]
        
        # Check dependencies
        if not await self._check_task_dependencies(task):
            logger.warning(f"Task {task_id} dependencies not satisfied")
            return False
        
        # Find best agent if not specified
        if agent_id is None:
            agent_id = await self._find_best_agent(task)
        
        if agent_id is None:
            logger.warning(f"No suitable agent found for task {task_id}")
            return False
        
        # Check agent availability
        if not await self._check_agent_availability(agent_id, task):
            logger.warning(f"Agent {agent_id} not available for task {task_id}")
            return False
        
        # Assign task
        task.assignee = agent_id
        task.assigned_at = datetime.now()
        task.status = "assigned"
        
        # Update agent workload
        workload = self.agent_workloads[agent_id]
        workload.current_tasks.append(task_id)
        workload.current_load += task.estimated_duration.total_seconds() / 3600.0  # Convert to hours
        workload.last_activity = datetime.now()
        
        # Update agent status
        if agent_id in self.agents:
            self.agents[agent_id].current_task = task_id
            self.agents[agent_id].status = "busy"
        
        # Handle coordination requirements
        if task.coordination_requirements:
            await self._setup_task_coordination(task)
        
        # Emit assignment event
        await self._emit_event(CoordinationEvent(
            id=f"task_assigned_{task_id}_{int(time.time())}",
            type=CoordinationEventType.TASK_ASSIGNED,
            source_agent=agent_id,
            task_id=task_id,
            data={
                "task_type": task.type,
                "priority": task.priority.name,
                "estimated_duration": task.estimated_duration.total_seconds()
            }
        ))
        
        logger.info(f"Task {task_id} assigned to agent {agent_id}")
        return True
    
    async def complete_task(self, task_id: str, success: bool = True, 
                           performance_data: Optional[Dict[str, Any]] = None) -> bool:
        """Mark a task as completed and update agent status"""
        if task_id not in self.tasks:
            logger.error(f"Task {task_id} not found")
            return False
        
        task = self.tasks[task_id]
        task.status = "completed" if success else "failed"
        task.completed_at = datetime.now()
        
        # Update agent workload and status
        if task.assignee and task.assignee in self.agent_workloads:
            workload = self.agent_workloads[task.assignee]
            if task_id in workload.current_tasks:
                workload.current_tasks.remove(task_id)
                workload.current_load = max(0, workload.current_load - task.estimated_duration.total_seconds() / 3600.0)
            
            # Update agent status if no more tasks
            agent = self.agents.get(task.assignee)
            if agent and not workload.current_tasks:
                agent.status = "available"
                agent.current_task = None
        
        # Clean up coordination
        if task.coordination_requirements:
            await self._cleanup_task_coordination(task)
        
        # Record performance metrics
        if performance_data:
            await self._record_performance_metrics(task_id, performance_data)
        
        # Calculate efficiency
        actual_duration = task.completed_at - task.started_at if task.started_at else task.estimated_duration
        efficiency = min(1.0, task.estimated_duration.total_seconds() / actual_duration.total_seconds())
        
        # Update performance tracking
        self.performance_metrics["task_completion"].append({
            "task_id": task_id,
            "efficiency": efficiency,
            "success": success,
            "completion_time": actual_duration.total_seconds()
        })
        
        # Emit completion event
        await self._emit_event(CoordinationEvent(
            id=f"task_completed_{task_id}_{int(time.time())}",
            type=CoordinationEventType.TASK_COMPLETED,
            source_agent=task.assignee,
            task_id=task_id,
            data={
                "success": success,
                "efficiency": efficiency,
                "duration": actual_duration.total_seconds()
            }
        ))
        
        logger.info(f"Task {task_id} completed by agent {task.assignee} with efficiency {efficiency:.2f}")
        return True
    
    async def coordinate_agents(self, coordination_type: str, participants: List[str], 
                              context: Dict[str, Any]) -> Dict[str, Any]:
        """Coordinate multiple agents for complex tasks"""
        coordination_id = f"coord_{coordination_type}_{int(time.time())}"
        
        # Create coordination session
        self.active_coordinations[coordination_id] = participants
        
        # Generate coordination plan
        coordination_plan = await self._generate_coordination_plan(
            coordination_type, participants, context
        )
        
        # Execute coordination
        results = await self._execute_coordination_plan(
            coordination_id, coordination_plan, participants
        )
        
        return results
    
    async def get_coordination_metrics(self) -> Dict[str, Any]:
        """Get comprehensive coordination performance metrics"""
        if not self.performance_metrics["task_completion"]:
            return {"message": "No completed tasks yet"}
        
        completion_data = self.performance_metrics["task_completion"]
        
        # Calculate averages
        avg_efficiency = sum(task["efficiency"] for task in completion_data) / len(completion_data)
        success_rate = sum(1 for task in completion_data if task["success"]) / len(completion_data)
        avg_completion_time = sum(task["completion_time"] for task in completion_data) / len(completion_data)
        
        # Calculate load distribution
        workload_distribution = {}
        for agent_id, workload in self.agent_workloads.items():
            workload_distribution[agent_id] = {
                "current_load": workload.current_load,
                "capacity_utilization": workload.current_load / workload.total_capacity,
                "active_tasks": len(workload.current_tasks)
            }
        
        # Calculate coordination efficiency
        coordination_efficiency = await self._calculate_coordination_efficiency()
        
        return {
            "task_metrics": {
                "total_completed": len(completion_data),
                "average_efficiency": avg_efficiency,
                "success_rate": success_rate,
                "average_completion_time": avg_completion_time
            },
            "workload_distribution": workload_distribution,
            "coordination_efficiency": coordination_efficiency,
            "active_coordinations": len(self.active_coordinations),
            "pending_tasks": len([t for t in self.tasks.values() if t.status == "pending"]),
            "agents_available": len([a for a in self.agents.values() if a.status == "available"])
        }
    
    async def _find_best_agent(self, task: CoordinationTask) -> Optional[str]:
        """Find the best agent for a task based on coordination strategy"""
        available_agents = [
            agent_id for agent_id, agent in self.agents.items()
            if agent.department == task.department and agent.status == "available"
        ]
        
        if not available_agents:
            return None
        
        if self.coordination_strategy == CoordinationStrategy.LOAD_BALANCING:
            return await self._find_agent_by_load_balancing(available_agents, task)
        elif self.coordination_strategy == CoordinationStrategy.SKILL_MATCHING:
            return await self._find_agent_by_skill_matching(available_agents, task)
        elif self.coordination_strategy == CoordinationStrategy.AVAILABILITY_BASED:
            return available_agents[0]  # First available
        elif self.coordination_strategy == CoordinationStrategy.EXPERIENCE_WEIGHTED:
            return await self._find_agent_by_experience(available_agents, task)
        else:  # HYBRID
            return await self._find_agent_hybrid(available_agents, task)
    
    async def _find_agent_by_load_balancing(self, agents: List[str], task: CoordinationTask) -> str:
        """Find agent with lowest current workload"""
        min_load = float('inf')
        best_agent = agents[0]
        
        for agent_id in agents:
            workload = self.agent_workloads[agent_id]
            if workload.current_load < min_load:
                min_load = workload.current_load
                best_agent = agent_id
        
        return best_agent
    
    async def _find_agent_by_skill_matching(self, agents: List[str], task: CoordinationTask) -> str:
        """Find agent with best skill match for task"""
        best_score = 0
        best_agent = agents[0]
        
        for agent_id in agents:
            agent = self.agents[agent_id]
            score = self._calculate_skill_match(agent, task.required_skills)
            if score > best_score:
                best_score = score
                best_agent = agent_id
        
        return best_agent
    
    async def _find_agent_by_experience(self, agents: List[str], task: CoordinationTask) -> str:
        """Find agent with highest experience/skill level"""
        best_score = 0
        best_agent = agents[0]
        
        for agent_id in agents:
            agent = self.agents[agent_id]
            score = agent.skill_level * agent.efficiency
            if score > best_score:
                best_score = score
                best_agent = agent_id
        
        return best_agent
    
    async def _find_agent_hybrid(self, agents: List[str], task: CoordinationTask) -> str:
        """Find agent using hybrid scoring (combination of factors)"""
        best_score = 0
        best_agent = agents[0]
        
        for agent_id in agents:
            agent = self.agents[agent_id]
            workload = self.agent_workloads[agent_id]
            
            # Calculate hybrid score
            skill_score = self._calculate_skill_match(agent, task.required_skills)
            availability_score = 1.0 - (workload.current_load / workload.total_capacity)
            experience_score = agent.skill_level * agent.efficiency
            coordination_score = agent.coordination_score
            
            # Weighted combination
            hybrid_score = (
                skill_score * 0.3 +
                availability_score * 0.25 +
                experience_score * 0.25 +
                coordination_score * 0.2
            )
            
            if hybrid_score > best_score:
                best_score = hybrid_score
                best_agent = agent_id
        
        return best_agent
    
    @staticmethod
    def _calculate_skill_match(agent: VirtualAgent, required_skills: List[str]) -> float:
        """Calculate how well agent skills match task requirements"""
        if not required_skills:
            return agent.skill_level
        
        # This is a simplified calculation - in practice, you'd have detailed skill mappings
        skill_match = agent.skill_level * 0.7  # Base skill level contribution
        
        # Add bonus for department relevance
        department_bonus = 0.3 if agent.department.value in required_skills else 0.0
        
        return min(1.0, skill_match + department_bonus)
    
    async def _check_task_dependencies(self, task: CoordinationTask) -> bool:
        """Check if all task dependencies are satisfied"""
        for dep_id in task.dependencies:
            if dep_id not in self.tasks:
                logger.error(f"Dependency task {dep_id} not found for task {task.id}")
                return False
            
            dep_task = self.tasks[dep_id]
            if dep_task.status != "completed":
                return False
        
        return True
    
    async def _check_agent_availability(self, agent_id: str, task: CoordinationTask) -> bool:
        """Check if agent has capacity for the task"""
        workload = self.agent_workloads[agent_id]
        task_duration_hours = task.estimated_duration.total_seconds() / 3600.0
        
        return (workload.current_load + task_duration_hours) <= workload.total_capacity
    
    async def _setup_task_coordination(self, task: CoordinationTask):
        """Setup coordination requirements for a task"""
        for requirement in task.coordination_requirements:
            coordination_id = f"task_coord_{task.id}_{requirement}_{int(time.time())}"
            
            # Find agents that can participate in coordination
            participating_agents = []
            for agent_id, agent in self.agents.items():
                if requirement in agent.current_task or agent.department.value == requirement:
                    participating_agents.append(agent_id)
            
            self.active_coordinations[coordination_id] = participating_agents
    
    async def _cleanup_task_coordination(self, task: CoordinationTask):
        """Clean up coordination after task completion"""
        # Remove coordination entries related to this task
        to_remove = []
        for coord_id, participants in self.active_coordinations.items():
            if task.id in str(participants):
                to_remove.append(coord_id)
        
        for coord_id in to_remove:
            del self.active_coordinations[coord_id]
    
    async def _generate_coordination_plan(self, coordination_type: str, participants: List[str], 
                                        context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate coordination plan for multiple agents"""
        
        if coordination_type == "emergency_response":
            return {
                "type": "emergency_response",
                "strategy": "parallel_execution",
                "participants": participants,
                "sequence": [{"action": "assess", "participants": participants[:1]},
                           {"action": "respond", "participants": participants,
                            "coordination_level": "high"}]
            }
        elif coordination_type == "peak_demand":
            return {
                "type": "peak_demand",
                "strategy": "load_balancing",
                "participants": participants,
                "sequence": [{"action": "prioritize", "participants": participants},
                           {"action": "distribute", "participants": participants}]
            }
        else:
            return {
                "type": coordination_type,
                "strategy": "collaborative",
                "participants": participants,
                "sequence": [{"action": "coordinate", "participants": participants}]
            }
    
    async def _execute_coordination_plan(self, coordination_id: str, plan: Dict[str, Any], 
                                       participants: List[str]) -> Dict[str, Any]:
        """Execute coordination plan"""
        results = {
            "coordination_id": coordination_id,
            "success": True,
            "participant_count": len(participants),
            "execution_time": 0,
            "details": []
        }
        
        start_time = time.time()
        
        try:
            for step in plan.get("sequence", []):
                step_result = await self._execute_coordination_step(step, participants)
                results["details"].append(step_result)
                
                if not step_result.get("success", True):
                    results["success"] = False
                    break
        except Exception as e:
            logger.error(f"Coordination execution failed: {e}")
            results["success"] = False
            results["error"] = str(e)
        
        results["execution_time"] = time.time() - start_time
        
        # Clean up coordination
        if coordination_id in self.active_coordinations:
            del self.active_coordinations[coordination_id]
        
        return results
    
    async def _execute_coordination_step(self, step: Dict[str, Any], participants: List[str]) -> Dict[str, Any]:
        """Execute a single coordination step"""
        action = step.get("action", "coordinate")
        
        if action == "assess":
            return {"action": "assess", "success": True, "assessment": "emergency_detected"}
        elif action == "respond":
            return {"action": "respond", "success": True, "response_time": random.uniform(30, 120)}
        elif action == "prioritize":
            return {"action": "prioritize", "success": True, "priorities_set": True}
        elif action == "distribute":
            return {"action": "distribute", "success": True, "load_distributed": True}
        else:
            return {"action": action, "success": True}
    
    async def _emit_event(self, event: CoordinationEvent):
        """Emit a coordination event"""
        self.coordination_events.append(event)
        self.coordination_history.append(event)
    
    async def _record_performance_metrics(self, task_id: str, performance_data: Dict[str, Any]):
        """Record performance metrics for a completed task"""
        self.performance_metrics[task_id] = performance_data
    
    async def _calculate_coordination_efficiency(self) -> float:
        """Calculate overall coordination efficiency"""
        if not self.coordination_history:
            return 0.0
        
        # Calculate efficiency based on successful coordinations and response times
        successful_events = len([e for e in self.coordination_events if e.type in [
            CoordinationEventType.TASK_COMPLETED, CoordinationEventType.CONFLICT_RESOLVED
        ]])
        
        total_events = len(self.coordination_events)
        
        if total_events == 0:
            return 0.0
        
        base_efficiency = successful_events / total_events
        
        # Factor in load balancing efficiency
        workload_variance = 0.0
        if len(self.agent_workloads) > 1:
            workloads = [w.current_load for w in self.agent_workloads.values()]
            avg_workload = sum(workloads) / len(workloads)
            workload_variance = sum((w - avg_workload) ** 2 for w in workloads) / len(workloads)
        
        # Normalize variance to efficiency score (lower variance = higher efficiency)
        load_efficiency = max(0.0, 1.0 - workload_variance)
        
        return (base_efficiency + load_efficiency) / 2.0
    
    def _generate_skill_levels(self, agent: VirtualAgent) -> Dict[str, float]:
        """Generate detailed skill levels for an agent"""
        base_skills = {
            "communication": agent.skill_level * random.uniform(0.8, 1.0),
            "problem_solving": agent.skill_level * random.uniform(0.7, 1.0),
            "teamwork": agent.coordination_score * random.uniform(0.8, 1.0),
            "efficiency": agent.efficiency * random.uniform(0.9, 1.0)
        }
        
        # Add department-specific skills
        if agent.department == AgentDepartment.FRONT_OFFICE:
            base_skills.update({
                "customer_service": agent.skill_level * random.uniform(0.8, 1.0),
                "multitasking": agent.skill_level * random.uniform(0.7, 0.9),
                "upselling": agent.skill_level * random.uniform(0.5, 0.8)
            })
        elif agent.department == AgentDepartment.HOUSEKEEPING:
            base_skills.update({
                "attention_to_detail": agent.skill_level * random.uniform(0.8, 1.0),
                "speed": agent.efficiency * random.uniform(0.7, 1.0),
                "quality_standards": agent.skill_level * random.uniform(0.9, 1.0)
            })
        elif agent.department == AgentDepartment.FOOD_BEVERAGE:
            base_skills.update({
                "service_quality": agent.skill_level * random.uniform(0.8, 1.0),
                "coordination": agent.coordination_score * random.uniform(0.8, 1.0),
                "adaptability": agent.skill_level * random.uniform(0.7, 0.9)
            })
        
        return base_skills

# Priority-based resolution strategy
async def _priority_based_resolution(agents: List[str], resource: str, 
                                   coordination_manager: CoordinationManager) -> str:
    """Resolve conflict based on agent priority/experience"""
    best_agent = agents[0]
    best_score = 0
    
    for agent_id in agents:
        agent = coordination_manager.agents.get(agent_id)
        if agent:
            score = agent.skill_level * agent.efficiency
            if score > best_score:
                best_score = score
                best_agent = agent_id
    
    return best_agent

# Workload-based resolution strategy
async def _workload_based_resolution(agents: List[str], resource: str,
                                   coordination_manager: CoordinationManager) -> str:
    """Resolve conflict based on agent current workload"""
    min_load = float('inf')
    best_agent = agents[0]
    
    for agent_id in agents:
        workload = coordination_manager.agent_workloads.get(agent_id)
        if workload and workload.current_load < min_load:
            min_load = workload.current_load
            best_agent = agent_id
    
    return best_agent

# Skill-based resolution strategy
async def _skill_based_resolution(agents: List[str], resource: str,
                                 coordination_manager: CoordinationManager) -> str:
    """Resolve conflict based on agent skill relevance"""
    best_agent = agents[0]
    best_score = 0
    
    for agent_id in agents:
        agent = coordination_manager.agents.get(agent_id)
        if agent:
            # Simple skill relevance check
            score = agent.skill_level
            if agent.department.value in resource.lower():
                score *= 1.5  # Bonus for relevant department
            
            if score > best_score:
                best_score = score
                best_agent = agent_id
    
    return best_agent

# Random resolution strategy
async def _random_resolution(agents: List[str], resource: str,
                           coordination_manager: CoordinationManager) -> str:
    """Resolve conflict randomly"""
    return random.choice(agents)

if __name__ == "__main__":
    # Example usage
    async def test_coordination():
        config = VirtualizationConfig(
            complexity=SimulationComplexity.ADVANCED
        )
        
        manager = CoordinationManager(config)
        
        # Register agents
        agent1 = VirtualAgent(
            id="agent_001",
            name="Sarah Johnson",
            department=AgentDepartment.FRONT_OFFICE,
            skill_level=0.85,
            efficiency=0.90,
            coordination_score=0.8
        )
        
        agent2 = VirtualAgent(
            id="agent_002", 
            name="Mike Wilson",
            department=AgentDepartment.HOUSEKEEPING,
            skill_level=0.75,
            efficiency=0.85,
            coordination_score=0.7
        )
        
        await manager.register_agent(agent1)
        await manager.register_agent(agent2)
        
        # Create and assign tasks
        task1 = await manager.create_coordination_task({
            "id": "checkin_001",
            "type": "guest_checkin",
            "priority": 3,
            "department": "front_office",
            "required_skills": ["customer_service", "multitasking"],
            "duration_minutes": 15
        })
        
        success1 = await manager.assign_task(task1.id)
        
        # Get metrics
        metrics = await manager.get_coordination_metrics()
        print("Coordination Metrics:")
        for key, value in metrics.items():
            print(f"  {key}: {value}")
    
    asyncio.run(test_coordination())