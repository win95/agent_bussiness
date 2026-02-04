# app/tools/tool_registry.py
"""
ToolRegistry - Centralized registry for all business tools in hotel-ai system.
Provides singleton pattern for easy access across the application.
Supports registration, retrieval, listing, hot-reload, and type validation of tools.
"""

import logging
import inspect
import importlib
import sys
from typing import Dict, Any, Optional, Type, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
from abc import ABC, abstractmethod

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
    
    def __post_init__(self):
        if self.registered_at is None:
            self.registered_at = datetime.utcnow()
        if self.required_methods is None:
            self.required_methods = []


class BaseTool(ABC):
    """Abstract base class for all business tools"""
    
    @abstractmethod
    def get_description(self) -> str:
        """Get tool description"""
        pass
    
    @abstractmethod
    def get_required_methods(self) -> List[str]:
        """Get list of required methods for validation"""
        pass
    
    def validate_implementation(self) -> bool:
        """Validate that all required methods are implemented"""
        required_methods = self.get_required_methods()
        if not required_methods:
            return True
        
        for method_name in required_methods:
            if not hasattr(self, method_name):
                logger.error(f"Missing required method '{method_name}' in {self.__class__.__name__}")
                return False
            
            # Check if method is callable
            method = getattr(self, method_name)
            if not callable(method):
                logger.error(f"Method '{method_name}' is not callable in {self.__class__.__name__}")
                return False
        
        return True

class ToolRegistry:
    """
    Enhanced singleton registry for managing business tools.
    All tools are registered at startup and accessed globally.
    Supports hot-reload, type validation, and runtime monitoring.
    """

    _instance: Optional["ToolRegistry"] = None
    _tools: Dict[str, ToolMetadata] = {}
    _reload_history: List[Dict[str, Any]] = []

    def __new__(cls) -> "ToolRegistry":
        """Ensure singleton instance"""
        if cls._instance is None:
            cls._instance = super(ToolRegistry, cls).__new__(cls)
        return cls._instance

    @classmethod
    def register(cls, name: str, tool_instance: Any, validate: bool = True) -> bool:
        """
        Register a tool instance with given name.
        
        Args:
            name: Tool name for registration
            tool_instance: Tool instance to register
            validate: Whether to validate tool implementation
            
        Returns:
            True if registration successful
        """
        try:
            if name in cls._tools:
                logger.warning(f"Tool '{name}' already registered and will be overwritten.")
            
            # Create metadata
            tool_metadata = ToolMetadata(
                name=name,
                instance=tool_instance,
                tool_type=type(tool_instance),
                description=getattr(tool_instance, '__doc__', None),
                registered_at=datetime.utcnow()
            )
            
            # Validate tool if it extends BaseTool
            if validate and isinstance(tool_instance, BaseTool):
                if hasattr(tool_instance, 'get_required_methods'):
                    tool_metadata.required_methods = tool_instance.get_required_methods()
                
                tool_metadata.is_validated = tool_instance.validate_implementation()
                tool_metadata.last_validated = datetime.utcnow()
                
                if not tool_metadata.is_validated:
                    logger.error(f"Tool '{name}' failed validation")
                    return False
            else:
                # For non-BaseTool instances, perform basic validation
                if validate:
                    tool_metadata.is_validated = cls._validate_generic_tool(tool_instance, name)
                    tool_metadata.last_validated = datetime.utcnow()
                else:
                    tool_metadata.is_validated = True
            
            cls._tools[name] = tool_metadata
            logger.info(f"Registered tool: {name} ({type(tool_instance).__name__}) - Validated: {tool_metadata.is_validated}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to register tool '{name}': {e}")
            return False
    
    @classmethod
    def _validate_generic_tool(cls, tool_instance: Any, name: str) -> bool:
        """
        Basic validation for tools that don't extend BaseTool.
        Checks for common methods and attributes.
        """
        try:
            # Basic checks - tool should be callable or have common methods
            has_call_method = callable(tool_instance)
            has_execute_method = hasattr(tool_instance, 'execute') and callable(getattr(tool_instance, 'execute'))
            
            if not (has_call_method or has_execute_method):
                logger.warning(f"Tool '{name}' is not callable and has no execute method")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Validation failed for tool '{name}': {e}")
            return False

    @classmethod
    def get(cls, name: str) -> Any:
        """
        Retrieve a registered tool by name.
        Raises ValueError if tool not found.
        """
        if name not in cls._tools:
            available = ", ".join(sorted(cls._tools.keys()))
            raise ValueError(f"Tool '{name}' not found. Available tools: {available}")
        
        metadata = cls._tools[name]
        if not metadata.is_validated:
            logger.warning(f"Tool '{name}' is not validated but is being retrieved")
        
        return metadata.instance

    @classmethod
    def get_metadata(cls, name: str) -> Optional[ToolMetadata]:
        """Get tool metadata by name"""
        return cls._tools.get(name)

    @classmethod
    def list_all(cls) -> Dict[str, Any]:
        """Return a copy of all registered tool instances"""
        return {name: metadata.instance for name, metadata in cls._tools.items()}

    @classmethod
    def list_metadata(cls) -> Dict[str, ToolMetadata]:
        """Return all tool metadata"""
        return cls._tools.copy()
    
    @classmethod
    def get_all_tools(cls) -> Dict[str, Any]:
        """Alias for list_all for compatibility with v1 API"""
        return cls.list_all()

    @classmethod
    def reload(cls, force: bool = False) -> bool:
        """
        Reload all business tools from their modules.
        Useful when switching ERP_TYPE or during development.
        
        Args:
            force: Force reload even if tools haven't changed
            
        Returns:
            True if reload successful
        """
        old_tools = {}
        try:
            reload_start = datetime.utcnow()
            
            # Store old tools for rollback if needed
            old_tools = cls._tools.copy() if cls._tools else {}
            
            # Clear current registry
            cls._tools.clear()
            
            # Import and register tools dynamically
            success_count = 0
            error_count = 0
            
            # Try to import business tools
            try:
                # Import modules dynamically
                modules_to_reload = [
                    'business_tools.reservation_tool',
                    'business_tools.room_tool', 
                    'business_tools.client_tool',
                    'business_tools.notification_tool',
                    'business_tools.agent_schedule_tool',
                    'business_tools.agent_workload_tool',
                    'business_tools.agent_skills_tool',
                    'business_tools.agent_performance_tool',
                    'business_tools.agent_communication_tool',
                    'business_tools.role_management_tool',
                    'business_tools.contextual_permission_tool',
                    'business_tools.security_audit_tool',
                    'business_tools.compliance_framework_tool',
                    'business_tools.permission_integration',
                    'agents.neo4j_agent_manager'
                ]
                
                for module_name in modules_to_reload:
                    try:
                        if module_name in sys.modules:
                            importlib.reload(sys.modules[module_name])
                        
                        # Import the module
                        module = importlib.import_module(module_name)
                        
                        # Find and register tool classes
                        for attr_name in dir(module):
                            attr = getattr(module, attr_name)
                            if (inspect.isclass(attr) and 
                                hasattr(attr, '__name__') and 
                                'Tool' in attr.__name__ and
                                attr != BaseTool):
                                
                                # Instantiate and register the tool
                                tool_instance = attr()
                                tool_name = attr_name.lower().replace('tool', '_tool')
                                if cls.register(tool_name, tool_instance, validate=True):
                                    success_count += 1
                                else:
                                    error_count += 1
                                    
                    except Exception as e:
                        logger.error(f"Failed to reload module {module_name}: {e}")
                        error_count += 1
                
            except ImportError as e:
                logger.warning(f"Could not import business_tools modules: {e}")
                # Fallback to basic registration
                error_count += cls._register_fallback_tools()
            
            reload_end = datetime.utcnow()
            reload_duration = (reload_end - reload_start).total_seconds()
            
            # Record reload history
            reload_record = {
                'timestamp': reload_end.isoformat(),
                'duration_seconds': reload_duration,
                'tools_loaded': success_count,
                'errors': error_count,
                'force': force
            }
            cls._reload_history.append(reload_record)
            
            logger.info(f"Tool registry reloaded: {success_count} tools loaded, {error_count} errors in {reload_duration:.2f}s")
            
            return error_count == 0
            
        except Exception as e:
            logger.error(f"Failed to reload tool registry: {e}")
            # Rollback to previous state if possible
            if old_tools:
                cls._tools = old_tools
            return False

    @classmethod
    def _register_fallback_tools(cls) -> int:
        """Register basic fallback tools when modules aren't available"""
        error_count = 0
        
        try:
            # Register simple mock tools for testing
            class FallbackTool:
                def __init__(self, name: str):
                    self.name = name
                
                def __call__(self, *args, **kwargs):
                    return f"Fallback {self.name} called with args: {args}, kwargs: {kwargs}"
            
            cls.register("reservation_tool", FallbackTool("reservation"))
            cls.register("room_tool", FallbackTool("room"))
            logger.warning("Registered fallback tools due to missing business_tools")
            
        except Exception as e:
            logger.error(f"Failed to register fallback tools: {e}")
            error_count += 1
        
        return error_count

    @classmethod
    def hot_reload_tool(cls, tool_name: str) -> bool:
        """
        Hot reload a specific tool by name.
        
        Args:
            tool_name: Name of the tool to reload
            
        Returns:
            True if reload successful
        """
        if tool_name not in cls._tools:
            logger.error(f"Tool '{tool_name}' not found for hot reload")
            return False
        
        try:
            # Get current metadata
            metadata = cls._tools[tool_name]
            old_instance = metadata.instance
            
            # Try to reload the module containing the tool
            module_name = old_instance.__class__.__module__
            if module_name in sys.modules:
                importlib.reload(sys.modules[module_name])
                
                # Re-import and instantiate the tool
                module = importlib.import_module(module_name)
                tool_class = getattr(module, old_instance.__class__.__name__)
                new_instance = tool_class()
                
                # Register the new instance
                success = cls.register(tool_name, new_instance, validate=True)
                
                if success:
                    logger.info(f"Hot reloaded tool: {tool_name}")
                    # Clean up old instance if it has close method
                    if hasattr(old_instance, 'close'):
                        try:
                            old_instance.close()
                        except Exception as e:
                            logger.warning(f"Error closing old {tool_name} instance: {e}")
                
                return success
            
            else:
                logger.error(f"Module '{module_name}' not found for tool '{tool_name}'")
                return False
                
        except Exception as e:
            logger.error(f"Failed to hot reload tool '{tool_name}': {e}")
            return False

    @classmethod
    def validate_all_tools(cls) -> Dict[str, bool]:
        """
        Validate all registered tools.
        
        Returns:
            Dictionary mapping tool names to validation results
        """
        results = {}
        
        for name, metadata in cls._tools.items():
            try:
                if isinstance(metadata.instance, BaseTool):
                    results[name] = metadata.instance.validate_implementation()
                    metadata.is_validated = results[name]
                    metadata.last_validated = datetime.utcnow()
                else:
                    results[name] = cls._validate_generic_tool(metadata.instance, name)
                    metadata.is_validated = results[name]
                    metadata.last_validated = datetime.utcnow()
                    
            except Exception as e:
                logger.error(f"Error validating tool '{name}': {e}")
                results[name] = False
                metadata.is_validated = False
        
        return results

    @classmethod
    def get_registry_stats(cls) -> Dict[str, Any]:
        """Get statistics about the tool registry"""
        validated_count = sum(1 for metadata in cls._tools.values() if metadata.is_validated)
        total_count = len(cls._tools)
        
        tool_types = {}
        for metadata in cls._tools.values():
            type_name = metadata.tool_type.__name__
            tool_types[type_name] = tool_types.get(type_name, 0) + 1
        
        return {
            'total_tools': total_count,
            'validated_tools': validated_count,
            'validation_rate': validated_count / total_count if total_count > 0 else 0,
            'tool_types': tool_types,
            'reload_history': cls._reload_history[-5:],  # Last 5 reloads
            'last_reload': cls._reload_history[-1] if cls._reload_history else None
        }

# Global singleton instance for easy import
tool_registry = ToolRegistry()


# Simple registration function for backward compatibility
def register_tool(name: str, tool_instance: Any) -> bool:
    """Convenience function to register a tool"""
    return tool_registry.register(name, tool_instance, validate=True)


def get_tool(name: str) -> Any:
    """Convenience function to get a tool"""
    return tool_registry.get(name)


def list_tools() -> Dict[str, Any]:
    """Convenience function to list all tools"""
    return tool_registry.list_all()


def validate_tools() -> Dict[str, bool]:
    """Convenience function to validate all tools"""
    return tool_registry.validate_all_tools()


def get_tool_stats() -> Dict[str, Any]:
    """Convenience function to get registry statistics"""
    return tool_registry.get_registry_stats()