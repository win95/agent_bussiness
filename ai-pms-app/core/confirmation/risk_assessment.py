# app/core/confirmation/risk_assessment.py
"""
Risk assessment for tool actions
Evaluates risk levels and required confirmation factors
"""

import logging
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any

from .confirmation_types import (
    RiskLevel,
    ConfirmationFactor,
    ToolRiskConfig,
    ConfirmationConfig
)

logger = logging.getLogger(__name__)


class RiskAssessment:
    """Assess risk levels for tool actions"""
    
    def __init__(self):
        self._config: Optional[ConfirmationConfig] = None
        self._config_path = Path(__file__).parent.parent.parent / "templates" / "data" / "tool_confirmation_config.yaml"
    
    async def load_config(self) -> ConfirmationConfig:
        """Load confirmation configuration from YAML file"""
        try:
            if self._config_path.exists():
                with open(self._config_path, 'r') as f:
                    config_data = yaml.safe_load(f)
                    self._config = ConfirmationConfig(**config_data)
                    logger.info("Loaded confirmation configuration from file")
            else:
                # Create default configuration
                self._config = self._create_default_config()
                await self._save_config(self._config)
                logger.info("Created default confirmation configuration")
            
            return self._config
            
        except Exception as e:
            logger.error(f"Failed to load confirmation config: {str(e)}")
            # Return default configuration as fallback
            self._config = self._create_default_config()
            return self._config
    
    async def get_tool_risk(self, tool_name: str, action: str) -> Optional[ToolRiskConfig]:
        """Get risk configuration for specific tool and action"""
        config = await self.load_config()
        
        # Check high risk tools
        for tool_config in config.high_risk_tools:
            if tool_config.tool_name == tool_name and action in tool_config.actions:
                return tool_config
        
        # Check medium risk tools
        for tool_config in config.medium_risk_tools:
            if tool_config.tool_name == tool_name and action in tool_config.actions:
                return tool_config
        
        # Check low risk tools
        for tool_config in config.low_risk_tools:
            if tool_config.tool_name == tool_name and action in tool_config.actions:
                return tool_config
        
        # No confirmation required
        return None
    
    def _create_default_config(self) -> ConfirmationConfig:
        """Create default confirmation configuration"""
        return ConfirmationConfig(
            high_risk_tools=[
                ToolRiskConfig(
                    tool_name="enhanced_reservation_tool",
                    actions=["create", "modify", "checkout"],
                    risk_level=RiskLevel.HIGH,
                    required_factors=[ConfirmationFactor.EMAIL, ConfirmationFactor.SMS],
                    timeout_seconds=300
                ),
                ToolRiskConfig(
                    tool_name="apartment_tool",
                    actions=["create_lease"],
                    risk_level=RiskLevel.HIGH,
                    required_factors=[ConfirmationFactor.EMAIL, ConfirmationFactor.SMS],
                    timeout_seconds=300
                ),
                ToolRiskConfig(
                    tool_name="apartment_tool",
                    actions=["create_maintenance_request"],
                    risk_level=RiskLevel.HIGH,
                    required_factors=[ConfirmationFactor.EMAIL, ConfirmationFactor.SMS],
                    timeout_seconds=300
                )
            ],
            medium_risk_tools=[
                ToolRiskConfig(
                    tool_name="apartment_tool",
                    actions=["create_property", "create_unit", "create_tenant"],
                    risk_level=RiskLevel.MEDIUM,
                    required_factors=[ConfirmationFactor.EMAIL],
                    timeout_seconds=300
                ),
                ToolRiskConfig(
                    tool_name="enhanced_reservation_tool",
                    actions=["create", "checkin"],
                    risk_level=RiskLevel.MEDIUM,
                    required_factors=[ConfirmationFactor.EMAIL],
                    timeout_seconds=300
                ),
                ToolRiskConfig(
                    tool_name="apartment_tool",
                    actions=["lease_renewal", "process_lease_renewal"],
                    risk_level=RiskLevel.MEDIUM,
                    required_factors=[ConfirmationFactor.EMAIL],
                    timeout_seconds=300
                )
            ],
            low_risk_tools=[
                ToolRiskConfig(
                    tool_name="room_tool",
                    actions=["update_status"],
                    risk_level=RiskLevel.LOW,
                    required_factors=[ConfirmationFactor.IN_APP],
                    timeout_seconds=300
                ),
                ToolRiskConfig(
                    tool_name="agent_tool",
                    actions=["set_status", "assign"],
                    risk_level=RiskLevel.LOW,
                    required_factors=[ConfirmationFactor.IN_APP],
                    timeout_seconds=300
                ),
                ToolRiskConfig(
                    tool_name="apartment_tool",
                    actions=["update_unit_availability"],
                    risk_level=RiskLevel.LOW,
                    required_factors=[ConfirmationFactor.IN_APP],
                    timeout_seconds=300
                )
            ]
        )
    
    async def _save_config(self, config: ConfirmationConfig):
        """Save configuration to YAML file"""
        try:
            # Ensure directory exists
            self._config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert to dictionary and save
            config_dict = config.dict()
            with open(self._config_path, 'w') as f:
                yaml.dump(config_dict, f, default_flow_style=False, indent=2)
            
            logger.info(f"Saved confirmation configuration to {self._config_path}")
            
        except Exception as e:
            logger.error(f"Failed to save confirmation config: {str(e)}")
    
    async def update_tool_risk(self, tool_risk_config: ToolRiskConfig):
        """Update risk configuration for a specific tool"""
        config = await self.load_config()
        
        # Remove existing configuration for this tool and actions
        self._remove_tool_config(config, tool_risk_config.tool_name)
        
        # Add new configuration based on risk level
        if tool_risk_config.risk_level == RiskLevel.HIGH:
            config.high_risk_tools.append(tool_risk_config)
        elif tool_risk_config.risk_level == RiskLevel.MEDIUM:
            config.medium_risk_tools.append(tool_risk_config)
        else:
            config.low_risk_tools.append(tool_risk_config)
        
        # Save updated configuration
        await self._save_config(config)
        self._config = config
        
        logger.info(f"Updated risk configuration for {tool_risk_config.tool_name}")
    
    def _remove_tool_config(self, config: ConfirmationConfig, tool_name: str):
        """Remove existing configuration for a tool"""
        # Remove from all risk levels
        config.high_risk_tools = [
            tc for tc in config.high_risk_tools if tc.tool_name != tool_name
        ]
        config.medium_risk_tools = [
            tc for tc in config.medium_risk_tools if tc.tool_name != tool_name
        ]
        config.low_risk_tools = [
            tc for tc in config.low_risk_tools if tc.tool_name != tool_name
        ]
    
    async def get_all_tool_configs(self) -> Dict[str, List[ToolRiskConfig]]:
        """Get all tool configurations grouped by risk level"""
        config = await self.load_config()
        
        return {
            "high": config.high_risk_tools,
            "medium": config.medium_risk_tools,
            "low": config.low_risk_tools
        }
    
    async def assess_action_risk(
        self,
        tool_name: str,
        action: str,
        params: Dict[str, Any]
    ) -> RiskLevel:
        """Dynamically assess risk based on action parameters"""
        tool_config = await self.get_tool_risk(tool_name, action)
        
        if not tool_config:
            return RiskLevel.LOW  # No confirmation required
        
        # Dynamic risk assessment based on parameters
        base_risk = tool_config.risk_level
        
        # Escalate risk for certain parameter patterns
        if self._has_high_risk_params(params):
            return RiskLevel.HIGH
        elif self._has_medium_risk_params(params):
            return RiskLevel.MEDIUM
        
        return base_risk
    
    def _has_high_risk_params(self, params: Dict[str, Any]) -> bool:
        """Check if parameters indicate high risk"""
        high_risk_keywords = [
            "payment", "billing", "credit_card", "bank_account",
            "delete", "remove", "cancel", "terminate"
        ]
        
        for key, value in params.items():
            key_lower = key.lower()
            value_str = str(value).lower()
            
            if any(keyword in key_lower or keyword in value_str for keyword in high_risk_keywords):
                return True
        
        # Check for high monetary amounts
        if "amount" in params and isinstance(params["amount"], (int, float)):
            if params["amount"] > 10000:  # High threshold
                return True
        
        return False
    
    def _has_medium_risk_params(self, params: Dict[str, Any]) -> bool:
        """Check if parameters indicate medium risk"""
        medium_risk_keywords = [
            "modify", "update", "change", "personal_info",
            "contact", "address"
        ]
        
        for key, value in params.items():
            key_lower = key.lower()
            value_str = str(value).lower()
            
            if any(keyword in key_lower or keyword in value_str for keyword in medium_risk_keywords):
                return True
        
        # Check for medium monetary amounts
        if "amount" in params and isinstance(params["amount"], (int, float)):
            if 1000 <= params["amount"] <= 10000:  # Medium threshold
                return True
        
        return False