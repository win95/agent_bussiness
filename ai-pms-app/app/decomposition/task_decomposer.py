# app/decomposition/task_decomposer.py
"""
AI-powered task decomposition engine for complex hotel operations.
Automatically breaks down main tasks into optimal subtasks with dependency management.
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas_complex import (
    TaskLevel, TaskStatus, DependencyType,
    ComplexNodeFactory, ComplexRelationshipFactory
)

logger = logging.getLogger(__name__)

class DecompositionMethod(str, Enum):
    AI_AUTO = "ai_auto"
    TEMPLATE_BASED = "template_based"
    HYBRID = "hybrid"
    MANUAL = "manual"

@dataclass
class TaskComplexity:
    """Task complexity analysis result"""
    complexity_score: float
    confidence: float
    estimated_duration: int
    required_roles: List[str]
    skill_requirements: List[str]
    material_requirements: List[str]
    risk_factors: List[str]

@dataclass
class DecompositionTemplate:
    """Template for task decomposition"""
    service_type: str
    subtask_patterns: List[Dict[str, Any]]
    team_composition: Dict[str, int]  # role: count
    complexity_factors: Dict[str, Dict[str, float]]
    dependency_structure: List[Dict[str, Any]]
    estimated_duration_range: Tuple[int, int]

@dataclass
class DecompositionResult:
    """Result of task decomposition"""
    main_task_id: str
    subtasks: List[Dict[str, Any]]
    dependencies: List[Dict[str, Any]]
    resource_requirements: Dict[str, Any]
    decomposition_confidence: float
    estimated_total_duration: int
    team_composition: Dict[str, int]

class TaskComplexityAnalyzer:
    """Analyzes task complexity for decomposition planning"""
    
    def __init__(self):
        self.complexity_rules = self._load_complexity_rules()
    
    async def analyze_task(self, task_request: Dict[str, Any]) -> TaskComplexity:
        """Analyze task complexity and requirements"""
        
        # Base complexity from task type
        base_complexity = self._get_base_complexity(task_request["task_type"])
        
        # Adjust for task-specific factors
        complexity_adjustments = self._calculate_complexity_adjustments(task_request)
        
        # Calculate final complexity score
        complexity_score = min(1.0, base_complexity + complexity_adjustments)
        
        # Determine required roles and skills
        required_roles = self._determine_required_roles(task_request, complexity_score)
        skill_requirements = self._determine_skill_requirements(task_request, required_roles)
        
        # Estimate duration based on complexity
        estimated_duration = self._estimate_duration_by_complexity(task_request, complexity_score)
        
        # Identify risk factors
        risk_factors = self._identify_risk_factors(task_request, complexity_score)
        
        return TaskComplexity(
            complexity_score=complexity_score,
            confidence=self._calculate_confidence(complexity_score, task_request),
            estimated_duration=estimated_duration,
            required_roles=required_roles,
            skill_requirements=skill_requirements,
            material_requirements=self._determine_material_requirements(task_request),
            risk_factors=risk_factors
        )
    
    def _get_base_complexity(self, task_type: str) -> float:
        """Get base complexity score for task type"""
        complexity_map = {
            "room_cleaning": 0.3,
            "deep_cleaning": 0.6,
            "room_preparation_suite": 0.8,
            "maintenance_repair": 0.7,
            "emergency_maintenance": 0.9,
            "guest_service": 0.4,
            "vip_guest_service": 0.7,
            "event_setup": 0.8,
            "security_patrol": 0.3,
            "inventory_management": 0.5
        }
        return complexity_map.get(task_type, 0.5)
    
    def _calculate_complexity_adjustments(self, task_request: Dict[str, Any]) -> float:
        """Calculate complexity adjustments based on task parameters"""
        adjustments = 0.0
        
        # Room size/complexity adjustment
        if "room_type" in task_request:
            room_complexity = {
                "standard": 0.0,
                "deluxe": 0.1,
                "suite": 0.2,
                "presidential": 0.3
            }
            adjustments += room_complexity.get(task_request["room_type"], 0.0)
        
        # Guest requirements adjustment
        if "guest_requirements" in task_request:
            guest_reqs = task_request["guest_requirements"]
            if "vip" in guest_reqs:
                adjustments += 0.2
            if "special_needs" in guest_reqs:
                adjustments += 0.3
            if "additional_services" in guest_reqs:
                adjustments += 0.1
        
        # Time constraints adjustment
        if "urgency" in task_request:
            urgency_map = {"low": 0.0, "medium": 0.0, "high": 0.1, "urgent": 0.2}
            adjustments += urgency_map.get(task_request["urgency"], 0.0)
        
        return adjustments
    
    def _determine_required_roles(self, task_request: Dict[str, Any], complexity_score: float) -> List[str]:
        """Determine required staff roles based on task and complexity"""
        task_type = task_request["task_type"]
        
        # Base role requirements by task type
        base_roles = {
            "room_cleaning": ["primary_cleaner"],
            "deep_cleaning": ["primary_cleaner", "assistant"],
            "room_preparation_suite": ["supervisor", "primary_cleaner", "amenities_specialist"],
            "maintenance_repair": ["specialist"],
            "emergency_maintenance": ["supervisor", "specialist"],
            "guest_service": ["primary_worker"],
            "vip_guest_service": ["primary_worker", "assistant"],
            "event_setup": ["coordinator", "assistant", "specialist"],
            "security_patrol": ["primary_worker"],
            "inventory_management": ["specialist"]
        }
        
        roles = base_roles.get(task_type, ["primary_worker"])
        
        # Add supervisor for high complexity tasks
        if complexity_score > 0.7 and "supervisor" not in roles:
            roles.append("supervisor")
        
        return roles
    
    def _determine_skill_requirements(self, task_request: Dict[str, Any], required_roles: List[str]) -> List[str]:
        """Determine skill requirements based on task and roles"""
        task_type = task_request["task_type"]
        
        # Base skill requirements by task type
        base_skills = {
            "room_cleaning": ["cleaning", "attention_to_detail"],
            "deep_cleaning": ["deep_cleaning", "attention_to_detail", "chemical_handling"],
            "room_preparation_suite": ["cleaning", "attention_to_detail", "inventory_management", "quality_control"],
            "maintenance_repair": ["technical_repair", "problem_solving"],
            "emergency_maintenance": ["emergency_response", "technical_repair", "problem_solving"],
            "guest_service": ["customer_service", "communication"],
            "vip_guest_service": ["customer_service", "communication", "multilingual"],
            "event_setup": ["event_coordination", "setup_techniques"],
            "security_patrol": ["security_awareness", "observation"],
            "inventory_management": ["inventory_control", "attention_to_detail"]
        }
        
        skills = base_skills.get(task_type, ["basic_service"])
        
        # Add role-specific skills
        if "supervisor" in required_roles:
            skills.extend(["leadership", "quality_control", "coordination"])
        
        if "specialist" in required_roles:
            skills.extend(["advanced_technical", "problem_solving"])
        
        return list(set(skills))  # Remove duplicates
    
    def _estimate_duration_by_complexity(self, task_request: Dict[str, Any], complexity_score: float) -> int:
        """Estimate task duration based on complexity"""
        base_duration = self._get_base_duration(task_request["task_type"])
        
        # Adjust duration based on complexity
        complexity_multiplier = 1.0 + (complexity_score * 0.5)  # Up to 50% longer for complex tasks
        
        return int(base_duration * complexity_multiplier)
    
    def _identify_risk_factors(self, task_request: Dict[str, Any], complexity_score: float) -> List[str]:
        """Identify potential risk factors for task execution"""
        risks = []
        
        # High complexity risks
        if complexity_score > 0.8:
            risks.append("high_complexity_execution")
        
        # Time constraint risks
        if task_request.get("urgency") == "urgent":
            risks.append("time_pressure")
        
        # Skill availability risks
        if task_request.get("required_skills"):
            risks.append("specialized_skill_availability")
        
        # Resource dependency risks
        if task_request.get("material_requirements"):
            risks.append("material_availability")
        
        return risks
    
    def _get_base_duration(self, task_type: str) -> int:
        """Get base duration in minutes for task type"""
        duration_map = {
            "room_cleaning": 30,
            "deep_cleaning": 60,
            "room_preparation_suite": 90,
            "maintenance_repair": 45,
            "emergency_maintenance": 30,
            "guest_service": 15,
            "vip_guest_service": 25,
            "event_setup": 120,
            "security_patrol": 20,
            "inventory_management": 30
        }
        return duration_map.get(task_type, 30)
    
    def _calculate_confidence(self, complexity_score: float, task_request: Dict[str, Any]) -> float:
        """Calculate confidence score for complexity analysis"""
        confidence = 0.9  # Base confidence
        
        # Reduce confidence for unusual parameters
        if task_request.get("room_type") == "presidential":
            confidence -= 0.1
        if task_request.get("urgency") == "urgent":
            confidence -= 0.1
        
        return max(0.5, confidence)
    
    def _load_complexity_rules(self) -> Dict[str, Any]:
        """Load complexity analysis rules"""
        return {
            "room_size_factors": {
                "standard": 1.0,
                "deluxe": 1.2,
                "suite": 1.5,
                "presidential": 2.0
            },
            "guest_requirement_factors": {
                "standard": 1.0,
                "vip": 1.3,
                "special_needs": 1.5
            }
        }

class AITaskDecomposer:
    """AI-powered task decomposition engine"""
    
    def __init__(self):
        self.complexity_analyzer = TaskComplexityAnalyzer()
        self.template_loader = self._load_decomposition_templates()
        self.neo4j_manager = neo4j_manager
    
    async def decompose_main_task(self, main_task_request: Dict[str, Any]) -> DecompositionResult:
        """Automatically decompose main task into optimal subtasks"""
        
        try:
            # 1. Analyze task complexity and requirements
            complexity_analysis = await self.complexity_analyzer.analyze_task(main_task_request)
            
            # 2. Select decomposition template based on task type
            template = self._select_decomposition_template(
                main_task_request["task_type"], 
                complexity_analysis
            )
            
            # 3. Generate subtasks using AI reasoning
            subtasks = await self._generate_subtasks(main_task_request, template, complexity_analysis)
            
            # 4. Create dependency relationships
            dependencies = await self._create_dependency_structure(subtasks, template)
            
            # 5. Calculate resource requirements for each subtask
            resource_requirements = await self._calculate_subtask_resources(subtasks, complexity_analysis)
            
            # 6. Store decomposition results in Neo4j
            await self._store_decomposition_results(main_task_request, subtasks, dependencies)
            
            return DecompositionResult(
                main_task_id=main_task_request["task_id"],
                subtasks=subtasks,
                dependencies=dependencies,
                resource_requirements=resource_requirements,
                decomposition_confidence=complexity_analysis.confidence,
                estimated_total_duration=sum(subtask["estimated_duration"] for subtask in subtasks),
                team_composition=template.team_composition
            )
            
        except Exception as e:
            logger.error(f"Task decomposition failed: {e}")
            raise
    
    async def _generate_subtasks(
        self, 
        main_task: Dict[str, Any], 
        template: DecompositionTemplate,
        complexity: TaskComplexity
    ) -> List[Dict[str, Any]]:
        """Generate subtasks using AI reasoning"""
        
        subtasks = []
        
        for i, subtask_template in enumerate(template.subtask_patterns):
            # Create subtask ID
            subtask_id = f"{main_task['task_id']}_sub_{i+1:03d}"
            
            # AI reasoning for subtask creation
            subtask = await self._create_ai_subtask(
                main_task, 
                subtask_template, 
                complexity,
                subtask_id
            )
            subtasks.append(subtask)
        
        return subtasks
    
    async def _create_ai_subtask(
        self, 
        main_task: Dict[str, Any], 
        subtask_template: Dict[str, Any],
        complexity: TaskComplexity,
        subtask_id: str
    ) -> Dict[str, Any]:
        """Create individual subtask using AI reasoning"""
        
        # Generate subtask title
        title = self._generate_subtask_title(main_task, subtask_template)
        
        # Generate subtask description
        description = self._generate_subtask_description(main_task, subtask_template)
        
        # Adjust duration based on complexity
        base_duration = subtask_template["estimated_duration"]
        complexity_adjustment = 1.0 + (complexity.complexity_score * 0.2)
        adjusted_duration = int(base_duration * complexity_adjustment)
        
        # Determine required skills for this subtask
        required_skills = self._determine_subtask_skills(subtask_template, complexity)
        
        # Determine role requirements
        role_requirements = subtask_template.get("role_requirements", {"primary_worker": 1})
        
        return {
            "task_id": subtask_id,
            "task_type": subtask_template["task_type"],
            "title": title,
            "description": description,
            "priority": main_task.get("priority", "medium"),
            "status": TaskStatus.PENDING.value,
            "parent_task_id": main_task["task_id"],
            "is_main_task": False,
            "task_level": TaskLevel.SUBTASK.value,
            "estimated_duration": adjusted_duration,
            "complexity_score": complexity.complexity_score * 0.8,  # Subtasks are slightly less complex
            "decomposition_status": "completed",
            "auto_decomposed": True,
            "required_skills": required_skills,
            "location": main_task.get("location", ""),
            "department": main_task.get("department"),
            "role_requirements": role_requirements,
            "dependency_type": subtask_template.get("dependency_type", "independent"),
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
    
    def _generate_subtask_title(self, main_task: Dict[str, Any], subtask_template: Dict[str, Any]) -> str:
        """Generate descriptive title for subtask"""
        main_title = main_task.get("title", "")
        subtask_type = subtask_template.get("task_type", "").replace("_", " ").title()
        
        return f"{subtask_type} - {main_title}"
    
    def _generate_subtask_description(self, main_task: Dict[str, Any], subtask_template: Dict[str, Any]) -> str:
        """Generate detailed description for subtask"""
        return f"Subtask of {main_task.get('title', '')}: {subtask_template.get('task_type', '').replace('_', ' ').title()}. This is part of the automated decomposition of the main task."
    
    def _determine_subtask_skills(self, subtask_template: Dict[str, Any], complexity: TaskComplexity) -> List[str]:
        """Determine required skills for specific subtask"""
        base_skills = subtask_template.get("required_skills", [])
        
        # Add complexity-based skills
        if complexity.complexity_score > 0.7:
            base_skills.extend(["attention_to_detail", "quality_control"])
        
        return list(set(base_skills))
    
    async def _create_dependency_structure(self, subtasks: List[Dict[str, Any]], template: DecompositionTemplate) -> List[Dict[str, Any]]:
        """Create dependency relationships between subtasks"""
        
        dependencies = []
        
        # Use template dependency structure if available
        if "dependency_structure" in template:
            template_deps = template["dependency_structure"]
            
            for dep_spec in template_deps:
                # Find corresponding subtasks
                from_task = self._find_subtask_by_type(subtasks, dep_spec["from_type"])
                to_task = self._find_subtask_by_type(subtasks, dep_spec["to_type"])
                
                if from_task and to_task:
                    dependencies.append({
                        "from_task_id": from_task["task_id"],
                        "to_task_id": to_task["task_id"],
                        "dependency_type": dep_spec.get("type", DependencyType.SEQUENTIAL.value),
                        "wait_condition": dep_spec.get("wait_condition", "completion"),
                        "estimated_delay": dep_spec.get("estimated_delay", 0)
                    })
        
        # Create default sequential dependencies if no template structure
        if not dependencies and len(subtasks) > 1:
            for i in range(len(subtasks) - 1):
                dependencies.append({
                    "from_task_id": subtasks[i]["task_id"],
                    "to_task_id": subtasks[i + 1]["task_id"],
                    "dependency_type": DependencyType.SEQUENTIAL.value,
                    "wait_condition": "completion",
                    "estimated_delay": 0
                })
        
        return dependencies
    
    def _find_subtask_by_type(self, subtasks: List[Dict[str, Any]], task_type: str) -> Optional[Dict[str, Any]]:
        """Find subtask by task type"""
        for subtask in subtasks:
            if subtask["task_type"] == task_type:
                return subtask
        return None
    
    async def _calculate_subtask_resources(self, subtasks: List[Dict[str, Any]], complexity: TaskComplexity) -> Dict[str, Any]:
        """Calculate resource requirements for all subtasks"""
        
        resource_requirements = {
            "total_estimated_duration": sum(subtask["estimated_duration"] for subtask in subtasks),
            "required_roles": set(),
            "required_skills": set(),
            "material_requirements": [],
            "complexity_distribution": {}
        }
        
        # Aggregate requirements from all subtasks
        for subtask in subtasks:
            # Add roles
            if "role_requirements" in subtask:
                resource_requirements["required_roles"].update(subtask["role_requirements"].keys())
            
            # Add skills
            resource_requirements["required_skills"].update(subtask["required_skills"])
            
            # Track complexity distribution
            complexity_level = "low" if subtask["complexity_score"] < 0.3 else "medium" if subtask["complexity_score"] < 0.7 else "high"
            resource_requirements["complexity_distribution"][complexity_level] = resource_requirements["complexity_distribution"].get(complexity_level, 0) + 1
        
        # Convert sets to lists
        resource_requirements["required_roles"] = list(resource_requirements["required_roles"])
        resource_requirements["required_skills"] = list(resource_requirements["required_skills"])
        
        return resource_requirements
    
    async def _store_decomposition_results(self, main_task: Dict[str, Any], subtasks: List[Dict[str, Any]], dependencies: List[Dict[str, Any]]):
        """Store decomposition results in Neo4j"""
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # Update main task with decomposition status
                await session.run("""
                    MATCH (t:StaffTask {task_id: $task_id})
                    SET t.decomposition_status = $decomposition_status,
                        t.auto_decomposed = $auto_decomposed,
                        t.updated_at = $updated_at
                """, task_id=main_task["task_id"],
                     decomposition_status="completed",
                     auto_decomposed=True,
                     updated_at=datetime.utcnow().isoformat())
                
                # Create subtask nodes
                for subtask in subtasks:
                    subtask_node = ComplexNodeFactory.create_complex_staff_task(subtask)
                    await session.run("""
                        CREATE (t:StaffTask $properties)
                    """, properties=subtask_node["properties"])
                
                # Create subtask relationships
                for subtask in subtasks:
                    await session.run("""
                        MATCH (main:StaffTask {task_id: $main_task_id})
                        MATCH (sub:StaffTask {task_id: $subtask_id})
                        MERGE (sub)-[:SUBTASK_OF {
                            created_at: $created_at,
                            decomposition_method: $method,
                            dependency_type: $dependency_type
                        }]->(main)
                    """, main_task_id=main_task["task_id"],
                         subtask_id=subtask["task_id"],
                         created_at=datetime.utcnow().isoformat(),
                         method="ai_auto",
                         dependency_type=subtask.get("dependency_type", "independent"))
                
                # Create dependency relationships
                for dep in dependencies:
                    await session.run("""
                        MATCH (from_task:StaffTask {task_id: $from_task_id})
                        MATCH (to_task:StaffTask {task_id: $to_task_id})
                        MERGE (from_task)-[:DEPENDS_ON {
                            dependency_type: $dependency_type,
                            wait_condition: $wait_condition,
                            estimated_delay: $estimated_delay,
                            created_at: $created_at
                        }]->(to_task)
                    """, from_task_id=dep["from_task_id"],
                         to_task_id=dep["to_task_id"],
                         dependency_type=dep["dependency_type"],
                         wait_condition=dep["wait_condition"],
                         estimated_delay=dep["estimated_delay"],
                         created_at=datetime.utcnow().isoformat())
            
            logger.info(f"Stored decomposition results for main task {main_task['task_id']}: {len(subtasks)} subtasks, {len(dependencies)} dependencies")
            
        except Exception as e:
            logger.error(f"Failed to store decomposition results: {e}")
            raise
    
    def _select_decomposition_template(self, task_type: str, complexity: TaskComplexity) -> DecompositionTemplate:
        """Select appropriate decomposition template based on task type and complexity"""
        
        # Get template for task type
        template = self.template_loader.get_template(task_type)
        
        # Adjust template based on complexity
        if complexity.complexity_score > 0.8:
            # Add more subtasks for high complexity
            template = self._enhance_template_for_complexity(template, complexity)
        
        return template
    
    def _enhance_template_for_complexity(self, template: DecompositionTemplate, complexity: TaskComplexity) -> DecompositionTemplate:
        """Enhance template for high complexity tasks"""
        
        # Add additional subtasks for complex tasks
        if complexity.complexity_score > 0.8:
            additional_subtask = {
                "task_type": "quality_inspection",
                "title": "Final Quality Inspection",
                "estimated_duration": 15,
                "required_skills": ["quality_control", "attention_to_detail"],
                "role_requirements": {"supervisor": 1},
                "dependency_type": DependencyType.FINAL_VERIFICATION.value
            }
            template.subtask_patterns.append(additional_subtask)
            
            # Add supervisor role if not present
            if "supervisor" not in template.team_composition:
                template.team_composition["supervisor"] = 1
        
        return template
    
    def _load_decomposition_templates(self) -> Dict[str, DecompositionTemplate]:
        """Load decomposition templates for different service types"""
        return {
            "room_preparation_suite": self._create_room_preparation_template(),
            "maintenance_repair_complex": self._create_maintenance_template(),
            "vip_guest_service": self._create_vip_service_template(),
            "event_setup": self._create_event_template()
        }
    
    def _create_room_preparation_template(self) -> DecompositionTemplate:
        """Create template for room preparation suite"""
        return DecompositionTemplate(
            service_type="room_preparation_suite",
            subtask_patterns=[
                {
                    "task_type": "deep_cleaning",
                    "title": "Deep Room Cleaning",
                    "estimated_duration": 60,
                    "required_skills": ["cleaning", "attention_to_detail"],
                    "role_requirements": {"primary_cleaner": 1},
                    "dependency_type": "independent"
                },
                {
                    "task_type": "amenities_restock",
                    "title": "Amenities Restock",
                    "estimated_duration": 20,
                    "required_skills": ["inventory_management", "attention_to_detail"],
                    "role_requirements": {"amenities_specialist": 1},
                    "dependency_type": "sequential_after_cleaning"
                },
                {
                    "task_type": "quality_inspection",
                    "title": "Final Quality Inspection",
                    "estimated_duration": 15,
                    "required_skills": ["quality_control", "attention_to_detail"],
                    "role_requirements": {"supervisor": 1},
                    "dependency_type": "final_verification"
                }
            ],
            team_composition={
                "supervisor": 1,
                "primary_cleaner": 1,
                "amenities_specialist": 1
            },
            complexity_factors={
                "room_size": {"small": 0.8, "medium": 1.0, "large": 1.3, "suite": 1.6},
                "room_condition": {"excellent": 0.9, "good": 1.0, "fair": 1.2, "poor": 1.5},
                "guest_requirements": {"standard": 1.0, "vip": 1.3, "special_needs": 1.8}
            },
            dependency_structure=[
                {
                    "from_type": "deep_cleaning",
                    "to_type": "amenities_restock",
                    "type": "sequential",
                    "wait_condition": "completion"
                },
                {
                    "from_type": "amenities_restock",
                    "to_type": "quality_inspection",
                    "type": "sequential",
                    "wait_condition": "completion"
                }
            ],
            estimated_duration_range=(90, 120)
        )
    
    def _create_maintenance_template(self) -> DecompositionTemplate:
        """Create template for complex maintenance tasks"""
        return DecompositionTemplate(
            service_type="maintenance_repair_complex",
            subtask_patterns=[
                {
                    "task_type": "diagnosis",
                    "title": "Problem Diagnosis",
                    "estimated_duration": 30,
                    "required_skills": ["technical_diagnosis", "problem_solving"],
                    "role_requirements": {"specialist": 1},
                    "dependency_type": "independent"
                },
                {
                    "task_type": "repair_work",
                    "title": "Repair Execution",
                    "estimated_duration": 60,
                    "required_skills": ["technical_repair", "problem_solving"],
                    "role_requirements": {"specialist": 1},
                    "dependency_type": "sequential_after_diagnosis"
                },
                {
                    "task_type": "testing",
                    "title": "Functionality Testing",
                    "estimated_duration": 20,
                    "required_skills": ["quality_control", "technical_testing"],
                    "role_requirements": {"specialist": 1},
                    "dependency_type": "sequential_after_repair"
                }
            ],
            team_composition={
                "specialist": 1,
                "assistant": 1
            },
            complexity_factors={
                "repair_complexity": {"simple": 0.8, "moderate": 1.0, "complex": 1.3, "emergency": 1.5},
                "equipment_type": {"standard": 1.0, "specialized": 1.2, "critical": 1.4}
            },
            dependency_structure=[
                {
                    "from_type": "diagnosis",
                    "to_type": "repair_work",
                    "type": "sequential",
                    "wait_condition": "completion"
                },
                {
                    "from_type": "repair_work",
                    "to_type": "testing",
                    "type": "sequential",
                    "wait_condition": "completion"
                }
            ],
            estimated_duration_range=(90, 150)
        )
    
    def _create_vip_service_template(self) -> DecompositionTemplate:
        """Create template for VIP guest service"""
        return DecompositionTemplate(
            service_type="vip_guest_service",
            subtask_patterns=[
                {
                    "task_type": "guest_greeting",
                    "title": "VIP Guest Welcome",
                    "estimated_duration": 15,
                    "required_skills": ["customer_service", "multilingual", "vip_protocol"],
                    "role_requirements": {"primary_worker": 1},
                    "dependency_type": "independent"
                },
                {
                    "task_type": "service_coordination",
                    "title": "Service Coordination",
                    "estimated_duration": 25,
                    "required_skills": ["coordination", "communication", "problem_solving"],
                    "role_requirements": {"coordinator": 1},
                    "dependency_type": "parallel"
                },
                {
                    "task_type": "special_requests",
                    "title": "Special Request Handling",
                    "estimated_duration": 30,
                    "required_skills": ["customer_service", "flexibility", "problem_solving"],
                    "role_requirements": {"assistant": 1},
                    "dependency_type": "conditional"
                }
            ],
            team_composition={
                "primary_worker": 1,
                "coordinator": 1,
                "assistant": 1
            },
            complexity_factors={
                "vip_level": {"standard": 1.0, "vip": 1.3, "celebrity": 1.6},
                "service_complexity": {"basic": 1.0, "enhanced": 1.2, "comprehensive": 1.4}
            },
            dependency_structure=[
                {
                    "from_type": "guest_greeting",
                    "to_type": "special_requests",
                    "type": "conditional",
                    "wait_condition": "guest_arrival"
                }
            ],
            estimated_duration_range=(60, 90)
        )
    
    def _create_event_template(self) -> DecompositionTemplate:
        """Create template for event setup"""
        return DecompositionTemplate(
            service_type="event_setup",
            subtask_patterns=[
                {
                    "task_type": "venue_preparation",
                    "title": "Venue Preparation",
                    "estimated_duration": 60,
                    "required_skills": ["event_coordination", "setup_techniques"],
                    "role_requirements": {"coordinator": 1, "assistant": 1},
                    "dependency_type": "independent"
                },
                {
                    "task_type": "equipment_setup",
                    "title": "Equipment Setup",
                    "estimated_duration": 45,
                    "required_skills": ["technical_setup", "equipment_handling"],
                    "role_requirements": {"specialist": 1},
                    "dependency_type": "parallel"
                },
                {
                    "task_type": "final_inspection",
                    "title": "Final Setup Inspection",
                    "estimated_duration": 20,
                    "required_skills": ["quality_control", "attention_to_detail"],
                    "role_requirements": {"coordinator": 1},
                    "dependency_type": "final_verification"
                }
            ],
            team_composition={
                "coordinator": 1,
                "assistant": 2,
                "specialist": 1
            },
            complexity_factors={
                "event_size": {"small": 0.8, "medium": 1.0, "large": 1.3, "mega": 1.6},
                "event_type": {"meeting": 1.0, "conference": 1.2, "wedding": 1.4, "corporate": 1.3}
            },
            dependency_structure=[
                {
                    "from_type": "venue_preparation",
                    "to_type": "final_inspection",
                    "type": "sequential",
                    "wait_condition": "completion"
                }
            ],
            estimated_duration_range=(120, 180)
        )

# Create global task decomposer instance
ai_task_decomposer = AITaskDecomposer()