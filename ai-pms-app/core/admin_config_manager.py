# ai-pms-app/core/admin_config_manager.py
"""
Admin Configuration Manager
Centralized configuration management with admin controls
"""

import logging
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
import json
import uuid
from pydantic import BaseModel, Field, validator
from enum import Enum

from .config import settings
from .neo4j_ogm import neo4j_ogm_manager as neo4j_manager
from .redis_manager import redis_manager
from .event_bus import event_bus

logger = logging.getLogger(__name__)


class ConfigCategory(str, Enum):
    """Configuration categories"""
    
    GENERAL = "general"
    SECURITY = "security"
    PERFORMANCE = "performance"
    DATABASE = "database"
    API = "api"
    MONITORING = "monitoring"
    LLM = "llm"
    CACHE = "cache"
    AUTH = "auth"
    BUSINESS = "business"


class ConfigScope(str, Enum):
    """Configuration scope levels"""
    
    GLOBAL = "global"          # System-wide
    DEPARTMENT = "department"  # Department-specific
    AGENT = "agent"           # Agent-specific
    USER = "user"             # User-specific


class ConfigValueType(str, Enum):
    """Configuration value types"""
    
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    JSON = "json"
    LIST = "list"
    ENCRYPTED = "encrypted"


class ConfigAccessLevel(str, Enum):
    """Configuration access levels"""
    
    PUBLIC = "public"          # Readable by all
    INTERNAL = "internal"      # Internal system access
    ADMIN = "admin"           # Admin only
    SUPER_ADMIN = "super_admin"  # Super admin only


class ConfigurationItem(BaseModel):
    """Configuration item model"""
    
    config_id: str = Field(..., description="Unique configuration identifier")
    key: str = Field(..., description="Configuration key")
    value: Any = Field(..., description="Configuration value")
    category: ConfigCategory = Field(ConfigCategory.GENERAL, description="Configuration category")
    scope: ConfigScope = Field(ConfigScope.GLOBAL, description="Configuration scope")
    scope_id: Optional[str] = Field(None, description="Scope-specific ID (department_id, agent_id, etc.)")
    value_type: ConfigValueType = Field(ConfigValueType.STRING, description="Value type")
    access_level: ConfigAccessLevel = Field(ConfigAccessLevel.INTERNAL, description="Access level")
    description: Optional[str] = Field(None, description="Configuration description")
    is_sensitive: bool = Field(False, description="Whether value is sensitive")
    requires_restart: bool = Field(False, description="Whether change requires restart")
    validation_rules: Optional[Dict[str, Any]] = Field(None, description="Validation rules")
    default_value: Optional[Any] = Field(None, description="Default value")
    created_by: str = Field(..., description="Creator admin ID")
    updated_by: Optional[str] = Field(None, description="Last updater admin ID")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation time")
    updated_at: Optional[datetime] = Field(None, description="Last update time")
    version: int = Field(1, description="Configuration version")
    tags: List[str] = Field(default_factory=list, description="Configuration tags")
    
    @validator("value")
    def validate_value_type(cls, v, values):
        """Validate value matches declared type"""
        if "value_type" in values:
            value_type = values["value_type"]
            try:
                if value_type == ConfigValueType.INTEGER:
                    int(v)
                elif value_type == ConfigValueType.FLOAT:
                    float(v)
                elif value_type == ConfigValueType.BOOLEAN:
                    bool(v)
                elif value_type == ConfigValueType.JSON:
                    if isinstance(v, str):
                        json.loads(v)
                    elif not isinstance(v, (dict, list)):
                        raise ValueError("JSON value must be object or array")
                elif value_type == ConfigValueType.LIST:
                    if isinstance(v, str):
                        json.loads(v)  # Try parse as JSON
                    elif not isinstance(v, list):
                        raise ValueError("List value must be array")
            except (ValueError, json.JSONDecodeError) as e:
                raise ValueError(f"Value type validation failed: {e}")
        return v


class ConfigurationChange(BaseModel):
    """Configuration change record"""
    
    change_id: str = Field(..., description="Change unique identifier")
    config_id: str = Field(..., description="Configuration item ID")
    old_value: Any = Field(None, description="Previous value")
    new_value: Any = Field(..., description="New value")
    changed_by: str = Field(..., description="Admin who made the change")
    change_reason: Optional[str] = Field(None, description="Reason for change")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Change timestamp")
    ip_address: Optional[str] = Field(None, description="Admin IP address")
    user_agent: Optional[str] = Field(None, description="Client user agent")
    rollback_available: bool = Field(True, description="Whether rollback is available")


class AdminConfigManager:
    """
    Advanced configuration manager with admin controls
    Supports hierarchical configuration, validation, versioning, and audit trails
    """
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.redis_manager = redis_manager
        self._config_cache = {}
        self._cache_ttl = 300  # 5 minutes
        
        # Initialize default configurations
        self._default_configs = self._get_default_configurations()
    
    async def initialize(self):
        """Initialize the configuration manager"""
        try:
            # Create default configurations if they don't exist
            await self._create_default_configurations()
            logger.info("Admin configuration manager initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize configuration manager: {e}")
            raise
    
    # ==================== CONFIGURATION CRUD ====================
    
    async def create_configuration(
        self,
        key: str,
        value: Any,
        category: ConfigCategory = ConfigCategory.GENERAL,
        scope: ConfigScope = ConfigScope.GLOBAL,
        scope_id: Optional[str] = None,
        value_type: ConfigValueType = ConfigValueType.STRING,
        access_level: ConfigAccessLevel = ConfigAccessLevel.INTERNAL,
        description: Optional[str] = None,
        is_sensitive: bool = False,
        requires_restart: bool = False,
        validation_rules: Optional[Dict[str, Any]] = None,
        default_value: Optional[Any] = None,
        created_by: str = "system",
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create a new configuration item"""
        try:
            # Check if configuration already exists
            existing = await self.get_configuration_by_key(key, scope, scope_id)
            if existing:
                return {"success": False, "error": f"Configuration '{key}' already exists"}
            
            # Validate value
            validation_result = await self._validate_config_value(value, value_type, validation_rules)
            if not validation_result["valid"]:
                return {"success": False, "error": validation_result["error"]}
            
            # Create configuration item
            config_item = ConfigurationItem(
                config_id=str(uuid.uuid4()),
                key=key,
                value=value if not is_sensitive else self._encrypt_value(value),
                category=category,
                scope=scope,
                scope_id=scope_id,
                value_type=value_type,
                access_level=access_level,
                description=description,
                is_sensitive=is_sensitive,
                requires_restart=requires_restart,
                validation_rules=validation_rules,
                default_value=default_value,
                created_by=created_by,
                tags=tags or [],
            )
            
            # Store in Neo4j
            await self._store_configuration(config_item)
            
            # Cache the configuration
            await self._cache_configuration(config_item)
            
            # Log configuration creation
            await event_bus.publish_config_created(
                config_id=config_item.config_id,
                key=key,
                category=category.value,
                created_by=created_by
            )
            
            logger.info(f"Created configuration '{key}' with ID {config_item.config_id}")
            
            return {
                "success": True,
                "config_id": config_item.config_id,
                "configuration": config_item.model_dump(exclude={"value"} if is_sensitive else None),
                "created_at": config_item.created_at.isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Failed to create configuration '{key}': {e}")
            return {"success": False, "error": str(e)}
    
    async def get_configuration(
        self,
        config_id: str,
        include_sensitive: bool = False
    ) -> Dict[str, Any]:
        """Get configuration by ID"""
        try:
            # Check cache first
            cached = await self._get_cached_configuration(config_id)
            if cached:
                config_item = cached
            else:
                # Get from Neo4j
                config_item = await self._load_configuration(config_id)
                if not config_item:
                    return {"success": False, "error": f"Configuration {config_id} not found"}
                
                # Cache for future use
                await self._cache_configuration(config_item)
            
            # Prepare response
            response_data = config_item.model_dump()
            if config_item.is_sensitive and not include_sensitive:
                response_data["value"] = "***REDACTED***"
            elif config_item.is_sensitive and include_sensitive:
                response_data["value"] = self._decrypt_value(config_item.value)
            
            return {
                "success": True,
                "configuration": response_data,
            }
            
        except Exception as e:
            logger.error(f"Failed to get configuration {config_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_configuration_by_key(
        self,
        key: str,
        scope: ConfigScope = ConfigScope.GLOBAL,
        scope_id: Optional[str] = None,
        include_sensitive: bool = False
    ) -> Optional[ConfigurationItem]:
        """Get configuration by key and scope"""
        try:
            cache_key = f"config:{scope.value}:{scope_id or 'global'}:{key}"
            
            # Check cache
            cached = await self.redis_manager.get(cache_key)
            if cached:
                config_data = json.loads(cached)
                config_item = ConfigurationItem(**config_data)
                return config_item
            
            # Get from Neo4j
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (c:Configuration {
                        key: $key,
                        scope: $scope,
                        scope_id: $scope_id
                    })
                    RETURN c
                    ORDER BY c.version DESC
                    LIMIT 1
                """
                
                result = await session.run(query, {
                    "key": key,
                    "scope": scope.value,
                    "scope_id": scope_id
                })
                record = await result.single()
                
                if record:
                    config_data = dict(record["c"])
                    config_item = ConfigurationItem(**config_data)
                    
                    # Cache for future use
                    await self.redis_manager.setex(
                        cache_key, 
                        self._cache_ttl, 
                        json.dumps(config_item.model_dump())
                    )
                    
                    return config_item
                
                return None
                
        except Exception as e:
            logger.error(f"Failed to get configuration by key '{key}': {e}")
            return None
    
    async def update_configuration(
        self,
        config_id: str,
        value: Any,
        updated_by: str,
        change_reason: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update configuration value with versioning and audit trail"""
        try:
            # Get current configuration
            current_result = await self.get_configuration(config_id, include_sensitive=True)
            if not current_result["success"]:
                return {"success": False, "error": "Configuration not found"}
            
            current_config = ConfigurationItem(**current_result["configuration"])
            
            # Check if value is actually changing
            if current_config.value == value:
                return {"success": False, "error": "No change in value"}
            
            # Validate new value
            validation_result = await self._validate_config_value(
                value, 
                current_config.value_type, 
                current_config.validation_rules
            )
            if not validation_result["valid"]:
                return {"success": False, "error": validation_result["error"]}
            
            # Create change record
            change_record = ConfigurationChange(
                change_id=str(uuid.uuid4()),
                config_id=config_id,
                old_value=current_config.value,
                new_value=value if not current_config.is_sensitive else self._encrypt_value(value),
                changed_by=updated_by,
                change_reason=change_reason,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            
            # Update configuration with new version
            updated_config = current_config.model_copy(
                update={
                    "value": change_record.new_value,
                    "updated_by": updated_by,
                    "updated_at": datetime.utcnow(),
                    "version": current_config.version + 1,
                }
            )
            
            # Store updated configuration and change record
            await self._store_configuration(updated_config)
            await self._store_configuration_change(change_record)
            
            # Update cache
            await self._cache_configuration(updated_config)
            
            # Invalidate dependent caches
            await self._invalidate_dependent_caches(config_id)
            
            # Log configuration update
            await event_bus.publish_config_updated(
                config_id=config_id,
                key=current_config.key,
                old_value=current_config.value,
                new_value=value,
                updated_by=updated_by
            )
            
            logger.info(f"Updated configuration '{current_config.key}' to version {updated_config.version}")
            
            return {
                "success": True,
                "config_id": config_id,
                "old_version": current_config.version,
                "new_version": updated_config.version,
                "change_id": change_record.change_id,
                "updated_at": updated_config.updated_at.isoformat(),
                "requires_restart": updated_config.requires_restart,
            }
            
        except Exception as e:
            logger.error(f"Failed to update configuration {config_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def delete_configuration(
        self,
        config_id: str,
        deleted_by: str,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """Delete configuration (soft delete for audit trail)"""
        try:
            # Get current configuration
            current_result = await self.get_configuration(config_id)
            if not current_result["success"]:
                return {"success": False, "error": "Configuration not found"}
            
            current_config = ConfigurationItem(**current_result["configuration"])
            
            # Soft delete by marking as deleted
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (c:Configuration {config_id: $config_id})
                    SET c.deleted = true,
                        c.deleted_at = $deleted_at,
                        c.deleted_by = $deleted_by,
                        c.delete_reason = $reason
                """
                
                await session.run(query, {
                    "config_id": config_id,
                    "deleted_at": datetime.utcnow(),
                    "deleted_by": deleted_by,
                    "reason": reason or "Deleted by admin"
                })
            
            # Remove from cache
            await self._remove_cached_configuration(config_id)
            
            # Log configuration deletion
            await event_bus.publish_config_deleted(
                config_id=config_id,
                key=current_config.key,
                deleted_by=deleted_by
            )
            
            logger.info(f"Deleted configuration '{current_config.key}' with ID {config_id}")
            
            return {
                "success": True,
                "config_id": config_id,
                "deleted_at": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Failed to delete configuration {config_id}: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== BULK OPERATIONS ====================
    
    async def bulk_update_configurations(
        self,
        updates: List[Dict[str, Any]],
        updated_by: str,
        transaction: bool = True
    ) -> Dict[str, Any]:
        """Update multiple configurations in batch"""
        try:
            results = []
            errors = []
            
            for i, update in enumerate(updates):
                try:
                    config_id = update.get("config_id")
                    value = update.get("value")
                    change_reason = update.get("change_reason")
                    
                    if not config_id or value is None:
                        errors.append({
                            "index": i,
                            "error": "Missing config_id or value"
                        })
                        continue
                    
                    result = await self.update_configuration(
                        config_id=config_id,
                        value=value,
                        updated_by=updated_by,
                        change_reason=change_reason
                    )
                    
                    if result["success"]:
                        results.append(result)
                    else:
                        errors.append({
                            "index": i,
                            "config_id": config_id,
                            "error": result.get("error", "Unknown error")
                        })
                        
                except Exception as e:
                    errors.append({
                        "index": i,
                        "error": str(e)
                    })
            
            logger.info(f"Bulk updated {len(results)} configurations, {len(errors)} failed")
            
            return {
                "success": True,
                "total_requested": len(updates),
                "updated_count": len(results),
                "failed_count": len(errors),
                "results": results,
                "errors": errors,
                "completed_at": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Bulk configuration update failed: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== QUERY OPERATIONS ====================
    
    async def list_configurations(
        self,
        category: Optional[ConfigCategory] = None,
        scope: Optional[ConfigScope] = None,
        access_level: Optional[ConfigAccessLevel] = None,
        tags: Optional[List[str]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """List configurations with filtering"""
        try:
            # Build query parameters
            query_params = {}
            where_clauses = []
            
            # Add filters
            if category:
                where_clauses.append("c.category = $category")
                query_params["category"] = category.value
            
            if scope:
                where_clauses.append("c.scope = $scope")
                query_params["scope"] = scope.value
            
            if access_level:
                where_clauses.append("c.access_level = $access_level")
                query_params["access_level"] = access_level.value
            
            if tags:
                where_clauses.append("ANY(tag IN $tags WHERE tag IN c.tags)")
                query_params["tags"] = tags
            
            # Don't include deleted configurations
            where_clauses.append("c.deleted IS NULL OR c.deleted = false")
            
            where_clause = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
            
            # Build query
            query = f"""
                MATCH (c:Configuration)
                {where_clause}
                RETURN c
                ORDER BY c.category, c.key
                SKIP $offset
                LIMIT $limit
            """
            
            query_params.update({"offset": offset, "limit": limit})
            
            # Also get total count
            count_query = f"""
                MATCH (c:Configuration)
                {where_clause}
                RETURN count(c) as total
            """
            
            async with self.neo4j_manager.get_session() as session:
                # Get configurations
                result = await session.run(query, query_params)
                records = await result.data()
                
                # Get total count
                count_result = await session.run(count_query, query_params)
                count_record = await count_result.single()
                total_count = count_record["total"] if count_record else 0
            
            # Process results
            configurations = []
            for record in records:
                config_data = dict(record["c"])
                config_item = ConfigurationItem(**config_data)
                
                # Hide sensitive values
                if config_item.is_sensitive:
                    config_data["value"] = "***REDACTED***"
                
                configurations.append(config_data)
            
            return {
                "success": True,
                "configurations": configurations,
                "total_count": total_count,
                "limit": limit,
                "offset": offset,
                "filters": {
                    "category": category.value if category else None,
                    "scope": scope.value if scope else None,
                    "access_level": access_level.value if access_level else None,
                    "tags": tags
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to list configurations: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_configuration_history(
        self,
        config_id: str,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Get configuration change history"""
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (c:Configuration {config_id: $config_id})
                    OPTIONAL MATCH (c)-[:HAS_CHANGE]->(ch:ConfigurationChange)
                    RETURN c, ch
                    ORDER BY ch.timestamp DESC
                    LIMIT $limit
                """
                
                result = await session.run(query, {
                    "config_id": config_id,
                    "limit": limit
                })
                
                records = await result.data()
                
                # Process results
                history = []
                for record in records:
                    if record["ch"]:
                        change_data = dict(record["ch"])
                        # Decrypt values if needed
                        if record["c"]["is_sensitive"]:
                            change_data["old_value"] = self._decrypt_value(change_data["old_value"])
                            change_data["new_value"] = self._decrypt_value(change_data["new_value"])
                        history.append(change_data)
                
                return {
                    "success": True,
                    "config_id": config_id,
                    "history": history,
                    "total_changes": len(history),
                }
                
        except Exception as e:
            logger.error(f"Failed to get configuration history for {config_id}: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== CONFIGURATION EXPORT/IMPORT ====================
    
    async def export_configurations(
        self,
        category: Optional[ConfigCategory] = None,
        scope: Optional[ConfigScope] = None,
        include_sensitive: bool = False
    ) -> Dict[str, Any]:
        """Export configurations to structured format"""
        try:
            # Get configurations
            result = await self.list_configurations(
                category=category,
                scope=scope,
                limit=10000  # Large limit for export
            )
            
            if not result["success"]:
                return result
            
            # Prepare export data
            export_data = {
                "export_metadata": {
                    "exported_at": datetime.utcnow().isoformat(),
                    "exported_by": "admin",
                    "total_configurations": len(result["configurations"]),
                    "category_filter": category.value if category else None,
                    "scope_filter": scope.value if scope else None,
                    "include_sensitive": include_sensitive,
                },
                "configurations": []
            }
            
            for config in result["configurations"]:
                if not config["is_sensitive"] or include_sensitive:
                    export_data["configurations"].append({
                        "key": config["key"],
                        "value": config["value"],
                        "category": config["category"],
                        "scope": config["scope"],
                        "scope_id": config["scope_id"],
                        "value_type": config["value_type"],
                        "access_level": config["access_level"],
                        "description": config["description"],
                        "is_sensitive": config["is_sensitive"],
                        "requires_restart": config["requires_restart"],
                        "validation_rules": config["validation_rules"],
                        "default_value": config["default_value"],
                        "tags": config["tags"],
                    })
            
            return {
                "success": True,
                "export_data": export_data,
                "filename": f"config_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json",
            }
            
        except Exception as e:
            logger.error(f"Failed to export configurations: {e}")
            return {"success": False, "error": str(e)}
    
    async def import_configurations(
        self,
        import_data: Dict[str, Any],
        imported_by: str,
        overwrite_existing: bool = False
    ) -> Dict[str, Any]:
        """Import configurations from structured format"""
        try:
            configurations = import_data.get("configurations", [])
            if not configurations:
                return {"success": False, "error": "No configurations found in import data"}
            
            results = []
            errors = []
            
            for i, config_data in enumerate(configurations):
                try:
                    key = config_data["key"]
                    
                    # Check if configuration exists
                    existing = await self.get_configuration_by_key(
                        key=key,
                        scope=ConfigScope(config_data.get("scope", "global")),
                        scope_id=config_data.get("scope_id")
                    )
                    
                    if existing and not overwrite_existing:
                        errors.append({
                            "index": i,
                            "key": key,
                            "error": "Configuration already exists and overwrite is disabled"
                        })
                        continue
                    
                    # Create or update configuration
                    if existing:
                        # Update existing
                        result = await self.update_configuration(
                            config_id=existing.config_id,
                            value=config_data["value"],
                            updated_by=imported_by,
                            change_reason=f"Imported from file (overwrite)"
                        )
                    else:
                        # Create new
                        result = await self.create_configuration(
                            created_by=imported_by,
                            **config_data
                        )
                    
                    if result["success"]:
                        results.append({
                            "key": key,
                            "action": "updated" if existing else "created",
                            "result": result
                        })
                    else:
                        errors.append({
                            "index": i,
                            "key": key,
                            "error": result.get("error", "Unknown error")
                        })
                        
                except Exception as e:
                    errors.append({
                        "index": i,
                        "error": str(e)
                    })
            
            logger.info(f"Imported {len(results)} configurations, {len(errors)} failed")
            
            return {
                "success": True,
                "total_requested": len(configurations),
                "imported_count": len(results),
                "failed_count": len(errors),
                "results": results,
                "errors": errors,
                "completed_at": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Failed to import configurations: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== PRIVATE METHODS ====================
    
    def _get_default_configurations(self) -> List[Dict[str, Any]]:
        """Get default system configurations"""
        return [
            {
                "key": "system.maintenance_mode",
                "value": False,
                "category": ConfigCategory.GENERAL,
                "description": "System maintenance mode toggle",
                "value_type": ConfigValueType.BOOLEAN,
                "access_level": ConfigAccessLevel.ADMIN,
                "requires_restart": False,
            },
            {
                "key": "system.debug_mode",
                "value": False,
                "category": ConfigCategory.GENERAL,
                "description": "Debug mode for development",
                "value_type": ConfigValueType.BOOLEAN,
                "access_level": ConfigAccessLevel.ADMIN,
                "requires_restart": False,
            },
            {
                "key": "api.rate_limit_enabled",
                "value": True,
                "category": ConfigCategory.API,
                "description": "Enable API rate limiting",
                "value_type": ConfigValueType.BOOLEAN,
                "access_level": ConfigAccessLevel.ADMIN,
                "requires_restart": False,
            },
            {
                "key": "api.rate_limit_requests_per_minute",
                "value": 1000,
                "category": ConfigCategory.API,
                "description": "API requests per minute limit",
                "value_type": ConfigValueType.INTEGER,
                "access_level": ConfigAccessLevel.ADMIN,
                "requires_restart": False,
                "validation_rules": {"min": 1, "max": 10000},
            },
            {
                "key": "cache.default_ttl_seconds",
                "value": 300,
                "category": ConfigCategory.CACHE,
                "description": "Default cache TTL in seconds",
                "value_type": ConfigValueType.INTEGER,
                "access_level": ConfigAccessLevel.ADMIN,
                "requires_restart": False,
                "validation_rules": {"min": 60, "max": 3600},
            },
            {
                "key": "llm.default_temperature",
                "value": 0.1,
                "category": ConfigCategory.LLM,
                "description": "Default LLM temperature",
                "value_type": ConfigValueType.FLOAT,
                "access_level": ConfigAccessLevel.INTERNAL,
                "requires_restart": False,
                "validation_rules": {"min": 0.0, "max": 2.0},
            },
            {
                "key": "llm.default_max_tokens",
                "value": 4096,
                "category": ConfigCategory.LLM,
                "description": "Default LLM max tokens",
                "value_type": ConfigValueType.INTEGER,
                "access_level": ConfigAccessLevel.INTERNAL,
                "requires_restart": False,
                "validation_rules": {"min": 256, "max": 32768},
            },
            {
                "key": "security.session_timeout_minutes",
                "value": 30,
                "category": ConfigCategory.SECURITY,
                "description": "User session timeout in minutes",
                "value_type": ConfigValueType.INTEGER,
                "access_level": ConfigAccessLevel.ADMIN,
                "requires_restart": False,
                "validation_rules": {"min": 5, "max": 480},
            },
            {
                "key": "monitoring.metrics_retention_days",
                "value": 30,
                "category": ConfigCategory.MONITORING,
                "description": "Metrics retention period in days",
                "value_type": ConfigValueType.INTEGER,
                "access_level": ConfigAccessLevel.ADMIN,
                "requires_restart": False,
                "validation_rules": {"min": 1, "max": 365},
            },
        ]
    
    async def _create_default_configurations(self):
        """Create default configurations if they don't exist"""
        for default_config in self._default_configs:
            existing = await self.get_configuration_by_key(
                key=default_config["key"],
                scope=ConfigScope.GLOBAL
            )
            
            if not existing:
                await self.create_configuration(
                    created_by="system",
                    **default_config
                )
    
    async def _validate_config_value(
        self,
        value: Any,
        value_type: ConfigValueType,
        validation_rules: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Validate configuration value against type and rules"""
        try:
            # Type validation
            if value_type == ConfigValueType.INTEGER:
                int_value = int(value)
            elif value_type == ConfigValueType.FLOAT:
                float_value = float(value)
            elif value_type == ConfigValueType.BOOLEAN:
                bool_value = bool(value)
            elif value_type == ConfigValueType.JSON:
                if isinstance(value, str):
                    json.loads(value)
                elif not isinstance(value, (dict, list)):
                    return {"valid": False, "error": "JSON value must be object or array"}
            elif value_type == ConfigValueType.LIST:
                if isinstance(value, str):
                    json.loads(value)  # Try parse as JSON
                elif not isinstance(value, list):
                    return {"valid": False, "error": "List value must be array"}
            
            # Custom validation rules
            if validation_rules:
                if value_type == ConfigValueType.INTEGER:
                    int_val = int(value)
                    if "min" in validation_rules and int_val < validation_rules["min"]:
                        return {"valid": False, "error": f"Value must be >= {validation_rules['min']}"}
                    if "max" in validation_rules and int_val > validation_rules["max"]:
                        return {"valid": False, "error": f"Value must be <= {validation_rules['max']}"}
                
                elif value_type == ConfigValueType.FLOAT:
                    float_val = float(value)
                    if "min" in validation_rules and float_val < validation_rules["min"]:
                        return {"valid": False, "error": f"Value must be >= {validation_rules['min']}"}
                    if "max" in validation_rules and float_val > validation_rules["max"]:
                        return {"valid": False, "error": f"Value must be <= {validation_rules['max']}"}
                
                elif value_type == ConfigValueType.STRING:
                    str_val = str(value)
                    if "min_length" in validation_rules and len(str_val) < validation_rules["min_length"]:
                        return {"valid": False, "error": f"String must be at least {validation_rules['min_length']} characters"}
                    if "max_length" in validation_rules and len(str_val) > validation_rules["max_length"]:
                        return {"valid": False, "error": f"String must be at most {validation_rules['max_length']} characters"}
                    if "pattern" in validation_rules:
                        import re
                        if not re.match(validation_rules["pattern"], str_val):
                            return {"valid": False, "error": "String does not match required pattern"}
            
            return {"valid": True}
            
        except Exception as e:
            return {"valid": False, "error": f"Validation failed: {str(e)}"}
    
    async def _store_configuration(self, config: ConfigurationItem):
        """Store configuration in Neo4j"""
        async with self.neo4j_manager.get_session() as session:
            query = """
                MERGE (c:Configuration {config_id: $config_id})
                SET c += $config_data
            """
            
            await session.run(query, {
                "config_id": config.config_id,
                "config_data": config.model_dump()
            })
    
    async def _store_configuration_change(self, change: ConfigurationChange):
        """Store configuration change record"""
        async with self.neo4j_manager.get_session() as session:
            query = """
                MATCH (c:Configuration {config_id: $config_id})
                CREATE (c)-[:HAS_CHANGE]->(ch:ConfigurationChange)
                SET ch += $change_data
            """
            
            await session.run(query, {
                "config_id": change.config_id,
                "change_data": change.model_dump()
            })
    
    async def _cache_configuration(self, config: ConfigurationItem):
        """Cache configuration in Redis"""
        cache_key = f"config:{config.scope.value}:{config.scope_id or 'global'}:{config.key}"
        
        await self.redis_manager.setex(
            cache_key,
            self._cache_ttl,
            json.dumps(config.model_dump())
        )
    
    async def _get_cached_configuration(self, config_id: str) -> Optional[ConfigurationItem]:
        """Get configuration from cache"""
        try:
            cache_key = f"config:id:{config_id}"
            cached = await self.redis_manager.get(cache_key)
            if cached:
                config_data = json.loads(cached)
                return ConfigurationItem(**config_data)
            return None
        except Exception:
            return None
    
    async def _remove_cached_configuration(self, config_id: str):
        """Remove configuration from cache"""
        try:
            cache_key = f"config:id:{config_id}"
            await self.redis_manager.delete(cache_key)
        except Exception:
            pass
    
    async def _invalidate_dependent_caches(self, config_id: str):
        """Invalidate caches that might depend on this configuration"""
        # This is a simplified implementation
        # In a real system, you'd track dependencies more carefully
        try:
            pattern = "config:*"
            keys = await self.redis_manager.keys(pattern)
            if keys:
                await self.redis_manager.delete(*keys)
        except Exception:
            pass
    
    def _encrypt_value(self, value: Any) -> str:
        """Encrypt sensitive value (simplified implementation)"""
        # In production, use proper encryption like AES-256
        import base64
        import hashlib
        
        # Simple reversible encoding for demo purposes
        serialized = json.dumps(value)
        encoded = base64.b64encode(serialized.encode()).decode()
        
        # Add checksum
        checksum = hashlib.md5(encoded.encode()).hexdigest()[:8]
        return f"enc:{checksum}:{encoded}"
    
    def _decrypt_value(self, encrypted_value: str) -> Any:
        """Decrypt sensitive value (simplified implementation)"""
        if not encrypted_value or not encrypted_value.startswith("enc:"):
            return encrypted_value
        
        try:
            parts = encrypted_value.split(":", 2)
            if len(parts) != 3:
                return encrypted_value
            
            _, checksum, encoded = parts
            
            # Verify checksum
            calculated_checksum = hashlib.md5(encoded.encode()).hexdigest()[:8]
            if calculated_checksum != checksum:
                return "***DECRYPTION_FAILED***"
            
            # Decode
            import base64
            decoded = base64.b64decode(encoded.encode()).decode()
            return json.loads(decoded)
            
        except Exception:
            return "***DECRYPTION_ERROR***"


# Global configuration manager instance
admin_config_manager = AdminConfigManager()