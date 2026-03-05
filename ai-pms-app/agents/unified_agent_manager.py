"""
Unified Agent Manager consolidating all agent management functionality.
Intelligently selects between OGM-based and fallback implementations.
"""

from datetime import datetime, timezone
from typing import Any

from shared.base_manager import BaseManager
from shared.fallback_manager import UnifiedFallbackManager, unified_fallback_manager


class UnifiedAgentManager(BaseManager):
    """
    Single, unified agent manager replacing all multiple implementations.
    Provides intelligent backend selection with automatic fallback capabilities.
    """

    _ogm_manager: Any | None
    _fallback_manager: UnifiedFallbackManager
    _use_ogm: bool

    def __init__(self) -> None:
        super().__init__()
        self._ogm_manager = None
        self._fallback_manager = unified_fallback_manager
        self._use_ogm = False

    async def initialize(self) -> bool:
        """Initialize with intelligent backend selection"""
        try:
            from core.falkordb_ogm import falkordb_manager

            self._ogm_manager = falkordb_manager
            await self._ogm_manager.initialize()
            self._use_ogm = True
            self._available = True
            self._initialized = True
            self.logger.info("Unified Agent Manager initialized with FalkorDB backend")
            return True

        except Exception as e:
            self.logger.warning(f"FalkorDB not available, using fallback: {e}")
            self._use_ogm = False
            result = await self._fallback_manager.initialize()
            if result:
                self._available = True
                self._initialized = True
            return result

    def _ensure_initialized(self) -> None:
        """Ensure manager is initialized"""
        if not self._initialized:
            raise RuntimeError("UnifiedAgentManager not initialized. Call initialize() first.")

    async def health_check(self) -> dict[str, Any]:
        """Check manager health with backend status"""
        if self._use_ogm and self._ogm_manager:
            await self._ogm_manager.health_check()
            return {
                "backend": "ogm",
                "ogm_available": True,
                "fallback_available": True,
                "overall_status": "healthy" if self._initialized else "not_initialized",
                "initialized": self._initialized,
                "available": self._available,
            }
        else:
            await self._fallback_manager.health_check()
            return {
                "backend": "fallback",
                "ogm_available": False,
                "fallback_available": True,
                "overall_status": "healthy" if self._initialized else "not_initialized",
                "initialized": self._initialized,
                "available": self._available,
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

    async def find_ready_agents(self, group: str, limit: int = 5) -> list[dict[str, Any]]:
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

    async def get_agent(self, agent_id: str) -> dict[str, Any] | None:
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

    async def create_agent(self, name: str, group_names: list[str], permissions: list[str]) -> str:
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

    async def get_agent_statistics(self) -> dict[str, Any]:
        """Get comprehensive agent statistics"""
        self._ensure_initialized()

        if self._use_ogm and self._ogm_manager:
            try:
                return await self._ogm_manager.get_agent_statistics()
            except Exception as e:
                self.logger.warning(f"OGM statistics failed, using fallback: {e}")
                return {
                    "total_agents": len(unified_fallback_manager._mock_agents),
                    "ready_agents": len(
                        [a for a in unified_fallback_manager._mock_agents.values() if a["status"] == "ready"]
                    ),
                    "busy_agents": len(
                        [a for a in unified_fallback_manager._mock_agents.values() if a["status"] == "busy"]
                    ),
                    "backend": "fallback_with_ogm_error",
                }
        else:
            return {
                "total_agents": len(unified_fallback_manager._mock_agents),
                "ready_agents": len(
                    [a for a in unified_fallback_manager._mock_agents.values() if a["status"] == "ready"]
                ),
                "busy_agents": len(
                    [a for a in unified_fallback_manager._mock_agents.values() if a["status"] == "busy"]
                ),
                "backend": "fallback",
            }

    async def get_agent_workload(self) -> dict[str, Any]:
        """Get current workload distribution across agents"""
        stats = await self.get_agent_statistics()
        return {
            "total_capacity": stats["total_agents"],
            "utilized_capacity": stats["busy_agents"],
            "utilization_rate": stats["busy_agents"] / max(stats["total_agents"], 1),
            "available_capacity": stats["ready_agents"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


unified_agent_manager = UnifiedAgentManager()
agent_manager = unified_agent_manager
