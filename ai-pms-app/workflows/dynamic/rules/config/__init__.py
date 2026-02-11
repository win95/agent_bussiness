# ai-pms-app/workflows/dynamic/rules/config/__init__.py
"""
External rule configuration loader
Loads and manages external rule definitions
"""

import logging
import yaml
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class WorkflowRuleConfig:
    """Loader for external workflow rule configuration"""
    
    _loaded = False
    _config_cache: Optional[Dict[str, Any]] = None
    
    @classmethod
    def load_config(cls) -> Dict[str, Any]:
        """Load workflow rule configuration from YAML file"""
        if cls._loaded and cls._config_cache:
            return cls._config_cache
        
        try:
            config_path = Path(__file__).parent / "workflow_rules.yaml"
            
            if not config_path.exists():
                logger.warning(f"Workflow rules config file not found: {config_path}")
                cls._config_cache = {}
                cls._loaded = True
                return cls._config_cache
            
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            # Validate configuration structure
            cls._validate_config(config_data)
            
            cls._config_cache = config_data
            cls._loaded = True
            
            logger.info(f"Loaded workflow rule configuration from {config_path}")
            return cls._config_cache
            
        except Exception as e:
            logger.error(f"Failed to load workflow rule configuration: {e}")
            cls._config_cache = {}
            cls._loaded = True
            return cls._config_cache
    
    @classmethod
    def _validate_config(cls, config: Dict[str, Any]):
        """Validate configuration structure"""
        required_sections = ["rule_categories", "rule_definitions", "conflict_resolution", 
                          "performance_monitoring", "rule_engine_config"]
        
        for section in required_sections:
            if section not in config:
                raise ValueError(f"Missing required configuration section: {section}")
        
        # Validate rule categories
        categories = config.get("rule_categories", {})
        required_categories = ["staff_coordination", "guest_service", "room_management", "reservation"]
        for category in required_categories:
            if category not in categories:
                logger.warning(f"Missing rule category configuration: {category}")
        
        # Validate rule definitions
        rule_definitions = config.get("rule_definitions", {})
        for rule_name, rule_def in rule_definitions.items():
            if not cls._validate_rule_definition(rule_name, rule_def):
                logger.warning(f"Invalid rule definition: {rule_name}")
    
    @classmethod
    def _validate_rule_definition(cls, rule_name: str, rule_def: Dict[str, Any]) -> bool:
        """Validate individual rule definition"""
        required_fields = ["name", "category", "enabled", "priority", "confidence", "conditions", "actions"]
        
        for field in required_fields:
            if field not in rule_def:
                logger.warning(f"Rule {rule_name} missing required field: {field}")
                return False
        
        # Validate conditions and actions are lists
        if not isinstance(rule_def.get("conditions", []), list):
            logger.warning(f"Rule {rule_name} conditions must be a list")
            return False
        
        if not isinstance(rule_def.get("actions", []), list):
            logger.warning(f"Rule {rule_name} actions must be a list")
            return False
        
        return True
    
    @classmethod
    def get_rule_categories(cls) -> Dict[str, Any]:
        """Get rule categories configuration"""
        config = cls.load_config()
        return config.get("rule_categories", {})
    
    @classmethod
    def get_rule_definitions(cls) -> Dict[str, Any]:
        """Get rule definitions configuration"""
        config = cls.load_config()
        return config.get("rule_definitions", {})
    
    @classmethod
    def get_conflict_resolution_config(cls) -> Dict[str, Any]:
        """Get conflict resolution configuration"""
        config = cls.load_config()
        return config.get("conflict_resolution", {})
    
    @classmethod
    def get_performance_config(cls) -> Dict[str, Any]:
        """Get performance monitoring configuration"""
        config = cls.load_config()
        return config.get("performance_monitoring", {})
    
    @classmethod
    def get_engine_config(cls) -> Dict[str, Any]:
        """Get rule engine configuration"""
        config = cls.load_config()
        return config.get("rule_engine_config", {})
    
    @classmethod
    def is_category_enabled(cls, category: str) -> bool:
        """Check if a rule category is enabled"""
        categories = cls.get_rule_categories()
        return categories.get(category, {}).get("enabled", False)
    
    @classmethod
    def get_category_priority_threshold(cls, category: str) -> float:
        """Get priority threshold for a rule category"""
        categories = cls.get_rule_categories()
        return categories.get(category, {}).get("priority_threshold", 0.5)
    
    @classmethod
    def get_rules_by_category(cls, category: str) -> Dict[str, Any]:
        """Get all rule definitions for a specific category"""
        rule_definitions = cls.get_rule_definitions()
        category_rules = {}
        
        for rule_name, rule_def in rule_definitions.items():
            if rule_def.get("category") == category:
                category_rules[rule_name] = rule_def
        
        return category_rules
    
    @classmethod
    def reload_config(cls):
        """Force reload of configuration"""
        cls._loaded = False
        cls._config_cache = None
        return cls.load_config()