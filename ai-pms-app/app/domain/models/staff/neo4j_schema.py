"""
Neo4j schema extensions for department-based staff relationships
This extends the existing agent management system with comprehensive staff organizational patterns
"""
from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class RelationshipType(str, Enum):
    """Relationship types for staff organizational graph"""
    # Department relationships
    PARENT_DEPT = "PARENT_DEPARTMENT"
    CHILD_DEPT = "CHILD_DEPARTMENT"
    DEPT_HEAD = "DEPARTMENT_HEAD"
    ASSISTANT_HEAD = "ASSISTANT_DEPARTMENT_HEAD"
    
    # Employee relationships  
    EMPLOYEE_OF = "EMPLOYEE_OF"
    REPORTS_TO = "REPORTS_TO"
    SUPERVISES = "SUPERVISES"
    MENTORS = "MENTORS"
    MENTEE_OF = "MENTEE_OF"
    
    # Team relationships
    TEAM_MEMBER = "TEAM_MEMBER"
    TEAM_LEAD = "TEAM_LEAD"
    COLLABORATES_WITH = "COLLABORATES_WITH"
    
    # Skill relationships
    HAS_SKILL = "HAS_SKILL"
    CERTIFIED_IN = "CERTIFIED_IN"
    SPECIALIZES_IN = "SPECIALIZES_IN"
    EXPERIENCED_IN = "EXPERIENCED_IN"
    
    # Performance relationships
    METRICS = "PERFORMANCE_METRICS"
    RATING = "PERFORMANCE_RATING"
    FEEDBACK = "PERFORMANCE_FEEDBACK"
    
    # Assignment relationships
    ASSIGNED_TO = "ASSIGNED_TO"
    CURRENTLY_WORKING_ON = "CURRENTLY_WORKING_ON"
    COMPLETED_TASK = "COMPLETED_TASK"
    
    # Event relationships
    PARTICIPATED_IN = "PARTICIPATED_IN"
    ATTENDED = "ATTENDED"
    SCHEDULED_FOR = "SCHEDULED_FOR"

class NodeLabel(str, Enum):
    """Node labels for staff organizational graph"""
    # Base nodes
    EMPLOYEE = "Employee"
    DEPARTMENT = "Department"
    SKILL = "Skill"
    CERTIFICATION = "Certification"
    TASK = "Task"
    
    # Specialized nodes
    ROOM = "Room"
    GUEST = "Guest"
    SHIFT = "Shift"
    METRICS = "PerformanceMetrics"
    EVENT = "Event"
    TRAINING = "Training"

class StaffNeo4jManager:
    """
    Neo4j manager for staff organizational relationships
    Extends existing agent management with comprehensive staff patterns
    """
    
    def __init__(self, neo4j_manager):
        self.neo4j = neo4j_manager
        self.logger = logging.getLogger(__name__)
    
    async def create_employee_node(self, employee_data: Dict[str, Any]) -> str:
        """Create employee node with department-specific properties"""
        query = """
        MERGE (e:Employee {employee_id: $employee_id})
        SET e += $properties
        SET e.last_updated = datetime()
        RETURN e.employee_id as id
        """
        
        properties = {
            'employee_id': employee_data['employee_id'],
            'first_name': employee_data['first_name'],
            'last_name': employee_data['last_name'],
            'email': employee_data['email'],
            'phone': employee_data['phone'],
            'department': employee_data['department'],
            'job_title': employee_data['job_title'],
            'employment_status': employee_data.get('employment_status', 'active'),
            'hire_date': employee_data['hire_date'].isoformat() if hasattr(employee_data['hire_date'], 'isoformat') else str(employee_data['hire_date']),
            'efficiency_score': employee_data.get('efficiency_score', 5.0),
            'current_workload': employee_data.get('current_workload', 0),
            'performance_rating': employee_data.get('performance_rating', 3.0),
            'skills': employee_data.get('skills', []),
            'certifications': employee_data.get('certifications', []),
            'full_name': f"{employee_data['first_name']} {employee_data['last_name']}",
            'display_name': employee_data.get('display_name', f"{employee_data['first_name']} {employee_data['last_name']}")
        }
        
        # Add department-specific data
        dept_data = employee_data.get('department_data')
        if dept_data:
            if employee_data['department'] == 'housekeeping':
                properties.update({
                    'expert_room_types': dept_data.get('skills', {}).get('expert_room_types', []),
                    'years_experience': dept_data.get('skills', {}).get('years_experience', 0),
                    'chemical_handling_certified': dept_data.get('skills', {}).get('chemical_handling_certified', False),
                    'recommended_daily_rooms': dept_data.get('recommended_daily_rooms', 12)
                })
            elif employee_data['department'] == 'food_beverage':
                properties.update({
                    'is_service_staff': dept_data.get('is_service_staff', False),
                    'languages_spoken': dept_data.get('skills', {}).get('languages_spoken', []),
                    'years_experience': dept_data.get('skills', {}).get('years_experience', 0),
                    'specialty_areas': dept_data.get('skills', {}).get('specialty_areas', [])
                })
            elif employee_data['department'] == 'front_office':
                properties.update({
                    'languages_spoken': dept_data.get('skills', {}).get('languages_spoken', []),
                    'years_experience': dept_data.get('skills', {}).get('years_experience', 0),
                    'local_knowledge_level': dept_data.get('skills', {}).get('local_knowledge_level', 3.0),
                    'financial_authority_level': dept_data.get('skills', {}).get('financial_authority_level', 0.0)
                })
        
        try:
            result = await self.neo4j.run_query(query, {
                'employee_id': employee_data['employee_id'],
                'properties': properties
            })
            return result[0]['id'] if result else employee_data['employee_id']
        except Exception as e:
            self.logger.error(f"Failed to create employee node: {e}")
            raise
    
    async def create_department_node(self, department_data: Dict[str, Any]) -> str:
        """Create department node with organizational properties"""
        query = """
        MERGE (d:Department {department_id: $department_id})
        SET d += $properties
        SET d.last_updated = datetime()
        RETURN d.department_id as id
        """
        
        properties = {
            'department_id': department_data['department_id'],
            'name': department_data['name'],
            'department_type': department_data['department_type'],
            'status': department_data.get('status', 'active'),
            'budgeted_positions': department_data.get('budgeted_positions', 0),
            'filled_positions': department_data.get('filled_positions', 0),
            'vacant_positions': department_data.get('vacant_positions', 0),
            'efficiency_score': department_data.get('efficiency_score', 5.0),
            'location': department_data.get('location'),
            'display_name': f"🟢 {department_data['name']}" if department_data.get('status') == 'active' else f"🔴 {department_data['name']}"
        }
        
        # Add parent department relationship
        if department_data.get('parent_department_id'):
            query = """
            MERGE (d:Department {department_id: $department_id})
            MERGE (parent:Department {department_id: $parent_id})
            MERGE (parent)-[:CHILD_DEPARTMENT]->(d)
            MERGE (d)-[:PARENT_DEPARTMENT]->(parent)
            SET d += $properties
            SET d.last_updated = datetime()
            RETURN d.department_id as id
            """
        
        try:
            result = await self.neo4j.run_query(query, {
                'department_id': department_data['department_id'],
                'parent_id': department_data.get('parent_department_id'),
                'properties': properties
            })
            return result[0]['id'] if result else department_data['department_id']
        except Exception as e:
            self.logger.error(f"Failed to create department node: {e}")
            raise
    
    async def create_employee_department_relationship(self, employee_id: str, department_id: str):
        """Create EMPLOYEE_OF relationship between employee and department"""
        query = """
        MATCH (e:Employee {employee_id: $employee_id})
        MATCH (d:Department {department_id: $department_id})
        MERGE (e)-[:EMPLOYEE_OF {start_date: $start_date, status: $status}]->(d)
        """
        
        try:
            await self.neo4j.run_query(query, {
                'employee_id': employee_id,
                'department_id': department_id,
                'start_date': datetime.utcnow().isoformat(),
                'status': 'active'
            })
        except Exception as e:
            self.logger.error(f"Failed to create employee-department relationship: {e}")
            raise
    
    async def create_reporting_relationship(self, employee_id: str, supervisor_id: str, relationship_type: str = "REPORTS_TO"):
        """Create reporting relationship between employees"""
        query = f"""
        MATCH (e:Employee {{employee_id: $employee_id}})
        MATCH (s:Employee {{employee_id: $supervisor_id}})
        MERGE (e)-[:{relationship_type} {{start_date: $start_date}}]->(s)
        """
        
        try:
            await self.neo4j.run_query(query, {
                'employee_id': employee_id,
                'supervisor_id': supervisor_id,
                'start_date': datetime.utcnow().isoformat()
            })
        except Exception as e:
            self.logger.error(f"Failed to create reporting relationship: {e}")
            raise
    
    async def create_skill_relationships(self, employee_id: str, skills: List[Dict[str, Any]]):
        """Create skill relationships for employee"""
        query = """
        UNWIND $skills as skill
        MERGE (s:Skill {name: skill.name, category: skill.category})
        MERGE (e:Employee {employee_id: $employee_id})
        MERGE (e)-[:HAS_SKILL {
            level: skill.level,
            years_experience: skill.years_experience,
            certified: skill.certified,
            last_assessed: skill.last_assessed
        }]->(s)
        """
        
        try:
            await self.neo4j.run_query(query, {
                'employee_id': employee_id,
                'skills': skills
            })
        except Exception as e:
            self.logger.error(f"Failed to create skill relationships: {e}")
            raise
    
    async def update_employee_metrics(self, employee_id: str, metrics: Dict[str, Any]):
        """Update employee performance metrics"""
        query = """
        MATCH (e:Employee {employee_id: $employee_id})
        MERGE (e)-[:PERFORMANCE_METRICS]->(m:Metrics {
            date: $date,
            efficiency_score: $efficiency_score,
            performance_rating: $performance_rating,
            workload: $workload,
            tasks_completed: $tasks_completed,
            quality_score: $quality_score,
            customer_satisfaction: $customer_satisfaction
        })
        SET e.efficiency_score = $efficiency_score
        SET e.current_workload = $workload
        SET e.performance_rating = $performance_rating
        SET e.last_updated = datetime()
        """
        
        try:
            await self.neo4j.run_query(query, {
                'employee_id': employee_id,
                'date': datetime.utcnow().isoformat(),
                'efficiency_score': metrics.get('efficiency_score', 0),
                'performance_rating': metrics.get('performance_rating', 0),
                'workload': metrics.get('workload', 0),
                'tasks_completed': metrics.get('tasks_completed', 0),
                'quality_score': metrics.get('quality_score', 0),
                'customer_satisfaction': metrics.get('customer_satisfaction', 0)
            })
        except Exception as e:
            self.logger.error(f"Failed to update employee metrics: {e}")
            raise
    
    async def get_department_employees(self, department_id: str) -> List[Dict[str, Any]]:
        """Get all employees in a department with their relationships"""
        query = """
        MATCH (d:Department {department_id: $department_id})
        MATCH (e:Employee)-[:EMPLOYEE_OF]->(d)
        OPTIONAL MATCH (e)-[:REPORTS_TO]->(supervisor:Employee)
        OPTIONAL MATCH (subordinate:Employee)-[:REPORTS_TO]->(e)
        OPTIONAL MATCH (e)-[:HAS_SKILL]->(s:Skill)
        RETURN e, supervisor, count(subordinate) as direct_reports, collect(s.name) as skills
        ORDER BY e.last_name, e.first_name
        """
        
        try:
            result = await self.neo4j.run_query(query, {'department_id': department_id})
            return result
        except Exception as e:
            self.logger.error(f"Failed to get department employees: {e}")
            raise
    
    async def find_available_employees(self, department: str = None, skills: List[str] = None, 
                                   max_workload: int = None) -> List[Dict[str, Any]]:
        """Find available employees based on criteria"""
        query_parts = []
        params = {}
        
        base_query = """
        MATCH (e:Employee)
        WHERE e.employment_status = 'active'
        """
        
        if department:
            query_parts.append("e.department = $department")
            params['department'] = department
        
        if skills:
            query_parts.append("""
                (e)-[:HAS_SKILL]->(s:Skill)
                WHERE s.name IN $skills
            """)
            params['skills'] = skills
        
        if max_workload:
            query_parts.append("e.current_workload <= $max_workload")
            params['max_workload'] = max_workload
        
        if query_parts:
            base_query += " AND " + " AND ".join(query_parts)
        
        base_query += """
        OPTIONAL MATCH (e)-[:HAS_SKILL]->(s:Skill)
        OPTIONAL MATCH (e)-[:EMPLOYEE_OF]->(d:Department)
        RETURN e, d.name as department_name, collect(s.name) as skills
        ORDER BY e.efficiency_score DESC, e.current_workload ASC
        LIMIT 20
        """
        
        try:
            result = await self.neo4j.run_query(base_query, params)
            return result
        except Exception as e:
            self.logger.error(f"Failed to find available employees: {e}")
            raise
    
    async def get_employee_collaboration_network(self, employee_id: str) -> Dict[str, Any]:
        """Get collaboration network for an employee"""
        query = """
        MATCH (e:Employee {employee_id: $employee_id})
        MATCH (e)-[:EMPLOYEE_OF]->(d:Department)
        OPTIONAL MATCH (e)-[:REPORTS_TO]->(supervisor:Employee)
        OPTIONAL MATCH (subordinate:Employee)-[:REPORTS_TO]->(e)
        OPTIONAL MATCH (e)-[:EMPLOYEE_OF]->(d:Department)<-[:EMPLOYEE_OF]-(colleague:Employee)
        WHERE colleague.employee_id <> $employee_id
        OPTIONAL MATCH (colleague)-[:REPORTS_TO]->(colleague_supervisor:Employee)
        RETURN e, d, supervisor, collect(DISTINCT subordinate) as subordinates, 
               collect(DISTINCT colleague) as colleagues, 
               collect(DISTINCT colleague_supervisor) as colleague_supervisors
        """
        
        try:
            result = await self.neo4j.run_query(query, {'employee_id': employee_id})
            return result[0] if result else None
        except Exception as e:
            self.logger.error(f"Failed to get collaboration network: {e}")
            raise
    
    async def create_team_structure(self, team_data: Dict[str, Any]):
        """Create team structure with team lead and members"""
        query = """
        MATCH (lead:Employee {employee_id: $team_lead_id})
        UNWIND $member_ids as member_id
        MATCH (member:Employee {employee_id: member_id})
        MERGE (lead)-[:TEAM_LEAD {team_id: $team_id, start_date: $start_date}]->(member)
        MERGE (member)-[:TEAM_MEMBER {team_id: $team_id, start_date: $start_date}]->(lead)
        """
        
        try:
            await self.neo4j.run_query(query, {
                'team_lead_id': team_data['team_lead_id'],
                'member_ids': team_data['member_ids'],
                'team_id': team_data['team_id'],
                'start_date': datetime.utcnow().isoformat()
            })
        except Exception as e:
            self.logger.error(f"Failed to create team structure: {e}")
            raise

# Export the manager and enums
__all__ = [
    'StaffNeo4jManager',
    'RelationshipType',
    'NodeLabel'
]