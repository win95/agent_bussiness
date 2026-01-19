# app/tools/tool_registry.py
"""
ToolRegistry - Centralized registry for all business tools in the hotel-ai system.
Provides singleton pattern for easy access across the application.
Supports registration, retrieval, listing, and reloading of tools.
"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class ToolRegistry:
    """
    Singleton registry for managing business tools.
    All tools are registered at startup and accessed globally.
    """

    _instance: Optional["ToolRegistry"] = None
    _tools: Dict[str, Any] = {}

    def __new__(cls) -> "ToolRegistry":
        """Ensure singleton instance"""
        if cls._instance is None:
            cls._instance = super(ToolRegistry, cls).__new__(cls)
        return cls._instance

    @classmethod
    def register(cls, name: str, tool_instance: Any) -> None:
        """
        Register a tool instance with the given name.
        Warns if name already exists (overwrites).
        """
        if name in cls._tools:
            logger.warning(f"Tool '{name}' already registered and will be overwritten.")

        cls._tools[name] = tool_instance
        logger.info(f"Registered tool: {name} ({type(tool_instance).__name__})")

    @classmethod
    def get(cls, name: str) -> Any:
        """
        Retrieve a registered tool by name.
        Raises ValueError if tool not found.
        """
        if name not in cls._tools:
            available = ", ".join(sorted(cls._tools.keys()))
            raise ValueError(f"Tool '{name}' not found. Available tools: {available}")
        return cls._tools[name]

    @classmethod
    def list_all(cls) -> Dict[str, Any]:
        """Return a copy of all registered tools (for debugging or dashboard)"""
        return cls._tools.copy()

    @classmethod
    def reload(cls) -> None:
        """
        Reload all business tools.
        Useful when switching ERP_TYPE or during development.
        """
        from app.business_tools import (
            ReservationTool,
            RoomTool,
            ClientTool,
            NotificationTool
        )
        from app.agents.agent_manager import agent_manager

        cls._tools.clear()

        cls.register("reservation_tool", ReservationTool())
        cls.register("room_tool", RoomTool())
        cls.register("client_tool", ClientTool())
        cls.register("notification_tool", NotificationTool())
        cls.register("agent_manager", agent_manager)  # Agent manager is also accessible as a tool

        logger.info("Tool registry reloaded successfully")

# Global singleton instance for easy import
tool_registry = ToolRegistry()