# ai-pms-app/agents/staff_agent_manager.py
"""
Staff Agent Manager
Neo4j-based staff agent management system replacing the original agent system
Handles staff agent creation, discovery, coordination, and status management
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import json
import uuid
import re
import asyncio
import logging

from core.neo4j_db import neo4j_manager, get_neo4j_session
from core.event_bus import event_bus
from workflows.dynamic.staff_workflow_state import StaffWorkflowState, extract_department_from_agent_id, extract_staff_reference_from_ontology_id
import logging

logger = logging.getLogger(__name__)

class StaffAgentStatus:
    """Staff agent status enumeration"""
    READY = "ready"
    BUSY = "busy"
    OFFLINE = "offline"
    COORDINATING = "coordinating"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    IN_MEETING = "in_meeting"

class DepartmentCode:
    """Hotel department codes"""
    FD = "front_desk"
    HK = "housekeeping"
    MT = "maintenance"
    FB = "food_beverage"
    MG = "management"
    SEC = "security"
    SPA = "spa_wellness"

class SkillCategory:
    """Staff skill categories"""
    GUEST_SERVICES = "guest_services"
    TECHNICAL = "technical"
    SUPERVISORY = "supervisory"
    COMMUNICATION = "communication"
    SAFETY = "safety"
    OPERATIONS = "operations"
    FINANCIAL = "financial"

class StaffAgentManager:
    """
    Neo4j-based staff agent management system.
    Handles staff agent status, assignments, and coordination using graph database.
    Replaces the original Neo4jAgentManager with staff-centric functionality.
    """
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.event_bus = event_bus
        
        # Staff agent registry (in-memory cache)
        self._agent_cache: Dict[str, Dict[str, Any]] = {}
        self._department_cache: Dict[str, List[str]] = {}
        self._skill_cache: Dict[str, List[str]] = {}
        
        logger.info("StaffAgentManager initialized")
    
    async def create_staff_agent(
        self,
        staff_reference: str,      # FD-0123
        department_code: str,     # FD
        personal_info: Dict[str, Any],
        skill_profile: Dict[str, Any],
        initial_status: StaffAgentStatus = StaffAgentStatus.OFFLINE
    ) -> str:
        """
        Create a new staff agent in Neo4j with ontology ID generation.
        
        Args:
            staff_reference: Staff reference ID from HR system
            department_code: Department code for the staff member
            personal_info: Personal information about the staff member
            skill_profile: Skills and capabilities of the staff agent
            initial_status: Initial agent status
            
        Returns:
            The generated ontology ID for the staff agent
        """
        
        # Generate ONTO-FD-120012 from FD-0123
        dept_num = int(staff_reference.split('-')[1])
        ontology_id = f"ONTO-{department_code}-{dept_num:06d}"
        
        now = datetime.utcnow()
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # Create staff profile node
                staff_profile_node = await self._create_staff_profile_node(
                    session, ontology_id, staff_reference, department_code, 
                    personal_info, skill_profile, now
                )
                
                # Create staff agent node
                staff_agent_node = await self._create_staff_agent_node(
                    session, ontology_id, staff_reference, department_code,
                    personal_info, skill_profile, initial_status, now
                )
                
                # Create department relationship
                await self._create_department_relationship(session, ontology_id, department_code)
                
                # Create skill relationships
                await self._create_skill_relationships(session, ontology_id, skill_profile)
                
                # Create team affiliations
                if 'team_affiliations' in skill_profile:
                    await self._create_team_relationships(
                        session, ontology_id, skill_profile['team_affiliations']
                    )
                
                # Update caches
                await self._update_agent_cache(ontology_id, {
                    'staff_reference': staff_reference,
                    'department_code': department_code,
                    'personal_info': personal_info,
                    'skill_profile': skill_profile,
                    'status': initial_status,
                    'created_at': now
                })
                
                # Emit creation event
                await self.event_bus.publish(
                    "staff.agent.created",
                    {
                        'ontology_id': ontology_id,
                        'staff_reference': staff_reference,
                        'department_code': department_code,
                        'status': initial_status
                    }
                )
                
                logger.info(f"Created staff agent {personal_info.get('full_name', 'Unknown')} "
                           f"({staff_reference}) with ID {ontology_id}")
                return ontology_id
                
        except Exception as e:
            logger.error(f"Failed to create staff agent {staff_reference}: {e}")
            raise
    
    async def find_staff_by_department(
        self,
        department_code: str,
        status: Optional[StaffAgentStatus] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Find staff agents by department code.
        
        Args:
            department_code: Department code to filter by
            status: Optional status filter
            limit: Maximum number of agents to return
            
        Returns:
            List of staff agents in the specified department
        """
        
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (s:StaffAgent)-[:BELONGS_TO]->(d:Department {code: $dept_code})
                    WHERE $status IS NULL OR s.status = $status
                    RETURN s.ontology_id as ontology_id,
                           s.staff_reference as staff_reference,
                           s.personal_info as personal_info,
                           s.status as status,
                           s.authority_level as authority_level,
                           s.last_active_at as last_active_at
                    ORDER BY s.last_active_at DESC
                    LIMIT $limit
                """
                
                result = await session.run(
                    query,
                    dept_code=department_code,
                    status=status.value if status else None,
                    limit=limit
                )
                
                agents = []
                async for record in result:
                    agents.append({
                        'ontology_id': record['ontology_id'],
                        'staff_reference': record['staff_reference'],
                        'personal_info': json.loads(record['personal_info']),
                        'status': record['status'],
                        'authority_level': record['authority_level'],
                        'last_active_at': record['last_active_at']
                    })
                
                logger.info(f"Found {len(agents)} staff agents for department {department_code}")
                return agents
                
        except Exception as e:
            logger.error(f"Failed to find staff agents for department {department_code}: {e}")
            return []
    
    async def find_staff_by_skill(
        self,
        skill: str,
        department_code: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Find staff agents by specific skill.
        
        Args:
            skill: Skill to search for
            department_code: Optional department filter
            limit: Maximum number of agents to return
            
        Returns:
            List of staff agents with the specified skill
        """
        
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (s:StaffAgent)-[:HAS_SKILL]->(sk:Skill {name: $skill})
                    $dept_filter
                    RETURN s.ontology_id as ontology_id,
                           s.staff_reference as staff_reference,
                           s.personal_info as personal_info,
                           s.status as status,
                           s.authority_level as authority_level,
                           s.last_active_at as last_active_at
                    ORDER BY s.last_active_at DESC
                    LIMIT $limit
                """
                
                # Add department filter if specified
                dept_filter = ""
                dept_params = {}
                if department_code:
                    dept_filter = """
                        MATCH (s:StaffAgent)-[:BELONGS_TO]->(d:Department {code: $dept_code})
                        WHERE s.ontology_id IN agent_ids
                    """
                    dept_params = {"dept_code": department_code}
                
                result = await session.run(
                    query + dept_filter,
                    skill=skill,
                    limit=limit,
                    **dept_params
                )
                
                agents = []
                async for record in result:
                    agents.append({
                        'ontology_id': record['ontology_id'],
                        'staff_reference': record['staff_reference'],
                        'personal_info': json.loads(record['personal_info']),
                        'status': record['status'],
                        'authority_level': record['authority_level'],
                        'last_active_at': record['last_active_at']
                    })
                
                logger.info(f"Found {len(agents)} staff agents with skill {skill}")
                return agents
                
        except Exception as e:
            logger.error(f"Failed to find staff agents by skill {skill}: {e}")
            return []
    
    async def coordinate_staff_department(
        self,
        department_code: str,
        coordination_request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Coordinate staff within a department for complex tasks.
        
        Args:
            department_code: Department code to coordinate
            coordination_request: Coordination request details
            
        Returns:
            Coordination result with assigned agents and task breakdown
        """
        
        try:
            # Get available staff in department
            available_agents = await self.find_staff_by_department(
                department_code, StaffAgentStatus.READY
            )
            
            if not available_agents:
                return {
                    'success': False,
                    'error': 'no_available_staff',
                    'message': f'No staff agents available in {department_code} department'
                }
            
            # Analyze coordination request
            task_analysis = await self._analyze_coordination_request(coordination_request)
            required_skills = task_analysis.get('required_skills', [])
            urgency = task_analysis.get('urgency', 'medium')
            
            # Select best staff agents for the task
            selected_agents = await self._select_agents_for_coordination(
                available_agents, required_skills, task_analysis
            )
            
            # Create coordination plan
            coordination_plan = {
                'department_code': department_code,
                'task_type': task_analysis.get('task_type', 'general'),
                'urgency': urgency,
                'required_skills': required_skills,
                'selected_agents': selected_agents,
                'coordination_protocol': task_analysis.get('protocol', 'sequential'),
                'estimated_duration_minutes': task_analysis.get('estimated_duration', 30),
                'created_at': datetime.utcnow().isoformat()
            }
            
            # Update agent statuses to coordinating
            for agent in selected_agents:
                await self.update_agent_status(
                    agent['ontology_id'], StaffAgentStatus.COORDINATING
                )
            
            result = {
                'success': True,
                'coordination_id': f"COORD-{uuid4().hex[:8]}",
                'coordination_plan': coordination_plan,
                'department_code': department_code,
                'selected_agents': selected_agents,
                'message': f"Successfully coordinated {len(selected_agents)} staff agents in {department_code}"
            }
            
            # Emit coordination event
            await self.event_bus.publish(
                "staff.department.coordination",
                result
            )
            
            logger.info(f"Successfully coordinated {len(selected_agents)} staff agents "
                       f"in {department_code} for {task_analysis.get('task_type', 'task')}")
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to coordinate staff in {department_code}: {e}")
            return {
                'success': False,
                'error': 'coordination_failed',
                'message': f"Error coordinating staff: {str(e)}"
            }
    
    async def update_agent_status(
        self,
        ontology_id: str,
        status: StaffAgentStatus,
        current_task_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update a staff agent's status and optionally their current task.
        Emits real-time events for status changes.
        
        Args:
            ontology_id: Staff agent's ontology ID
            status: New status to set
            current_task_id: Optional current task assignment
            metadata: Additional metadata for the update
            
        Returns:
            True if successful, False otherwise
        """
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # Get current agent info before update
                current_info = await session.run("""
                    MATCH (s:StaffAgent {ontology_id: $ontology_id})
                    OPTIONAL MATCH (s)-[:BELONGS_TO]->(d:Department)
                    RETURN s.status as previous_status, s.last_active_at as last_active_at,
                           d.code as department_code
                """, ontology_id=ontology_id)
                
                current_record = await current_info.single()
                if not current_record:
                    logger.warning(f"Staff agent {ontology_id} not found for status update")
                    return False
                
                previous_status = current_record["previous_status"]
                department_code = current_record.get("department_code")
                
                update_fields = {
                    "status": status.value,
                    "last_active_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat()
                }
                
                if current_task_id is not None:
                    update_fields["current_task_id"] = current_task_id
                if metadata:
                    update_fields["metadata"] = json.dumps(metadata)
                
                # Update agent status
                await session.run("""
                    MATCH (s:StaffAgent {ontology_id: $ontology_id})
                    SET s += $update_fields
                """, ontology_id=ontology_id, update_fields=update_fields)
                
                # Update cache
                if ontology_id in self._agent_cache:
                    self._agent_cache[ontology_id]["status"] = status.value
                    self._agent_cache[ontology_id]["last_active_at"] = datetime.utcnow().isoformat()
                
                # Emit status change event
                await self.event_bus.publish(
                    "staff.agent.status.changed",
                    {
                        'ontology_id': ontology_id,
                        'staff_reference': self._agent_cache[ontology_id].get('staff_reference'),
                        'previous_status': previous_status,
                        'new_status': status.value,
                        'department_code': department_code,
                        'current_task_id': current_task_id,
                        'metadata': metadata or {}
                    }
                )
                
                logger.info(f"Updated staff agent {ontology_id} status: {previous_status} -> {status.value}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to update staff agent {ontology_id} status: {e}")
            return False
    
    async def get_agent_details(self, ontology_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific staff agent.
        
        Args:
            ontology_id: Staff agent's ontology ID
            
        Returns:
            Detailed agent information or None if not found
        """
        
        # Check cache first
        if ontology_id in self._agent_cache:
            return self._agent_cache[ontology_id].copy()
        
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (s:StaffAgent {ontology_id: $ontology_id})
                    OPTIONAL MATCH (s)-[:BELONGS_TO]->(d:Department)
                    OPTIONAL MATCH (s)-[:HAS_SKILL]->(sk:Skill)
                    OPTIONAL MATCH (s)-[:MEMBER_OF]->(t:Team)
                    RETURN s.ontology_id as ontology_id,
                           s.staff_reference as staff_reference,
                           s.personal_info as personal_info,
                           s.status as status,
                           s.authority_level as authority_level,
                           s.last_active_at as last_active_at,
                           collect(d.code) as departments,
                           collect(sk.name) as skills,
                           collect(t.name) as teams
                """, ontology_id=ontology_id)
                
                record = await result.single()
                if not record:
                    return None
                
                agent_data = {
                    'ontology_id': record['ontology_id'],
                    'staff_reference': record['staff_reference'],
                    'personal_info': json.loads(record['personal_info']),
                    'status': record['status'],
                    'authority_level': record['authority_level'],
                    'last_active_at': record['last_active_at'],
                    'departments': record.get('departments', []),
                    'skills': record.get('skills', []),
                    'teams': record.get('teams', [])
                }
                
                # Update cache
                self._agent_cache[ontology_id] = agent_data
                
                return agent_data
                
        except Exception as e:
            logger.error(f"Failed to get staff agent details {ontology_id}: {e}")
            return None
    
    async def find_best_agent_for_task(
        self,
        task_requirements: Dict[str, Any],
        department_code: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Find the best staff agent for a specific task based on requirements.
        
        Args:
            task_requirements: Task requirements including skills, authority, etc.
            department_code: Optional department filter
            
        Returns:
            Best matching agent or None if no suitable agent found
        """
        
        required_skills = task_requirements.get('required_skills', [])
        min_authority = task_requirements.get('min_authority_level', 1)
        
        # Build candidate pool
        candidates = []
        
        if department_code:
            dept_agents = await self.find_staff_by_department(department_code)
            candidates.extend(dept_agents)
        
        # If no department filter, search by skills
        if not candidates and required_skills:
            for skill in required_skills:
                skill_agents = await self.find_staff_by_skill(skill)
                candidates.extend(skill_agents)
        
        # Remove duplicates
        seen_ids = set()
        unique_candidates = []
        for agent in candidates:
            if agent['ontology_id'] not in seen_ids:
                seen_ids.add(agent['ontology_id'])
                unique_candidates.append(agent)
        
        # Score and rank candidates
        scored_candidates = []
        for agent in unique_candidates:
            score = await self._score_agent_for_task(agent, task_requirements)
            scored_candidates.append({
                'agent': agent,
                'score': score
            })
        
        # Sort by score (highest first)
        scored_candidates.sort(key=lambda x: x['score'], reverse=True)
        
        # Filter by minimum authority requirement
        suitable_candidates = [
            sc for sc in scored_candidates 
            if sc['agent']['authority_level'] >= min_authority
        ]
        
        if suitable_candidates:
            best = suitable_candidates[0]
            logger.info(f"Best agent selected: {best['agent']['ontology_id']} "
                       f"(score: {best['score']:.2f})")
            return best['agent']
        
        return None
    
    # Private helper methods
    
    async def _create_staff_profile_node(
        self, session, ontology_id: str, staff_reference: str, department_code: str,
        personal_info: Dict, skill_profile: Dict, created_at: datetime
    ) -> Dict:
        """Create staff profile node in Neo4j"""
        
        query = """
            CREATE (p:StaffProfile {
                ontology_id: $ontology_id,
                staff_reference: $staff_reference,
                department_code: $department_code,
                personal_info: $personal_info,
                skill_profile: $skill_profile,
                created_at: $created_at,
                updated_at: $updated_at
            })
            RETURN p
        """
        
        result = await session.run(
            query,
            ontology_id=ontology_id,
            staff_reference=staff_reference,
            department_code=department_code,
            personal_info=json.dumps(personal_info),
            skill_profile=json.dumps(skill_profile),
            created_at=created_at.isoformat(),
            updated_at=created_at.isoformat()
        )
        
        return {"staff_profile": {"id": f"staff_profile_{ontology_id}"}}
    
    async def _create_staff_agent_node(
        self, session, ontology_id: str, staff_reference: str, department_code: str,
        personal_info: Dict, skill_profile: Dict, status: StaffAgentStatus, created_at: datetime
    ) -> Dict:
        """Create staff agent node in Neo4j"""
        
        query = """
            CREATE (a:StaffAgent {
                ontology_id: $ontology_id,
                staff_reference: $staff_reference,
                department_code: $department_code,
                personal_info: $personal_info,
                skill_profile: $skill_profile,
                status: $status,
                authority_level: $authority_level,
                created_at: $created_at,
                updated_at: $updated_at,
                last_active_at: $created_at
            })
            RETURN a
        """
        
        authority_level = skill_profile.get('decision_authority', {}).get('authority_level', 1)
        
        result = await session.run(
            query,
            ontology_id=ontology_id,
            staff_reference=staff_reference,
            department_code=department_code,
            personal_info=json.dumps(personal_info),
            skill_profile=json.dumps(skill_profile),
            status=status.value,
            authority_level=authority_level,
            created_at=created_at.isoformat(),
            updated_at=created_at.isoformat(),
            last_active_at=created_at.isoformat()
        )
        
        return {"staff_agent": {"id": f"staff_agent_{ontology_id}"}}
    
    async def _create_department_relationship(self, session, ontology_id: str, department_code: str):
        """Create department relationship for staff agent"""
        
        await session.run("""
            MERGE (d:Department {code: $department_code})
            MERGE (a:StaffAgent {ontology_id: $ontology_id})
            MERGE (a)-[:BELONGS_TO]->(d)
        """, ontology_id=ontology_id, department_code=department_code)
    
    async def _create_skill_relationships(self, session, ontology_id: str, skill_profile: Dict):
        """Create skill relationships for staff agent"""
        
        skills = skill_profile.get('core_competencies', [])
        
        for skill in skills:
            await session.run("""
                MERGE (sk:Skill {name: $skill_name})
                MERGE (a:StaffAgent {ontology_id: $ontology_id})
                MERGE (a)-[:HAS_SKILL]->(sk)
            """, ontology_id=ontology_id, skill_name=skill)
    
    async def _create_team_relationships(self, session, ontology_id: str, team_affiliations: List[Dict]):
        """Create team membership relationships"""
        
        for team in team_affiliations:
            team_id = team.get('team_id')
            role = team.get('role_in_team', 'member')
            
            await session.run("""
                MERGE (t:Team {team_id: $team_id})
                MERGE (a:StaffAgent {ontology_id: $ontology_id})
                MERGE (a)-[:MEMBER_OF]->(t)
                SET a.role_in_team = $role
            """, ontology_id=ontology_id, team_id=team_id, role=role)
    
    async def _update_agent_cache(self, ontology_id: str, agent_data: Dict):
        """Update in-memory agent cache"""
        self._agent_cache[ontology_id] = agent_data
        
        # Update department cache
        dept_code = agent_data.get('department_code')
        if dept_code:
            if dept_code not in self._department_cache:
                self._department_cache[dept_code] = []
            if ontology_id not in self._department_cache[dept_code]:
                self._department_cache[dept_code].append(ontology_id)
    
    async def _analyze_coordination_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze coordination request to extract requirements"""
        
        # This is a placeholder - should be enhanced with LLM analysis
        return {
            'task_type': request.get('task_type', 'general'),
            'required_skills': request.get('required_skills', []),
            'urgency': request.get('urgency', 'medium'),
            'protocol': request.get('protocol', 'sequential'),
            'estimated_duration': request.get('estimated_duration', 30)
        }
    
    async def _select_agents_for_coordination(
        self, available_agents: List[Dict], required_skills: List[str], 
        task_analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Select best agents for coordination task"""
        
        if not available_agents:
            return []
        
        # Score agents based on skill match and availability
        scored_agents = []
        for agent in available_agents:
            score = await self._score_agent_for_task(agent, {
                'required_skills': required_skills,
                'urgency': task_analysis.get('urgency', 'medium')
            })
            
            scored_agents.append({
                'agent': agent,
                'score': score
            })
        
        # Sort by score and return top candidates
        scored_agents.sort(key=lambda x: x['score'], reverse=True)
        
        # Return selected agents (limit to reasonable number)
        max_agents = min(len(scored_agents), 5)  # Limit to 5 agents
        return [sc['agent'] for sc in scored_agents[:max_agents]]
    
    async def _score_agent_for_task(
        self, agent: Dict[str, Any], task_requirements: Dict[str, Any]
    ) -> float:
        """Score an agent for a specific task"""
        
        score = 0.0
        
        # Authority score (40% weight)
        required_auth = task_requirements.get('min_authority_level', 1)
        agent_auth = agent.get('authority_level', 1)
        authority_score = min(agent_auth / required_auth, 1.0) * 40
        
        # Skill match score (60% weight)
        required_skills = task_requirements.get('required_skills', [])
        agent_skills = agent.get('skill_profile', {}).get('core_competencies', [])
        skill_matches = len(set(required_skills) & set(agent_skills))
        skill_score = (skill_matches / max(len(required_skills), 1)) * 60
        
        # Availability score (bonus)
        availability_bonus = 10 if agent.get('status') == StaffAgentStatus.READY else 0
        
        total_score = authority_score + skill_score + availability_bonus
        
        return total_score