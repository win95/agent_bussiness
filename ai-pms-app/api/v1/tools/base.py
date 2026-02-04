"""
Unified Tool Base Classes
Complete rewrite with automatic OpenAI schema generation
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class PropertyType(Enum):
    """Property types supported by tools"""
    HOTEL = "hotel"
    APARTMENT = "apartment" 
    EXTENDED_STAY = "extended_stay"
    MULTI_PROPERTY = "multi_property"

@dataclass
class ToolParameter:
    """Tool parameter definition"""
    name: str
    type: str
    description: str
    required: bool = False
    enum: Optional[List[str]] = None
    properties: Optional[Dict[str, Any]] = None

class UnifiedTool(ABC):
    """Single base class for all hotel tools with automatic OpenAI schema generation"""
    
    # Tool metadata - override in subclasses
    name: str = ""
    description: str = ""
    property_types: List[PropertyType] = None
    category: str = "general"
    
    # OpenAI schema cache
    _openai_schema: Optional[Dict[str, Any]] = None
    
    def __init__(self):
        self.property_types = self.property_types or [PropertyType.HOTEL]
        self._register_automatically()
    
    @abstractmethod
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the tool with given parameters"""
        pass
    
    def get_parameters(self) -> List[ToolParameter]:
        """Define tool parameters - override in subclasses"""
        return []
    
    def get_openai_schema(self) -> Dict[str, Any]:
        """Generate OpenAI function schema automatically"""
        if self._openai_schema is None:
            self._openai_schema = self._build_openai_schema()
        return self._openai_schema
    
    def _build_openai_schema(self) -> Dict[str, Any]:
        """Build OpenAI schema from parameter definitions"""
        properties = {}
        required = []
        
        for param in self.get_parameters():
            prop_def = {
                "type": param.type,
                "description": param.description
            }
            
            if param.enum:
                prop_def["enum"] = param.enum
            if param.properties:
                prop_def.update(param.properties)
                
            properties[param.name] = prop_def
            
            if param.required:
                required.append(param.name)
        
        return {
            "type": "function",
            "function": {
                "name": self.name or self.__class__.__name__.lower(),
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required
                }
            }
        }
    
    def _register_automatically(self):
        """Auto-register with unified registry"""
        try:
            from .registry import unified_registry
            unified_registry.register(self)
        except ImportError:
            # Registry not yet available during import
            logger.debug(f"Registry not available for {self.__class__.__name__}, will register later")
        except Exception as e:
            logger.warning(f"Failed to auto-register {self.__class__.__name__}: {e}")
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> tuple[bool, List[str]]:
        """Validate parameters against schema"""
        errors = []
        tool_params = self.get_parameters()
        
        # Check required parameters
        for param in tool_params:
            if param.required and param.name not in parameters:
                errors.append(f"Missing required parameter: {param.name}")
            elif param.name in parameters:
                # Type validation
                if param.type == "string" and not isinstance(parameters[param.name], str):
                    errors.append(f"Parameter {param.name} must be a string")
                elif param.type == "integer" and not isinstance(parameters[param.name], int):
                    errors.append(f"Parameter {param.name} must be an integer")
                elif param.type == "number" and not isinstance(parameters[param.name], (int, float)):
                    errors.append(f"Parameter {param.name} must be a number")
                elif param.enum and parameters[param.name] not in param.enum:
                    errors.append(f"Parameter {param.name} must be one of: {param.enum}")
        
        return len(errors) == 0, errors