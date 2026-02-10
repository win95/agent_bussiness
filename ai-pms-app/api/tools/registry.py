"""
Unified Tool Registry
Single source of truth for all hotel tools with automatic registration and filtering
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from .base import UnifiedTool, PropertyType

logger = logging.getLogger(__name__)


class UnifiedToolRegistry:
    """Single source of truth for all hotel tools"""

    def __init__(self):
        self._tools: Dict[str, UnifiedTool] = {}
        self._by_category: Dict[str, List[str]] = {}
        self._by_property_type: Dict[PropertyType, List[str]] = {}
        self._registered_at = datetime.utcnow()

    def register(self, tool: UnifiedTool) -> None:
        """Register a tool"""
        if not isinstance(tool, UnifiedTool):
            logger.warning(f"Skipping registration of non-UnifiedTool: {type(tool)}")
            return

        tool_name = tool.name or tool.__class__.__name__.lower()

        if tool_name in self._tools:
            existing_tool = self._tools[tool_name]
            logger.warning(
                f"Tool {tool_name} already registered (by {existing_tool.__class__.__name__}), replacing with {tool.__class__.__name__}"
            )

        self._tools[tool_name] = tool

        # Index by category
        category = tool.category or "general"
        if category not in self._by_category:
            self._by_category[category] = []
        if tool_name not in self._by_category[category]:
            self._by_category[category].append(tool_name)

        # Index by property type
        for prop_type in tool.property_types:
            if prop_type not in self._by_property_type:
                self._by_property_type[prop_type] = []
            if tool_name not in self._by_property_type[prop_type]:
                self._by_property_type[prop_type].append(tool_name)

        logger.info(
            f"Registered tool: {tool_name} (category: {category}, types: {[pt.value for pt in tool.property_types]})"
        )

    def get_all_tools(self) -> Dict[str, UnifiedTool]:
        """Get all registered tools"""
        return self._tools.copy()

    def get_tools_by_property_type(self, property_type: PropertyType) -> Dict[str, UnifiedTool]:
        """Get tools for specific property type"""
        tool_names = self._by_property_type.get(property_type, [])
        return {name: self._tools[name] for name in tool_names if name in self._tools}

    def get_tools_by_category(self, category: str) -> Dict[str, UnifiedTool]:
        """Get tools by category"""
        tool_names = self._by_category.get(category, [])
        return {name: self._tools[name] for name in tool_names if name in self._tools}

    def get_tool(self, tool_name: str) -> Optional[UnifiedTool]:
        """Get specific tool"""
        return self._tools.get(tool_name)

    def get_all_openai_schemas(self, property_type: Optional[PropertyType] = None) -> List[Dict[str, any]]:
        """Get all OpenAI schemas, optionally filtered by property type"""
        if property_type:
            tools = self.get_tools_by_property_type(property_type)
        else:
            tools = self.get_all_tools()

        return [tool.get_openai_schema() for tool in tools.values()]

    def get_categories(self) -> Dict[str, Dict[str, any]]:
        """Get all categories with tool counts"""
        categories = {}
        for category, tool_names in self._by_category.items():
            categories[category] = {
                "name": category,
                "count": len(tool_names),
                "tools": [
                    {"name": name, "description": self._tools[name].description}
                    for name in tool_names
                    if name in self._tools
                ],
            }
        return categories

    def get_property_types(self) -> List[Dict[str, any]]:
        """Get all property types with tool counts"""
        property_types = []
        for prop_type, tool_names in self._by_property_type.items():
            property_types.append(
                {
                    "name": prop_type.value,
                    "display_name": prop_type.value.replace("_", " ").title(),
                    "count": len(tool_names),
                    "tools": [
                        {"name": name, "description": self._tools[name].description}
                        for name in tool_names
                        if name in self._tools
                    ],
                }
            )
        return property_types

    def search_tools(self, query: str) -> Dict[str, UnifiedTool]:
        """Search tools by name or description"""
        query = query.lower()
        results = {}

        for tool_name, tool in self._tools.items():
            if query in tool_name.lower() or query in tool.description.lower() or query in tool.category.lower():
                results[tool_name] = tool

        return results

    def get_stats(self) -> Dict[str, any]:
        """Get registry statistics"""
        return {
            "total_tools": len(self._tools),
            "total_categories": len(self._by_category),
            "total_property_types": len(self._by_property_type),
            "tools_by_category": {cat: len(tools) for cat, tools in self._by_category.items()},
            "tools_by_property_type": {pt.value: len(tools) for pt, tools in self._by_property_type.items()},
            "registered_at": self._registered_at.isoformat(),
            "last_updated": datetime.utcnow().isoformat(),
        }

    def validate_registry(self) -> List[str]:
        """Validate registry integrity"""
        errors = []

        # Check for tools with missing required attributes
        for tool_name, tool in self._tools.items():
            if not tool.name:
                errors.append(f"Tool {tool_name} has no name")
            if not tool.description:
                errors.append(f"Tool {tool_name} has no description")
            if not tool.property_types:
                errors.append(f"Tool {tool_name} has no property types")

        # Check for inconsistent indices
        all_tool_names = set(self._tools.keys())
        category_tools = set()
        for tools in self._by_category.values():
            category_tools.update(tools)

        property_type_tools = set()
        for tools in self._by_property_type.values():
            property_type_tools.update(tools)

        if category_tools != all_tool_names:
            errors.append(f"Category index mismatch: {category_tools - all_tool_names} in index but not in tools")

        if property_type_tools != all_tool_names:
            errors.append(
                f"Property type index mismatch: {property_type_tools - all_tool_names} in index but not in tools"
            )

        return errors

    def register_delayed_tools(self):
        """Register tools that were created before registry was available"""
        # This can be called after all imports are complete
        # to catch any tools that failed auto-registration
        logger.info("Registering delayed tools...")

        # Import all tool modules to trigger registration
        try:
            from .reservation_tool import ReservationTool

            ReservationTool()
            logger.info("Registered delayed ReservationTool")
        except ImportError:
            pass

        try:
            from .apartment_tool import ApartmentTool

            ApartmentTool()
            logger.info("Registered delayed ApartmentTool")
        except ImportError:
            pass

        try:
            from .room_tool import RoomTool

            RoomTool()
            logger.info("Registered delayed RoomTool")
        except ImportError:
            pass

        try:
            from .client_tool import ClientTool

            ClientTool()
            logger.info("Registered delayed ClientTool")
        except ImportError:
            pass

    def get_openai_tools(
        self, property_type: Optional[str] = None, category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Generate OpenAI-compatible tool schemas"""
        # Get filtered tools based on property type or category
        if property_type:
            tools_dict = self.get_tools_by_property_type(PropertyType(property_type))
        elif category:
            tools_dict = self.get_tools_by_category(category)
        else:
            tools_dict = self.get_all_tools()

        openai_schemas = []
        for tool_name, tool in tools_dict.items():
            if tool:
                openai_schemas.append(tool.to_openai_schema())

        return openai_schemas


# Global singleton instance
unified_registry = UnifiedToolRegistry()


# Public API functions
def get_tools_registry() -> UnifiedToolRegistry:
    """Get the global tools registry instance"""
    return unified_registry


async def initialize_tool_system() -> None:
    """Initialize the unified tools system"""
    # Tools are already auto-registered during import
    # This is for any additional async initialization if needed
