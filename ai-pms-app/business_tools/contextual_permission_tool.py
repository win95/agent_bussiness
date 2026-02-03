"""
Dynamic Role Assignment and Context-Aware Permissions

Provides intelligent role assignment based on context, time, location,
and dynamic conditions. Includes automatic role elevation/degradation
and contextual permission evaluation.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union, Set, Tuple
from enum import Enum
from pydantic import BaseModel, Field, validator

from app.agents.database import AIAgent
from app.core.neo4j_db import neo4j_manager
from business_tools.role_management_tool import (
    RoleManagementTool,
    Role, Permission, ResourceType, PermissionType, RoleType
)
from core.langchain_compat import tool, warn_if_unavailable

logger = logging.getLogger(__name__)

class ContextType(str, Enum):
    """Types of context for role evaluation"""
    TIME = "time"
    LOCATION = "location"
    EMERGENCY = "emergency"
    WORKLOAD = "workload"
    SKILLS = "skills"
    DEPARTMENT = "department"
    TENANT = "tenant"
    GUEST_SITUATION = "guest_situation"
    SYSTEM_STATUS = "system_status"

class TriggerType(str, Enum):
    """Types of triggers for dynamic role changes"""
    TIME_BASED = "time_based"
    EVENT_BASED = "event_based"
    CONDITION_BASED = "condition_based"
    WORKLOAD_BASED = "workload_based"
    EMERGENCY_BASED = "emergency_based"
    LOCATION_BASED = "location_based"

class RoleElevationRule(BaseModel):
    """Rule for automatic role elevation"""
    rule_id: str
    name: str
    description: str
    trigger_type: TriggerType
    trigger_conditions: Dict[str, Any]
    target_role_id: str
    source_role_ids: List[str]
    duration: Optional[timedelta] = None  # How long elevation lasts
    auto_revert: bool = True
    conditions_met: bool = False
    last_triggered: Optional[datetime] = None
    created_by: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ContextCondition(BaseModel):
    """Context condition for permission evaluation"""
    condition_id: str
    context_type: ContextType
    condition_data: Dict[str, Any]
    operator: str  # eq, ne, gt, lt, in, contains, regex
    value: Union[str, int, float, bool, List, Dict]
    weight: float = 1.0  # Importance weight in decision
    is_active: bool = True

class DynamicRoleAssignment(BaseModel):
    """Dynamic role assignment based on context"""
    assignment_id: str
    agent_id: str
    base_role_id: str
    contextual_roles: List[Dict[str, Any]]  # role_id, reason, expires_at
    context_data: Dict[str, Any]
    evaluation_score: float
    expires_at: Optional[datetime] = None
    reevaluation_interval: timedelta = timedelta(minutes=15)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class PermissionContext(BaseModel):
    """Enhanced context for permission evaluation"""
    base_context: Dict[str, Any]
    temporal_context: Dict[str, Any]
    location_context: Dict[str, Any]
    workload_context: Dict[str, Any]
    emergency_context: Dict[str, Any]
    business_context: Dict[str, Any]
    system_context: Dict[str, Any]
    evaluation_time: datetime = Field(default_factory=datetime.utcnow)

class ContextualPermissionTool:
    """Advanced contextual permission and dynamic role management"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.role_manager = RoleManagementTool()
    
    async def create_elevation_rule(
        self,
        name: str,
        description: str,
        trigger_type: TriggerType,
        trigger_conditions: Dict[str, Any],
        target_role_id: str,
        source_role_ids: List[str],
        duration: Optional[timedelta] = None,
        auto_revert: bool = True,
        created_by: str = "system"
    ) -> RoleElevationRule:
        """Create a new role elevation rule"""
        
        rule_id = f"elev_rule_{int(datetime.utcnow().timestamp())}"
        
        # Validate roles exist
        await self._validate_roles_exist([target_role_id] + source_role_ids)
        
        rule = RoleElevationRule(
            rule_id=rule_id,
            name=name,
            description=description,
            trigger_type=trigger_type,
            trigger_conditions=trigger_conditions,
            target_role_id=target_role_id,
            source_role_ids=source_role_ids,
            duration=duration,
            auto_revert=auto_revert,
            created_by=created_by
        )
        
        await self._store_elevation_rule(rule)
        
        self.logger.info(f"Created elevation rule: {rule_id} - {name}")
        
        return rule
    
    async def _validate_roles_exist(self, role_ids: List[str]):
        """Validate that all roles exist"""
        
        async with neo4j_manager.get_session() as session:
            for role_id in role_ids:
                result = await session.run(
                    "MATCH (r:Role {id: $role_id}) RETURN count(r) as count",
                    role_id=role_id
                )
                data = await result.single()
                if not data or data['count'] == 0:
                    raise ValueError(f"Role {role_id} does not exist")
    
    async def _store_elevation_rule(self, rule: RoleElevationRule):
        """Store elevation rule in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (r:ElevationRule {
                    id: $rule_id,
                    name: $name,
                    description: $description,
                    trigger_type: $trigger_type,
                    trigger_conditions: $trigger_conditions,
                    target_role_id: $target_role_id,
                    source_role_ids: $source_role_ids,
                    duration: $duration,
                    auto_revert: $auto_revert,
                    conditions_met: $conditions_met,
                    last_triggered: $last_triggered,
                    created_by: $created_by,
                    is_active: $is_active,
                    created_at: datetime($created_at)
                })
            """, 
                rule_id=rule.rule_id,
                name=rule.name,
                description=rule.description,
                trigger_type=rule.trigger_type.value,
                trigger_conditions=rule.trigger_conditions,
                target_role_id=rule.target_role_id,
                source_role_ids=rule.source_role_ids,
                duration=rule.duration.total_seconds() if rule.duration else None,
                auto_revert=rule.auto_revert,
                conditions_met=rule.conditions_met,
                last_triggered=rule.last_triggered.isoformat() if rule.last_triggered else None,
                created_by=rule.created_by,
                is_active=rule.is_active,
                created_at=rule.created_at.isoformat()
            )
    
    async def evaluate_agent_context(
        self,
        agent_id: str,
        resource_type: ResourceType,
        action: PermissionType,
        context_data: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """Evaluate agent's context and determine if role elevation is needed"""
        
        # Build comprehensive context
        permission_context = await self._build_permission_context(
            agent_id, context_data
        )
        
        # Check for role elevation triggers
        elevation_decisions = await self._check_elevation_triggers(
            agent_id, permission_context, resource_type, action
        )
        
        # Evaluate contextual permissions
        permission_result = await self._evaluate_contextual_permissions(
            agent_id, resource_type, action, permission_context
        )
        
        # Apply contextual roles if needed
        if elevation_decisions['should_elevate']:
            await self._apply_contextual_roles(
                agent_id, elevation_decisions['elevated_roles'], permission_context
            )
        
        return permission_result['allowed'], {
            'context': permission_context.model_dump(),
            'elevation_decisions': elevation_decisions,
            'permission_result': permission_result
        }
    
    async def _build_permission_context(
        self,
        agent_id: str,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> PermissionContext:
        """Build comprehensive permission context for an agent"""
        
        current_time = datetime.utcnow()
        
        # Temporal context
        temporal_context = {
            'hour': current_time.hour,
            'day_of_week': current_time.strftime('%A').lower(),
            'day_of_month': current_time.day,
            'month': current_time.month,
            'year': current_time.year,
            'is_weekend': current_time.weekday() >= 5,
            'is_business_hours': 9 <= current_time.hour <= 17,
            'is_night_shift': current_time.hour >= 22 or current_time.hour <= 6
        }
        
        # Location context (would integrate with location services)
        location_context = await self._get_agent_location_context(agent_id)
        
        # Workload context
        workload_context = await self._get_agent_workload_context(agent_id)
        
        # Emergency context
        emergency_context = await self._get_emergency_context()
        
        # Business context
        business_context = await self._get_business_context()
        
        # System context
        system_context = await self._get_system_context()
        
        return PermissionContext(
            base_context=additional_context or {},
            temporal_context=temporal_context,
            location_context=location_context,
            workload_context=workload_context,
            emergency_context=emergency_context,
            business_context=business_context,
            system_context=system_context,
            evaluation_time=current_time
        )
    
    async def _get_agent_location_context(self, agent_id: str) -> Dict[str, Any]:
        """Get agent's location context"""
        
        # This would integrate with location tracking systems
        # For now, simulate location data
        return {
            'location': 'front_desk',
            'department': 'reception',
            'floor': 'lobby',
            'building': 'main_hotel',
            'is_on_site': True,
            'authorized_areas': ['front_desk', 'lobby', 'reception']
        }
    
    async def _get_agent_workload_context(self, agent_id: str) -> Dict[str, Any]:
        """Get agent's current workload context"""
        
        async with neo4j_manager.get_session() as session:
            # Get current task count
            result = await session.run("""
                MATCH (a:Agent {id: $agent_id})-[r:EXECUTING]->(t:Task)
                WHERE r.status = 'in_progress'
                RETURN count(t) as active_tasks
            """, agent_id=agent_id)
            
            data = await result.single()
            active_tasks = data['active_tasks'] if data else 0
            
            # Get today's completed tasks
            today = datetime.utcnow().date()
            result = await session.run("""
                MATCH (a:Agent {id: $agent_id})-[r:EXECUTED]->(t:Task)
                WHERE r.status = 'completed' 
                  AND date(r.completed_at) = date($today)
                RETURN count(t) as completed_today
            """, agent_id=agent_id, today=today.isoformat())
            
            data = await result.single()
            completed_today = data['completed_today'] if data else 0
            
            return {
                'active_tasks': active_tasks,
                'completed_today': completed_today,
                'utilization_rate': min((active_tasks * 20) / 100, 1.0),  # Estimate
                'is_overloaded': active_tasks > 5,
                'performance_today': 'good' if completed_today > 10 else 'average'
            }
    
    async def _get_emergency_context(self) -> Dict[str, Any]:
        """Get current emergency context"""
        
        # This would integrate with emergency systems
        return {
            'emergency_active': False,
            'emergency_type': None,
            'emergency_level': None,
            'affected_areas': [],
            'emergency_roles_active': False
        }
    
    async def _get_business_context(self) -> Dict[str, Any]:
        """Get current business context"""
        
        return {
            'occupancy_rate': 0.75,  # Would get from hotel management
            'is_peak_season': False,
            'is_holiday_period': False,
            'special_events': [],
            'staffing_level': 'normal',
            'business_pressure': 'moderate'
        }
    
    async def _get_system_context(self) -> Dict[str, Any]:
        """Get current system context"""
        
        return {
            'system_load': 0.6,
            'database_status': 'healthy',
            'api_response_time': 120,  # ms
            'external_services_status': 'operational',
            'maintenance_mode': False
        }
    
    async def _check_elevation_triggers(
        self,
        agent_id: str,
        context: PermissionContext,
        resource_type: ResourceType,
        action: PermissionType
    ) -> Dict[str, Any]:
        """Check if any role elevation triggers are met"""
        
        # Get active elevation rules
        rules = await self._get_active_elevation_rules()
        
        triggered_rules = []
        elevated_roles = []
        
        for rule in rules:
            if await self._evaluate_elevation_rule(rule, agent_id, context, resource_type, action):
                triggered_rules.append(rule)
                elevated_roles.append({
                    'role_id': rule.target_role_id,
                    'rule_id': rule.rule_id,
                    'reason': rule.name,
                    'duration': rule.duration,
                    'auto_revert': rule.auto_revert,
                    'expires_at': datetime.utcnow() + rule.duration if rule.duration else None
                })
        
        return {
            'should_elevate': len(triggered_rules) > 0,
            'triggered_rules': [rule.rule_id for rule in triggered_rules],
            'elevated_roles': elevated_roles,
            'evaluation_time': datetime.utcnow().isoformat()
        }
    
    async def _get_active_elevation_rules(self) -> List[RoleElevationRule]:
        """Get all active elevation rules"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (r:ElevationRule {is_active: true})
                RETURN r
            """)
            
            rules = []
            async for record in result:
                rule_data = dict(record["r"])
                # Convert duration back to timedelta
                if rule_data.get('duration'):
                    rule_data['duration'] = timedelta(seconds=rule_data['duration'])
                if rule_data.get('last_triggered'):
                    rule_data['last_triggered'] = datetime.fromisoformat(rule_data['last_triggered'])
                rules.append(RoleElevationRule(**rule_data))
            
            return rules
    
    async def _evaluate_elevation_rule(
        self,
        rule: RoleElevationRule,
        agent_id: str,
        context: PermissionContext,
        resource_type: ResourceType,
        action: PermissionType
    ) -> bool:
        """Evaluate if an elevation rule conditions are met"""
        
        conditions = rule.trigger_conditions
        
        if rule.trigger_type == TriggerType.TIME_BASED:
            return await self._evaluate_time_conditions(conditions, context.temporal_context)
        elif rule.trigger_type == TriggerType.WORKLOAD_BASED:
            return await self._evaluate_workload_conditions(conditions, context.workload_context)
        elif rule.trigger_type == TriggerType.EMERGENCY_BASED:
            return await self._evaluate_emergency_conditions(conditions, context.emergency_context)
        elif rule.trigger_type == TriggerType.LOCATION_BASED:
            return await self._evaluate_location_conditions(conditions, context.location_context)
        elif rule.trigger_type == TriggerType.CONDITION_BASED:
            return await self._evaluate_general_conditions(conditions, context, agent_id, resource_type, action)
        
        return False
    
    async def _evaluate_time_conditions(
        self,
        conditions: Dict[str, Any],
        temporal_context: Dict[str, Any]
    ) -> bool:
        """Evaluate time-based conditions"""
        
        if 'hour_range' in conditions:
            start_hour = conditions['hour_range']['start']
            end_hour = conditions['hour_range']['end']
            current_hour = temporal_context['hour']
            if not (start_hour <= current_hour <= end_hour):
                return False
        
        if 'days_of_week' in conditions:
            allowed_days = conditions['days_of_week']
            current_day = temporal_context['day_of_week']
            if current_day not in allowed_days:
                return False
        
        if 'business_hours_only' in conditions and conditions['business_hours_only']:
            if not temporal_context['is_business_hours']:
                return False
        
        return True
    
    async def _evaluate_workload_conditions(
        self,
        conditions: Dict[str, Any],
        workload_context: Dict[str, Any]
    ) -> bool:
        """Evaluate workload-based conditions"""
        
        if 'min_active_tasks' in conditions:
            if workload_context['active_tasks'] < conditions['min_active_tasks']:
                return False
        
        if 'max_utilization' in conditions:
            if workload_context['utilization_rate'] > conditions['max_utilization']:
                return False
        
        if 'overloaded' in conditions:
            if conditions['overloaded'] != workload_context['is_overloaded']:
                return False
        
        return True
    
    async def _evaluate_emergency_conditions(
        self,
        conditions: Dict[str, Any],
        emergency_context: Dict[str, Any]
    ) -> bool:
        """Evaluate emergency-based conditions"""
        
        if 'emergency_active' in conditions:
            if conditions['emergency_active'] != emergency_context['emergency_active']:
                return False
        
        if 'emergency_type' in conditions:
            if emergency_context['emergency_type'] not in conditions['emergency_type']:
                return False
        
        return True
    
    async def _evaluate_location_conditions(
        self,
        conditions: Dict[str, Any],
        location_context: Dict[str, Any]
    ) -> bool:
        """Evaluate location-based conditions"""
        
        if 'required_location' in conditions:
            if location_context['location'] not in conditions['required_location']:
                return False
        
        if 'authorized_areas' in conditions:
            agent_area = location_context['location']
            if agent_area not in conditions['authorized_areas']:
                return False
        
        return True
    
    async def _evaluate_general_conditions(
        self,
        conditions: Dict[str, Any],
        context: PermissionContext,
        agent_id: str,
        resource_type: ResourceType,
        action: PermissionType
    ) -> bool:
        """Evaluate general conditions"""
        
        for condition_key, condition_value in conditions.items():
            if condition_key == 'resource_type':
                if isinstance(condition_value, list):
                    if resource_type.value not in condition_value:
                        return False
                elif resource_type.value != condition_value:
                    return False
            
            elif condition_key == 'action_type':
                if isinstance(condition_value, list):
                    if action.value not in condition_value:
                        return False
                elif action.value != condition_value:
                    return False
            
            elif condition_key.startswith('context.'):
                context_parts = condition_key.split('.')
                if len(context_parts) == 2:
                    context_type, context_field = context_parts
                    context_data = getattr(context, f"{context_type}_context", {})
                    if context_field not in context_data or context_data[context_field] != condition_value:
                        return False
        
        return True
    
    async def _evaluate_contextual_permissions(
        self,
        agent_id: str,
        resource_type: ResourceType,
        action: PermissionType,
        context: PermissionContext
    ) -> Dict[str, Any]:
        """Evaluate permissions with contextual enhancement"""
        
        # Get base permission decision
        base_decision = await self.role_manager.check_access(
            agent_id, resource_type, action, context.base_context.get('resource_id')
        )
        
        # Apply contextual enhancements
        enhanced_decision = await self._apply_contextual_enhancements(
            base_decision, agent_id, resource_type, action, context
        )
        
        return enhanced_decision
    
    async def _apply_contextual_enhancements(
        self,
        base_decision,
        agent_id: str,
        resource_type: ResourceType,
        action: PermissionType,
        context: PermissionContext
    ) -> Dict[str, Any]:
        """Apply contextual enhancements to permission decisions"""
        
        enhanced_decision = base_decision.model_dump()
        
        # Time-based enhancements
        if not base_decision.allowed and context.temporal_context['is_business_hours']:
            # Allow certain actions during business hours even without explicit permission
            if action in [PermissionType.READ, PermissionType.EXECUTE]:
                if resource_type in [ResourceType.SCHEDULE, ResourceType.WORKLOAD]:
                    enhanced_decision['allowed'] = True
                    enhanced_decision['reason'] += " (granted during business hours)"
        
        # Emergency-based enhancements
        if context.emergency_context['emergency_active']:
            # Grant broader permissions during emergencies
            if not base_decision.allowed:
                if action in [PermissionType.READ, PermissionType.EXECUTE, PermissionType.WRITE]:
                    enhanced_decision['allowed'] = True
                    enhanced_decision['reason'] += " (emergency permissions granted)"
        
        # Workload-based adjustments
        if context.workload_context['is_overloaded'] and action == PermissionType.EXECUTE:
            # Deny new tasks for overloaded agents
            if base_decision.allowed:
                enhanced_decision['allowed'] = False
                enhanced_decision['reason'] = "Access denied: agent is overloaded"
        
        enhanced_decision['contextual_factors'] = {
            'business_hours': context.temporal_context['is_business_hours'],
            'emergency_active': context.emergency_context['emergency_active'],
            'agent_overloaded': context.workload_context['is_overloaded'],
            'enhancement_applied': enhanced_decision['allowed'] != base_decision.allowed
        }
        
        return enhanced_decision
    
    async def _apply_contextual_roles(
        self,
        agent_id: str,
        elevated_roles: List[Dict[str, Any]],
        context: PermissionContext
    ):
        """Apply contextual role elevations to an agent"""
        
        for role_info in elevated_roles:
            # Create temporary role assignment
            assignment_id = f"ctx_assign_{int(datetime.utcnow().timestamp())}_{agent_id}_{role_info['role_id']}"
            
            await self.role_manager.assign_role_to_agent(
                agent_id=agent_id,
                role_id=role_info['role_id'],
                assigned_by="context_system",
                expires_at=role_info.get('expires_at'),
                conditions={
                    'contextual': True,
                    'rule_id': role_info['rule_id'],
                    'reason': role_info['reason']
                },
                context={
                    'evaluation_time': context.evaluation_time.isoformat(),
                    'trigger_type': 'contextual_elevation'
                }
            )
            
            self.logger.info(
                f"Applied contextual role {role_info['role_id']} to agent {agent_id} "
                f"for reason: {role_info['reason']}"
            )
    
    async def cleanup_expired_contextual_roles(self):
        """Clean up expired contextual role assignments"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (a:Agent)-[rel:HAS_ROLE]->(r:Role)
                WHERE rel.conditions IS NOT NULL 
                  AND rel.conditions.contextual = true
                  AND rel.expires_at < datetime()
                SET rel.is_active = false,
                    rel.expired_at = datetime()
                RETURN count(rel) as expired_count
            """)
            
            data = await result.single()
            expired_count = data['expired_count'] if data else 0
            
            if expired_count > 0:
                self.logger.info(f"Cleaned up {expired_count} expired contextual role assignments")
            
            return expired_count

# Initialize the contextual permission tool
contextual_permissions = ContextualPermissionTool()

# Tool definitions for LangChain integration
@tool
async def create_role_elevation_rule(
    name: str,
    description: str,
    trigger_type: str,
    trigger_conditions: Dict[str, Any],
    target_role_id: str,
    source_role_ids: List[str],
    duration_minutes: Optional[int] = None,
    auto_revert: bool = True
) -> Dict[str, Any]:
    """
    Create a rule for automatic role elevation based on context triggers.
    
    Args:
        name: Rule name
        description: Rule description
        trigger_type: Type of trigger (time_based, workload_based, emergency_based, etc.)
        trigger_conditions: Conditions that trigger the elevation
        target_role_id: Role to elevate to
        source_role_ids: Roles that can be elevated
        duration_minutes: How long elevation lasts (None for permanent until manual revert)
        auto_revert: Whether to automatically revert when conditions no longer met
    
    Returns:
        Created elevation rule details
    """
    try:
        trigger_enum = TriggerType(trigger_type)
        duration = timedelta(minutes=duration_minutes) if duration_minutes else None
        
        rule = await contextual_permissions.create_elevation_rule(
            name=name,
            description=description,
            trigger_type=trigger_enum,
            trigger_conditions=trigger_conditions,
            target_role_id=target_role_id,
            source_role_ids=source_role_ids,
            duration=duration,
            auto_revert=auto_revert
        )
        
        return {
            "success": True,
            "rule": rule.model_dump(),
            "rule_id": rule.rule_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to create role elevation rule"}

@tool
async def evaluate_contextual_access(
    agent_id: str,
    resource_type: str,
    action: str,
    context_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Evaluate agent's access with contextual enhancement and automatic role elevation.
    
    Args:
        agent_id: ID of the agent
        resource_type: Type of resource (agent, schedule, workload, skills, etc.)
        action: Action to perform (read, write, delete, execute, admin, etc.)
        context_data: Additional context for the evaluation
    
    Returns:
        Access decision with contextual information
    """
    try:
        resource_enum = ResourceType(resource_type)
        action_enum = PermissionType(action)
        
        allowed, context_info = await contextual_permissions.evaluate_agent_context(
            agent_id=agent_id,
            resource_type=resource_enum,
            action=action_enum,
            context_data=context_data
        )
        
        return {
            "success": True,
            "allowed": allowed,
            "context_info": context_info,
            "agent_id": agent_id,
            "resource_type": resource_type,
            "action": action
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to evaluate contextual access"}

@tool
async def cleanup_expired_contextual_roles() -> Dict[str, Any]:
    """
    Clean up expired contextual role assignments.
    
    Returns:
        Number of expired roles cleaned up
    """
    try:
        expired_count = await contextual_permissions.cleanup_expired_contextual_roles()
        
        return {
            "success": True,
            "expired_count": expired_count,
            "message": f"Cleaned up {expired_count} expired contextual role assignments"
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to cleanup expired contextual roles"}