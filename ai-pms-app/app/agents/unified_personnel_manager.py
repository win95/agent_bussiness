# app/agents/unified_personnel_manager.py
"""
Unified Personnel Management System.
Combines Agent and Staff capabilities into single comprehensive management system.
Provides production-ready agent initialization across all departments.
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import json
import uuid
import random
import logging

from ..core.neo4j_db import neo4j_manager
from ..core.unified_schemas import (
    UnifiedPersonnelNode, UnifiedPersonnelFactory, OrganizationNodeFactory,
    HierarchyLevel, SkillLevel, NameHistoryEntry
)
from ..core.organization_config import (
    DEPARTMENT_HIERARCHY, get_division_config, get_skill_distribution
)
from ..core.neo4j_schemas import AgentStatus
from ..core.neo4j_schemas_staff import StaffDepartment, StaffAvailabilityStatus
from ..core.config import get_initialization_config, is_production_mode, is_development_mode
from ..core.event_bus import event_bus, EventType
from ..neo4j_agent_manager import AgentStatus

logger = logging.getLogger(__name__)


class UnifiedPersonnelManager:
    """
    Unified manager handling both agent and staff functionality.
    Single source of truth for personnel operations with production initialization.
    """
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.event_bus = event_bus
    
    async def generate_personnel_names(
        self,
        department: StaffDepartment,
        division: str,
        role: str,
        count: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Generate intelligent names for personnel in department/division.
        
        Args:
            department: Staff department enum
            division: Division name within department
            role: Specific job role
            count: Number of names to generate
            
        Returns:
            List of name dictionaries with system_name, display_name, etc.
        """
        try:
            div_config = get_division_config(department, division)
            naming_pattern = div_config["naming_pattern"]
            display_pattern = div_config["display_pattern"]
            
            # Get current sequence for this division
            current_sequence = await self._get_next_sequence(department, division)
            
            generated_names = []
            for i in range(count):
                seq_num = current_sequence + i
                system_name = naming_pattern.format(sequence=f"{seq_num:03d}")
                display_name = display_pattern.format(sequence=f"{seq_num:03d}")
                
                generated_names.append({
                    "system_name": system_name,
                    "display_name": display_name,
                    "sequence_number": seq_num,
                    "pattern_used": naming_pattern,
                    "department": department.value,
                    "division": division,
                    "role": role
                })
            
            logger.info(f"Generated {count} names for {department.value}/{division}")
            return generated_names
            
        except Exception as e:
            logger.error(f"Failed to generate names for {department.value}/{division}: {e}")
            return []
    
    async def create_unified_personnel(
        self,
        department: StaffDepartment,
        division: str,
        role: str,
        skill_level: str = "junior",
        efficiency_score: float = 75.0,
        custom_data: Optional[Dict[str, Any]] = None,
        name_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create unified personnel entry with automatic naming and hierarchy assignment.
        
        Args:
            department: Staff department
            division: Division within department
            role: Specific job role
            skill_level: Skill level for the role
            efficiency_score: Performance score 0-100
            custom_data: Additional custom properties
            name_data: Pre-generated name data (optional)
            
        Returns:
            Created personnel information
        """
        try:
            # Generate names if not provided
            if not name_data:
                generated_names = await self.generate_personnel_names(
                    department, division, role, 1
                )
                name_data = generated_names[0]
            
            # Get division configuration
            div_config = get_division_config(department, division)
            
            # Create unified personnel data
            personnel_id = str(uuid.uuid4())
            employee_id = self._generate_employee_id(department, division)
            erp_agent_id = f"AGENT_{employee_id}"
            
            now = datetime.utcnow()
            
            # Determine hierarchy level
            hierarchy_level = self._determine_hierarchy_level(role, skill_level)
            
            # Map skill level string to enum
            skill_level_enum = SkillLevel(skill_level.lower())
            
            unified_data = {
                "id": personnel_id,
                "external_ids": {
                    "employee_id": employee_id,
                    "erp_agent_id": erp_agent_id
                },
                "display_name": name_data["display_name"],
                "system_name": name_data["system_name"],
                "email": f"{employee_id.lower()}@hotel.com",
                "phone": f"+1-555-{random.randint(1000, 9999)}",
                "hire_date": now,
                "department": department.value,
                "division": division,
                "role_specialization": role,
                "hierarchy_level": hierarchy_level,
                "availability_status": StaffAvailabilityStatus.OFF_DUTY,
                "agent_status": AgentStatus.OFFLINE,
                "current_workload": 0,
                "current_task_ids": [],
                "skill_level": skill_level_enum.value,
                "efficiency_score": efficiency_score,
                "performance_rating": self._determine_performance_rating(efficiency_score),
                "skills": div_config["default_skills"],
                "certifications": [],
                "languages": ["English"],
                "group_names": [department.value, division, "staff", "personnel"],
                "permissions": div_config["permissions"],
                "name_history": [{
                    "name": name_data["display_name"],
                    "system_name": name_data["system_name"],
                    "changed_at": now.isoformat(),
                    "reason": "initial_creation"
                }],
                "sequence_number": name_data["sequence_number"],
                "name_pattern": name_data["pattern_used"],
                "created_at": now,
                "updated_at": now
            }
            
            # Merge custom data
            if custom_data:
                unified_data.update(custom_data)
            
            # Create in Neo4j
            async with self.neo4j_manager.get_session() as session:
                # Create unified personnel node
                personnel_node = UnifiedPersonnelFactory.create_unified_personnel(**unified_data)
                
                await session.run("""
                    CREATE (p:Personnel:Agent:StaffEmployee $properties)
                    """, properties=personnel_node["properties"])
                
                # Create hierarchy relationships
                await self._create_hierarchy_relationships(
                    session, personnel_id, department, division
                )
                
                # Update counters
                await self._update_division_counters(session, department, division)
            
            # Emit creation event
            await self._emit_creation_event(unified_data)
            
            logger.info(f"Created unified personnel: {name_data['display_name']} ({employee_id})")
            
            return {
                "personnel_id": personnel_id,
                "display_name": unified_data["display_name"],
                "system_name": unified_data["system_name"],
                "employee_id": employee_id,
                "department": department.value,
                "division": division,
                "role": role,
                "skill_level": skill_level,
                "hierarchy_level": hierarchy_level.value,
                "created_at": now.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to create unified personnel: {e}")
            raise
    
    async def initialize_department_agents(
        self,
        department: StaffDepartment,
        agents_per_division: int = 2,
        skill_distribution: Optional[Dict[str, int]] = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Initialize complete set of agents for a department with balanced skill distribution.
        
        Args:
            department: Staff department to initialize
            agents_per_division: Number of agents per division
            skill_distribution: Custom skill level distribution
            
        Returns:
            Dictionary of divisions with created agents
        """
        try:
            created_agents = {}
            dept_config = DEPARTMENT_HIERARCHY[department]
            
            logger.info(f"Initializing department: {department.value}")
            
            for division_config in dept_config["divisions"]:
                division_name = division_config["name"]
                division_agents = []
                
                # Determine skill distribution
                skill_dist = skill_distribution or get_skill_distribution(
                    division_config, agents_per_division
                )
                
                # Create agents with varying skills and roles
                for skill_level, count in skill_dist.items():
                    if count <= 0:
                        continue
                    
                    for i in range(count):
                        # Randomly select role from division roles
                        role = random.choice(division_config["roles"])
                        
                        # Vary efficiency scores slightly
                        base_efficiency = {
                            "junior": 70, "senior": 85, 
                            "expert": 95, "master": 98
                        }.get(skill_level, 75)
                        efficiency = base_efficiency + random.randint(-5, 5)
                        
                        agent_data = await self.create_unified_personnel(
                            department=department,
                            division=division_name,
                            role=role,
                            skill_level=skill_level,
                            efficiency_score=efficiency
                        )
                        
                        division_agents.append(agent_data)
                
                created_agents[division_name] = division_agents
                logger.info(f"Created {len(division_agents)} agents in {division_name}")
            
            # Emit department initialization event
            await self._emit_department_init_event(department, created_agents)
            
            return created_agents
            
        except Exception as e:
            logger.error(f"Failed to initialize department {department}: {e}")
            raise
    
    async def initialize_all_departments(
        self,
        agents_per_division: int = 2,
        include_management: bool = True,
        custom_config: Optional[Dict[StaffDepartment, Dict]] = None
    ) -> Dict[str, Dict[str, List[Dict[str, Any]]]]:
        """
        Initialize all departments with production-ready agent setup.
        
        Args:
            agents_per_division: Default agents per division
            include_management: Whether to initialize management positions
            custom_config: Custom department configuration
            
        Returns:
            Complete organization structure with all created agents
        """
        try:
            all_agents = {}
            init_config = get_initialization_config()
            
            # Determine departments to initialize
            if init_config["departments"] == "all":
                core_departments = [
                    StaffDepartment.HOUSEKEEPING,
                    StaffDepartment.FRONT_OFFICE,
                    StaffDepartment.MAINTENANCE,
                    StaffDepartment.FOOD_BEVERAGE
                ]
            else:
                core_departments = [
                    StaffDepartment(dept.strip()) for dept in init_config["departments"]
                ]
            
            # Initialize core departments
            for department in core_departments:
                custom_dept_config = custom_config.get(department, {}) if custom_config else {}
                agents_per_div = custom_dept_config.get("agents_per_division", agents_per_division)
                skill_dist = custom_dept_config.get("skill_distribution")
                
                dept_agents = await self.initialize_department_agents(
                    department=department,
                    agents_per_division=agents_per_div,
                    skill_distribution=skill_dist
                )
                
                all_agents[department.value] = dept_agents
            
            # Initialize management if requested
            if include_management and init_config.get("include_management", True):
                mgmt_agents = await self.initialize_department_agents(
                    department=StaffDepartment.MANAGEMENT,
                    agents_per_division=1,  # Fewer management agents
                    skill_distribution={"senior": 2, "expert": 1, "master": 1}
                )
                all_agents[StaffDepartment.MANAGEMENT.value] = mgmt_agents
            
            # Emit system initialization complete event
            total_agents = sum(
                len(division_agents) 
                for dept_data in all_agents.values() 
                for division_agents in dept_data.values()
            )
            
            await self._emit_system_init_event(total_agents, all_agents)
            
            logger.info(f"System initialization complete: {total_agents} total agents")
            return all_agents
            
        except Exception as e:
            logger.error(f"Failed to initialize all departments: {e}")
            raise
    
    async def get_organization_hierarchy(
        self,
        department: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get complete organizational hierarchy with personnel.
        
        Args:
            department: Filter by specific department (optional)
            
        Returns:
            Hierarchical organization structure
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (d:Department)
                    OPTIONAL MATCH (d)-[:HAS_DIVISION]->(div:Division)
                    OPTIONAL MATCH (div)-[:CONTAINS_PERSONNEL]->(p:Personnel)
                    """
                if department:
                    query += " WHERE d.name = $department"
                
                query += """
                    RETURN d.name as department, d.type as dept_type,
                           collect(DISTINCT div.name) as divisions,
                           collect(DISTINCT {
                               id: p.id,
                               name: p.display_name,
                               system_name: p.system_name,
                               role: p.role_specialization,
                               skill_level: p.skill_level,
                               availability_status: p.availability_status,
                               efficiency_score: p.efficiency_score
                           }) as personnel
                    ORDER BY d.name, div.name
                    """
                
                result = await session.run(query, {"department": department})
                
                hierarchy = {}
                async for record in result:
                    dept_name = record["department"]
                    divisions = record["divisions"] or []
                    personnel = record["personnel"] or []
                    
                    # Group personnel by division
                    division_personnel = {}
                    for div_name in divisions:
                        div_personnel[div_name] = [
                            p for p in personnel 
                            # This would need proper Cypher filtering
                        ]
                    
                    hierarchy[dept_name] = {
                        "type": record["dept_type"],
                        "divisions": division_personnel,
                        "agent_count": len(personnel)
                    }
                
                return hierarchy
                
        except Exception as e:
            logger.error(f"Failed to get organization hierarchy: {e}")
            return {}
    
    # Private helper methods
    async def _get_next_sequence(self, department: StaffDepartment, division: str) -> int:
        """Get next sequence number for department/division"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (d:Department {name: $department})-[:HAS_DIVISION]->(div:Division {name: $division})
                    OPTIONAL MATCH (div)-[:CONTAINS_PERSONNEL]->(p:Personnel)
                    RETURN COALESCE(MAX(p.sequence_number), 0) + 1 as next_sequence
                    """, department=department.value, division=division)
                
                record = await result.single()
                return record["next_sequence"] if record else 1
                
        except Exception as e:
            logger.error(f"Failed to get next sequence for {department.value}/{division}: {e}")
            return 1
    
    def _generate_employee_id(self, department: StaffDepartment, division: str) -> str:
        """Generate employee ID based on department/division"""
        dept_codes = {
            StaffDepartment.HOUSEKEEPING: "HK",
            StaffDepartment.FRONT_OFFICE: "FO",
            StaffDepartment.MAINTENANCE: "MT",
            StaffDepartment.FOOD_BEVERAGE: "FB",
            StaffDepartment.MANAGEMENT: "MG",
            StaffDepartment.SECURITY: "SC",
            StaffDepartment.SPA_WELLNESS: "SP"
        }
        
        dept_code = dept_codes.get(department, "XX")
        div_code = division[:3].upper()
        random_num = random.randint(100, 999)
        
        return f"{dept_code}{div_code}{random_num}"
    
    def _determine_hierarchy_level(self, role: str, skill_level: str) -> HierarchyLevel:
        """Determine hierarchy level based on role and skill level"""
        if "supervisor" in role.lower() or "manager" in role.lower():
            return HierarchyLevel.SUPERVISORY
        elif "executive" in role.lower() or "general" in role.lower():
            return HierarchyLevel.EXECUTIVE
        else:
            return HierarchyLevel.OPERATIONAL
    
    def _determine_performance_rating(self, efficiency_score: float) -> str:
        """Convert efficiency score to performance rating"""
        if efficiency_score >= 90:
            return "excellent"
        elif efficiency_score >= 80:
            return "good"
        elif efficiency_score >= 70:
            return "average"
        else:
            return "poor"
    
    async def _create_hierarchy_relationships(
        self,
        session,
        personnel_id: str,
        department: StaffDepartment,
        division: str
    ):
        """Create department/division relationships for personnel"""
        
        # Ensure department exists
        await session.run("""
            MERGE (d:Department {name: $department})
            """, department=department.value)
        
        # Ensure division exists
        await session.run("""
            MATCH (d:Department {name: $department})
            MERGE (div:Division {name: $division, department: $department})
            """, department=department.value, division=division)
        
        # Create relationships
        await session.run("""
            MATCH (d:Department {name: $department})
            MATCH (div:Division {name: $division})
            MERGE (d)-[:HAS_DIVISION]->(div)
            """, department=department.value, division=division)
        
        await session.run("""
            MATCH (div:Division {name: $division})
            MATCH (p:Personnel {id: $personnel_id})
            MERGE (div)-[:CONTAINS_PERSONNEL]->(p)
            """, division=division, personnel_id=personnel_id)
    
    async def _update_division_counters(
        self,
        session,
        department: StaffDepartment,
        division: str
    ):
        """Update agent count for division"""
        await session.run("""
            MATCH (div:Division {name: $division, department: $department})
            SET div.agent_count = div.agent_count + 1
            """, division=division, department=department.value)
    
    async def _emit_creation_event(self, personnel_data: Dict[str, Any]):
        """Emit personnel creation event"""
        try:
            await self.event_bus.publish_agent_event(
                event_type="personnel.created",
                agent_id=personnel_data["external_ids"]["erp_agent_id"],
                agent_name=personnel_data["display_name"],
                data={
                    "personnel_id": personnel_data["id"],
                    "department": personnel_data["department"],
                    "division": personnel_data["division"],
                    "role": personnel_data["role_specialization"],
                    "skill_level": personnel_data["skill_level"],
                    "source": "unified_personnel_manager"
                }
            )
        except Exception as e:
            logger.warning(f"Failed to emit creation event: {e}")
    
    async def _emit_department_init_event(
        self,
        department: StaffDepartment,
        created_agents: Dict[str, List[Dict[str, Any]]]
    ):
        """Emit department initialization event"""
        try:
            total_agents = sum(len(agents) for agents in created_agents.values())
            
            await self.event_bus.publish_agent_event(
                event_type="department.initialized",
                agent_id=f"dept_{department.value}",
                agent_name=f"{department.value.title()} Department",
                data={
                    "department": department.value,
                    "divisions": list(created_agents.keys()),
                    "total_agents": total_agents,
                    "agents_per_division": {
                        div_name: len(agents) 
                        for div_name, agents in created_agents.items()
                    },
                    "source": "unified_personnel_manager"
                }
            )
        except Exception as e:
            logger.warning(f"Failed to emit department init event: {e}")
    
    async def _emit_system_init_event(
        self,
        total_agents: int,
        all_agents: Dict[str, Dict[str, List[Dict[str, Any]]]
    ):
        """Emit system initialization complete event"""
        try:
            await self.event_bus.publish_agent_event(
                event_type="system.initialized",
                agent_id="system",
                agent_name="Personnel System",
                data={
                    "total_agents": total_agents,
                    "departments": list(all_agents.keys()),
                    "department_counts": {
                        dept_name: sum(len(div_agents) for div_agents in dept_data.values())
                        for dept_name, dept_data in all_agents.items()
                    },
                    "init_mode": get_initialization_config()["mode"],
                    "timestamp": datetime.utcnow().isoformat(),
                    "source": "unified_personnel_manager"
                }
            )
        except Exception as e:
            logger.warning(f"Failed to emit system init event: {e}")


# Create global unified personnel manager instance
unified_personnel_manager = UnifiedPersonnelManager()