# ai-pms-app/workflows/dynamic/rules/__init__.py
"""
Simplified Workflow Rules Engine
Extracts essential reasoning logic for workflow decision making
"""

from .core.structures import WorkflowFact, WorkflowRule, RuleResult
from .core.pattern_matching import SimplePatternMatcher
from .core.inference_engine import SimpleInferenceEngine
from .workflow_engine import WorkflowRuleEngine

__all__ = [
    'WorkflowFact',
    'WorkflowRule', 
    'RuleResult',
    'SimplePatternMatcher',
    'SimpleInferenceEngine',
    'WorkflowRuleEngine'
]

logger = logging.getLogger(__name__)
logger.info("Simplified workflow rules engine loaded")