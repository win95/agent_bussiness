"""
Enhanced Agent Manager with Fallback Support
Provides agent management with graceful fallback to simple agent manager when OGM is not available
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import asyncio

logger = logging.getLogger(__name__)

class EnhancedAgentManager:
    """Enhanced agent manager with fallback support"""
    
    def __init__(self):
        self.ogm_manager = None
        self.simple_manager = None
        self.using_fallback = False
        self._initialize_managers()
    
    def _initialize_managers(self):
        """Initialize both OGM and fallback managers"""
        try:
            # Try to initialize OGM manager
            from agents.agent_manager import agent_manager as ogm_manager
            self.ogm_manager = ogm_manager
            logger.info("OGM agent manager loaded successfully")
        except ImportError as e:
            logger.warning(f"OGM manager not available: {e}")
            self.ogm_manager = None
        
        # Initialize fallback simple manager
        try:
            from agents.simple_agent_manager import agent_manager as simple_manager
            self.simple_manager = simple_manager
            logger.info("Fallback simple agent manager loaded successfully")
        except ImportError as e:
            logger.error(f"Failed to load fallback manager: {e}")
            self.simple_manager = None
        
        # Determine which manager to use
        if self.ogm_manager:
            self.using_fallback = False
            self.current_manager = self.ogm_manager
            try:
                # Try to initialize OGM if not already done
                if hasattr(self.ogm_manager, 'initialize'):
                    asyncio.create_task(self.ogm_manager.initialize())
            except Exception as e:
                logger.warning(f"Failed to initialize OGM: {e}")
                self.using_fallback = True
                self.current_manager = self.simple_manager
        elif self.simple_manager:
            self.using_fallback = True
            self.current_manager = self.simple_manager
        else:
            logger.error("No agent manager available!")
            self.current_manager = None
            self.using_fallback = False
    
    async def find_ready_agents(self, group: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Find ready agents in specific group"""
        if not self.current_manager:
            logger.error("No agent manager available")
            return []
        
        try:
            if hasattr(self.current_manager, 'find_ready_agents'):
                agents = await self.current_manager.find_ready_agents(group, limit)
                
                # Enhance with metadata for debugging
                enhanced_agents = []
                for agent in agents:
                    enhanced_agent = agent.copy()
                    enhanced_agent.update({
                        'manager_type': 'ogm' if not self.using_fallback else 'fallback',
                        'available_at': datetime.utcnow().isoformat(),
                        'capabilities': self._get_agent_capabilities(agent.get('group_names', [])),
                        'health_status': 'ready'
                    })
                    enhanced_agents.append(enhanced_agent)
                
                logger.info(f"Found {len(enhanced_agents)} ready agents for group {group}")
                return enhanced_agents
            else:
                # Fallback method for simple manager
                return await self._fallback_find_agents(group, limit)
        except Exception as e:
            logger.error(f"Failed to find ready agents: {e}")
            return []
    
    async def _fallback_find_agents(self, group: str, limit: int) -> List[Dict[str, Any]]:
        """Fallback method for finding agents without full OGM"""
        # Map group names to agent types
        group_mapping = {
            'front_desk': 'FD',
            'housekeeping': 'HK', 
            'maintenance': 'MT',
            'food_beverage': 'FB',
            'management': 'MG',
            'security': 'SEC',
            'spa_wellness': 'SPA'
        }
        
        agent_type = group_mapping.get(group, 'AUTO')
        
        # Use simple manager if available
        if self.simple_manager:
            agents = await self.simple_manager.find_ready_agents(group, limit)
            logger.info(f"Using fallback agents: {len(agents)} for group {group}")
            return agents
        
        # Return mock agents as last resort
        logger.warning(f"Using mock agents for group {group} - no agent manager available")
        return [
            {
                'id': f'agent_{agent_type.lower()}_{uuid.uuid4().hex[:8]}',
                'name': f'{self._get_agent_name(agent_type)} Agent',
                'status': 'ready',
                'group_names': [group] if group != 'all' else list(group_mapping.keys()),
                'capabilities': self._get_mock_capabilities(agent_type),
                'manager_type': 'mock',
                'available_at': datetime.utcnow().isoformat(),
                'health_status': 'ready'
            }
            for _ in range(min(limit, 3))
        ]
    
    async def assign_agent_to_task(self, agent_id: str, task_id: str, task_info: Dict[str, Any] = None) -> bool:
        """Assign task to agent"""
        if not self.current_manager:
            logger.error("No agent manager available for task assignment")
            return False
        
        try:
            # Add metadata to task info
            if task_info:
                task_info.update({
                    'assigned_at': datetime.utcnow().isoformat(),
                    'manager_type': 'ogm' if not self.using_fallback else 'fallback'
                })
            
            if hasattr(self.current_manager, 'assign_agent_to_task'):
                success = await self.current_manager.assign_agent_to_task(agent_id, task_id)
                logger.info(f"Task {task_id} assigned to agent {agent_id} using {type(self.current_manager).__name__}")
                return success
            else:
                # Fallback implementation
                logger.info(f"Using fallback task assignment for agent {agent_id}")
                return await self._fallback_assign_task(agent_id, task_id, task_info)
        except Exception as e:
            logger.error(f"Failed to assign task {task_id} to agent {agent_id}: {e}")
            return False
    
    async def _fallback_assign_task(self, agent_id: str, task_id: str, task_info: Dict[str, Any] = None) -> bool:
        """Fallback task assignment using simple storage"""
        if self.simple_manager:
            return await self.simple_manager.assign_agent_to_task(agent_id, task_id, task_info)
        
        # Mock assignment as last resort
        logger.warning(f"Mock task assignment: task {task_id} to agent {agent_id}")
        return True
    
    async def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get agent information"""
        if not self.current_manager:
            return None
        
        try:
            if hasattr(self.current_manager, 'get_agent'):
                agent = await self.current_manager.get_agent(agent_id)
                if agent:
                    agent['manager_type'] = 'ogm' if not self.using_fallback else 'fallback'
                return agent
            else:
                return await self._fallback_get_agent(agent_id)
        except Exception as e:
            logger.error(f"Failed to get agent {agent_id}: {e}")
            return None
    
    async def _fallback_get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Fallback agent retrieval"""
        if not self.simple_manager:
            return None
        
        agent = await self.simple_manager.get_agent(agent_id)
        if agent:
            agent['manager_type'] = 'fallback'
        return agent
    
    def _get_agent_capabilities(self, group_names: List[str]) -> List[str]:
        """Map group names to capabilities"""
        capability_map = {
            'front_desk': ['check_in', 'check_out', 'reservations', 'concierge'],
            'housekeeping': ['room_cleaning', 'amenities', 'maintenance_coordination'],
            'maintenance': ['repairs', 'technical_support', 'equipment_maintenance'],
            'food_beverage': ['room_service', 'restaurant_service', 'catering', 'dietary_accommodation'],
            'management': ['oversight', 'coordination', 'problem_resolution', 'staff_management'],
            'security': ['security_patrol', 'emergency_response', 'access_control', 'safety_monitoring'],
            'spa_wellness': ['treatments', 'appointments', 'wellness_consultation', 'massage_therapy']
        }
        
        capabilities = set()
        for group_name in group_names:
            capabilities.update(capability_map.get(group_name, []))
        
        return list(capabilities)
    
    def _get_agent_name(self, agent_type: str) -> str:
        """Get display name for agent type"""
        name_map = {
            'FD': 'Front Desk',
            'HK': 'Housekeeping', 
            'MT': 'Maintenance',
            'FB': 'Food & Beverage',
            'MG': 'Management',
            'SEC': 'Security',
            'SPA': 'Spa & Wellness',
            'AUTO': 'Auto-Detect'
        }
        
        return name_map.get(agent_type, 'Agent')
    
    def _get_mock_capabilities(self, agent_type: str) -> List[str]:
        """Get mock capabilities for agent type"""
        mock_capabilities = {
            'FD': ['check_in', 'check_out', 'reservations', 'guest_services'],
            'HK': ['room_cleaning', 'amenities', 'guest_requests'],
            'MT': ['basic_repairs', 'emergency_maintenance'],
            'FB': ['room_service', 'basic_orders'],
            'MG': ['oversight', 'coordination'],
            'SEC': ['basic_security', 'emergency_response'],
            'SPA': ['appointments', 'basic_treatments']
        }
        
        return mock_capabilities.get(agent_type, ['general_assistance'])
    
    async def get_manager_status(self) -> Dict[str, Any]:
        """Get current manager status and health"""
        status = {
            'manager_type': type(self.current_manager).__name__ if self.current_manager else 'None',
            'using_fallback': self.using_fallback,
            'ogm_available': self.ogm_manager is not None,
            'simple_manager_available': self.simple_manager is not None,
            'current_manager': 'operational' if self.current_manager else 'unavailable',
            'agents_total': 0,
            'agents_ready': 0
        }
        
        if self.current_manager:
            try:
                # Try to get agent count and status
                agents = await self.current_manager.list_agents() if hasattr(self.current_manager, 'list_agents') else []
                status.update({
                    'agents_total': len(agents),
                    'agents_ready': len([a for a in agents if a.get('status') == 'ready'])
                })
            except Exception as e:
                logger.warning(f"Failed to get manager status: {e}")
        
        return status
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        return {
            'agent_manager_status': self.get_manager_status(),
            'initialized': self.current_manager is not None,
            'fallback_mode': self.using_fallback,
            'supported_agent_types': ['FD', 'HA', 'MT', 'FB', 'MG', 'SEC', 'SPA'],
            'group_mapping': {
                'front_desk': 'FD',
                'housekeeping': 'HK',
                'maintenance': 'MT',
                'food_beverage': 'FB',
                'management': 'MG',
                'security': 'SEC',
                'spa_wellness': 'SPA'
            },
            'features': {
                'agent_management': True,
                'task_assignment': True,
                'auto_detection': True,
                'fallback_support': True,
                'graceful_degradation': True
            },
            'last_updated': datetime.utcnow().isoformat()
        }


# Global enhanced agent manager instance
enhanced_agent_manager = EnhancedAgentManager()