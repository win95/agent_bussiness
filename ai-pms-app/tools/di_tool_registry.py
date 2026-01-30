# tools/di_tool_registry.py
"""
Dependency Injection-based Tool Registry
Replaces singleton pattern with DI container for better testability and isolation
"""

import logging
import inspect
from typing import Dict, Any, Optional, Type, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
from abc import ABC, abstractmethod
from core.dependency_injection import BaseService, IService

logger = logging.getLogger(__name__)

@dataclass
class ToolMetadata:
    """Metadata for registered tools"""
    name: str
    instance: Any
    tool_type: Type
    description: Optional[str] = None
    required_methods: Optional[List[str]] = field(default_factory=list)
    is_validated: bool = False
    registered_at: Optional[datetime] = None
    last_validated: Optional[datetime] = None

class IToolRegistry(IService):
    """Interface for tool registry"""
    
    @abstractmethod
    async def register_tool(self, name: str, tool_instance: Any) -> None:
        """Register a tool instance"""
        pass
    
    @abstractmethod
    async def get_tool(self, name: str) -> Any:
        """Get a tool instance by name"""
        pass
    
    @abstractmethod
    async def list_tools(self) -> Dict[str, ToolMetadata]:
        """List all registered tools"""
        pass
    
    @abstractmethod
    async def validate_tool(self, tool_name: str) -> bool:
        """Validate a tool"""
        pass

class DIToolRegistry(BaseService, IToolRegistry):
    """Dependency Injection-based Tool Registry"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._tools: Dict[str, ToolMetadata] = {}
        self._history: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    async def initialize(self) -> None:
        """Initialize the tool registry"""
        self.logger.info("Initializing Dependency Injection Tool Registry")
        await self._load_default_tools()
        self.logger.info(f"Tool Registry initialized with {len(self._tools)} tools")
    
    async def cleanup(self) -> None:
        """Cleanup the tool registry"""
        self.logger.info("Cleaning up Tool Registry")
        self._tools.clear()
        self._history.clear()
    
    async def register_tool(self, name: str, tool_instance: Any) -> None:
        """Register a tool instance"""
        try:
            # Check if tool already exists
            if name in self._tools:
                self.logger.warning(f"Tool '{name}' already registered, replacing...")
            
            # Create metadata
            metadata = ToolMetadata(
                name=name,
                instance=tool_instance,
                tool_type=type(tool_instance),
                description=getattr(tool_instance, '__doc__', None),
                registered_at=datetime.utcnow()
            )
            
            # Validate tool if it has required methods
            metadata.is_validated = await self.validate_tool(name)
            metadata.last_validated = datetime.utcnow()
            
            # Store tool
            self._tools[name] = metadata
            
            # Record in history
            self._history.append({
                'action': 'register',
                'tool_name': name,
                'timestamp': datetime.utcnow().isoformat(),
                'tool_type': metadata.tool_type.__name__,
                'validated': metadata.is_validated
            })
            
            self.logger.info(f"Tool '{name}' registered successfully ({metadata.tool_type.__name__})")
            
        except Exception as e:
            self.logger.error(f"Failed to register tool '{name}': {e}")
            raise
    
    async def get_tool(self, name: str) -> Any:
        """Get a tool instance by name"""
        if name not in self._tools:
            self.logger.warning(f"Tool '{name}' not found in registry")
            return None
        
        metadata = self._tools[name]
        return metadata.instance
    
    async def list_tools(self) -> Dict[str, ToolMetadata]:
        """List all registered tools"""
        return self._tools.copy()
    
    async def validate_tool(self, tool_name: str) -> bool:
        """Validate a tool"""
        if tool_name not in self._tools:
            self.logger.warning(f"Cannot validate tool '{tool_name}': not found")
            return False
        
        metadata = self._tools[tool_name]
        instance = metadata.instance
        
        try:
            # Basic validation - check if it's callable or has required methods
            if hasattr(instance, '__call__'):
                return True
            
            # Check for required methods
            if metadata.required_methods:
                for method_name in metadata.required_methods:
                    if not hasattr(instance, method_name):
                        self.logger.warning(f"Tool '{tool_name}' missing required method: {method_name}")
                        return False
                    
                    if not callable(getattr(instance, method_name)):
                        self.logger.warning(f"Tool '{tool_name}' method '{method_name}' is not callable")
                        return False
            
            # Check if it's a business tool (has execute method)
            if hasattr(instance, 'execute') and callable(getattr(instance, 'execute')):
                return True
            
            # Check if it's an agent manager (has assign_agent method)
            if hasattr(instance, 'assign_agent') and callable(getattr(instance, 'assign_agent')):
                return True
            
            self.logger.warning(f"Tool '{tool_name}' validation failed: no callable interface found")
            return False
            
        except Exception as e:
            self.logger.error(f"Error validating tool '{tool_name}': {e}")
            return False
    
    async def remove_tool(self, name: str) -> bool:
        """Remove a tool from registry"""
        if name not in self._tools:
            self.logger.warning(f"Tool '{name}' not found for removal")
            return False
        
        # Remove from registry
        del self._tools[name]
        
        # Record in history
        self._history.append({
            'action': 'remove',
            'tool_name': name,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        self.logger.info(f"Tool '{name}' removed from registry")
        return True
    
    async def get_tool_info(self, name: str) -> Optional[ToolMetadata]:
        """Get detailed information about a tool"""
        return self._tools.get(name)
    
    async def get_history(self) -> List[Dict[str, Any]]:
        """Get registration history"""
        return self._history.copy()
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get registry statistics"""
        validated_count = sum(1 for tool in self._tools.values() if tool.is_validated)
        tool_types = {}
        
        for tool in self._tools.values():
            type_name = tool.tool_type.__name__
            tool_types[type_name] = tool_types.get(type_name, 0) + 1
        
        return {
            'total_tools': len(self._tools),
            'validated_tools': validated_count,
            'unvalidated_tools': len(self._tools) - validated_count,
            'tool_types': tool_types,
            'last_registration': max(
                (tool.registered_at for tool in self._tools.values() if tool.registered_at),
                default=None
            )
        }
    
    async def _load_default_tools(self) -> None:
        """Load default business tools"""
        try:
            # Import business tools here to avoid circular dependencies
            from business_tools.enhanced_reservation_tool import EnhancedReservationTool
            from business_tools.room_tool import RoomTool
            from business_tools.client_tool import ClientTool
            from business_tools.notification_tool import NotificationTool
            
            # Register default tools
            await self.register_tool("reservation_tool", EnhancedReservationTool())
            await self.register_tool("room_tool", RoomTool())
            await self.register_tool("client_tool", ClientTool())
            await self.register_tool("notification_tool", NotificationTool())
            
        except ImportError as e:
            self.logger.warning(f"Could not load default business tools: {e}")
        except Exception as e:
            self.logger.error(f"Error loading default tools: {e}")

# Global instance for backward compatibility (will be replaced with DI)
tool_registry_instance = None

async def get_tool_registry() -> DIToolRegistry:
    """Get the global tool registry instance"""
    global tool_registry_instance
    if tool_registry_instance is None:
        tool_registry_instance = DIToolRegistry()
        await tool_registry_instance.initialize()
    return tool_registry_instance

# Backward compatibility functions
async def register(name: str, tool_instance: Any) -> None:
    """Register a tool (backward compatibility)"""
    registry = await get_tool_registry()
    await registry.register_tool(name, tool_instance)

async def get(name: str) -> Any:
    """Get a tool (backward compatibility)"""
    registry = await get_tool_registry()
    return await registry.get_tool(name)

async def list_all() -> Dict[str, ToolMetadata]:
    """List all tools (backward compatibility)"""
    registry = await get_tool_registry()
    return await registry.list_tools()

# Legacy class name for compatibility
class ToolRegistry(DIToolRegistry):
    """Legacy ToolRegistry class for backward compatibility"""
    pass