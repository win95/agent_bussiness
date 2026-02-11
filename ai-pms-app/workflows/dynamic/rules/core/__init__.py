# ai-pms-app/workflows/dynamic/rules/core/__init__.py
"""
Core workflow rule components
Simplified data structures and pattern matching algorithms
"""

from .structures import WorkflowFact, WorkflowRule, RuleResult
from .pattern_matching import SimplePatternMatcher
from .inference_engine import SimpleInferenceEngine

__all__ = [
    'WorkflowFact',
    'WorkflowRule',
    'RuleResult', 
    'SimplePatternMatcher',
    'SimpleInferenceEngine'
]