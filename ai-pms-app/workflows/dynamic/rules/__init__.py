# ai-pms-app/workflows/dynamic/rules/__init__.py
"""
Enhanced Workflow Rules Engine with Adaptive Learning
Extracts essential reasoning logic and adds adaptive learning capabilities for workflow decision making
"""

import logging

from .core.structures import WorkflowFact, WorkflowRule, RuleResult
from .core.pattern_matching import SimplePatternMatcher
from .core.inference_engine import SimpleInferenceEngine
from .core.adaptive_engine import AdaptiveRuleEngine, AdaptiveConfig, RulePerformance
from .enhanced_workflow_engine import EnhancedWorkflowRuleEngine
from .adaptive_validation import AdaptiveWorkflowValidator
from .workflow_engine import WorkflowRuleEngine
from .domain.staff_rules import StaffCoordinationRules
from .domain.guest_rules import GuestServiceRules
from .domain.room_rules import RoomManagementRules
from .domain.reservation_rules import ReservationRules
from .config import WorkflowRuleConfig

__all__ = [
    # Core Components
    'WorkflowFact',
    'WorkflowRule', 
    'RuleResult',
    'SimplePatternMatcher',
    'SimpleInferenceEngine',
    
    # Adaptive Components
    'AdaptiveRuleEngine',
    'AdaptiveConfig',
    'RulePerformance',
    'EnhancedWorkflowRuleEngine',
    'AdaptiveWorkflowValidator',
    
    # Domain Rules
    'StaffCoordinationRules',
    'GuestServiceRules',
    'RoomManagementRules',
    'ReservationRules',
    
    # Configuration
    'WorkflowRuleConfig',
    
    # Legacy Support
    'WorkflowRuleEngine'
]

logger = logging.getLogger(__name__)
logger.info("Enhanced workflow rules engine with adaptive learning loaded")