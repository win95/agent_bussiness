# agents/unified_agent_manager.py
"""
Unified Agent Manager consolidating all agent management functionality.
Intelligently selects between OGM-based and fallback implementations.
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid

from ..shared.base_manager import BaseManager
from ..shared.fallback_manager import unified_fallback_manager


class UnifiedAgentManager(BaseManager):
    """
    Single, unified agent manager replacing all multiple implementations.
    Provides intelligent backend selection with automatic fallback capabilities.
    """
    
    def __init__(self):
        super().__init__()
        self._ogm_manager = None
        self._fallback_manager = unified_fallback_manager
        self._use_ogm = False
        self._initialized = False
    
    async def initialize(self) -> bool:
        """Initialize with intelligent backend selection"""
        try:
            # Try OGM-based management first
            from ..core.hybrid_graph_service import hybrid_graph_service
            from ..agents.database import AIAgent
            
            self._ogm_manager = hybrid_graph_service
            await self._ogm_manager.initialize()
            self._use_ogm = True
            self._available = True
            self._initialized = True
            self.logger.info("Unified Agent Manager initialized with OGM backend")
            return True
            
        except ImportError as e:
            self.logger.warning(f"OGM not available, using fallback: {e}")
            self._use_ogm = False
            return await self._fallback_manager.initialize()
    
    def _ensure_initialized(self):
        """Ensure manager is initialized"""
        if not self._initialized:
            raise RuntimeError("UnifiedAgentManager not initialized. Call initialize() first.")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check manager health with backend status"""
        if self._use_ogm and self._ogm_manager:
            ogm_health = await self._ogm_manager.health_check()
            return {
                "backend": "ogm",
                "ogm_available": True,
                "fallback_available": True,
                "overall_status": "healthy" if self._initialized else "not_initialized",
                "initialized": self._initialized,
                "available": self._available
            }
        else:
            fallback_health = await self._fallback_manager.health_check()
            return {
                "backend": "fallback",
                "ogm_available": False,
                "fallback_available": True,
                "overall_status": "healthy" if self._initialized else "not_initialized",
                "initialized": self._initialized,
                "available": self._available
            }
    
    async def shutdown(self) -> None:
        """Gracefully shutdown all backends"""
        try:
            if self._ogm_manager:
                await self._ogm_manager.shutdown()
        except Exception as e:
            self.logger.error(f"Error shutting down OGM manager: {e}")
        
        try:
            await self._fallback_manager.shutdown()
        except Exception as e:
            self.logger.error(f"Error shutting down fallback manager: {e}")
        
        self._initialized = False
        self._available = False
        self.logger.info("Unified Agent Manager shutdown")
    
    # Agent Management Operations
    async def find_ready_agents(self, group: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Find ready agents using appropriate backend"""
        self._ensure_initialized()
        
        if self._use_ogm and self._ogm_manager:
            try:
                return await self._ogm_manager.find_ready_agents(group, limit)
            except Exception as e:
                self.logger.warning(f"OGM agent search failed, using fallback: {e}")
                return await self._fallback_manager.find_ready_agents(group, limit)
        else:
            return await self._fallback_manager.find_ready_agents(group, limit)
    
    async def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get agent by ID using appropriate backend"""
        self._ensure_initialized()
        
        if self._use_ogm and self._ogm_manager:
            try:
                return await self._ogm_manager.get_agent(agent_id)
            except Exception as e:
                self.logger.warning(f"OGM get agent failed, using fallback: {e}")
                return await self._fallback_manager.get_agent(agent_id)
        else:
            return await self._fallback_manager.get_agent(agent_id)
    
    async def assign_agent_to_task(self, agent_id: str, task_id: str) -> bool:
        """Assign agent to task using appropriate backend"""
        self._ensure_initialized()
        
        if self._use_ogm and self._ogm_manager:
            try:
                return await self._ogm_manager.assign_agent_to_task(agent_id, task_id)
            except Exception as e:
                self.logger.warning(f"OGM assignment failed, using fallback: {e}")
                return await self._fallback_manager.assign_agent_to_task(agent_id, task_id)
        else:
            return await self._fallback_manager.assign_agent_to_task(agent_id, task_id)
    
    async def update_agent_status(self, agent_id: str, status: str) -> bool:
        """Update agent status using appropriate backend"""
        self._ensure_initialized()
        
        if self._use_ogm and self._ogm_manager:
            try:
                return await self._ogm_manager.update_agent_status(agent_id, status)
            except Exception as e:
                self.logger.warning(f"OGM status update failed, using fallback: {e}")
                return await self._fallback_manager.update_agent_status(agent_id, status)
        else:
            return await self._fallback_manager.update_agent_status(agent_id, status)
    
    async def create_agent(self, name: str, group_names: List[str], permissions: List[str]) -> str:
        """Create new agent using appropriate backend"""
        self._ensure_initialized()
        
        if self._use_ogm and self._ogm_manager:
            try:
                return await self._ogm_manager.create_agent(name, group_names, permissions)
            except Exception as e:
                self.logger.warning(f"OGM agent creation failed, using fallback: {e}")
                return await self._fallback_manager.create_agent(name, group_names, permissions)
        else:
            return await self._fallback_manager.create_agent(name, group_names, permissions)
    
    # Additional helper methods
    async def get_agent_statistics(self) -> Dict[str, Any]:
        """Get comprehensive agent statistics"""
        self._ensure_initialized()
        
        if self._use_ogm and self._ogm_manager:
            try:
                return await self._ogm_manager.get_agent_statistics()
            except Exception as e:
                self.logger.warning(f"OGM statistics failed, using fallback: {e}")
                return {
                    "total_agents": len(unified_fallback_manager._mock_agents),
                    "ready_agents": len([a for a in unified_fallback_manager._mock_agents.values() if a["status"] == "ready"]),
                    "busy_agents": len([a for a in unified_fallback_manager._mock_agents.values() if a["status"] == "busy"]),
                    "backend": "fallback_with_ogm_error"
                }
        else:
            return {
                "total_agents": len(unified_fallback_manager._mock_agents),
                "ready_agents": len([a for a in unified_fallback_manager._mock_agents.values() if a["status"] == "ready"]),
                "busy_agents": len([a for a in unified_fallback_manager._mock_agents.values() if a["status"] == "busy"]),
                "backend": "fallback"
            }
    
    async def get_agent_workload(self) -> Dict[str, Any]:
        """Get current workload distribution across agents"""
        stats = await self.get_agent_statistics()
        return {
            "total_capacity": stats["total_agents"],
            "utilized_capacity": stats["busy_agents"],
            "utilization_rate": stats["busy_agents"] / max(stats["total_agents"], 1),
            "available_capacity": stats["ready_agents"],
            "timestamp": datetime.utcnow().isoformat()
        }


# Global unified instance for backward compatibility
unified_agent_manager = UnifiedAgentManager()