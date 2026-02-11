"""
Reasoning Engine Interface for Hotel AI Systems
Common interface for all reasoning strategies
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class ReasoningStrategy(Enum):
    """Different reasoning strategies available"""
    RULE_BASED = "rule_based"
    PROBABILISTIC = "probabilistic"
    TEMPORAL = "temporal"
    HYBRID = "hybrid"
    META_REASONING = "meta_reasoning"

class InferenceType(Enum):
    """Types of inference operations"""
    FORWARD_CHAINING = "forward_chaining"
    BACKWARD_CHAINING = "backward_chaining"
    BIDIRECTIONAL = "bidirectional"
    ABDUCTIVE = "abductive"
    INDUCTIVE = "inductive"

class ReasoningMode(Enum):
    """Reasoning operation modes"""
    EXACT = "exact"  # Deterministic reasoning
    APPROXIMATE = "approximate"  # Probabilistic reasoning
    TEMPORAL = "temporal"  # Time-based reasoning
    CONTEXTUAL = "contextual"  # Context-aware reasoning
    UNCERTAIN = "uncertain"  # Uncertainty handling

@dataclass
class Fact:
    """A fact in the reasoning system"""
    id: str
    predicate: str
    subject: str
    object: Any
    confidence: float = 1.0
    timestamp: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    source: Optional[str] = None
    expiration_time: Optional[str] = None

@dataclass
class Rule:
    """A rule in the reasoning system"""
    id: str
    name: str
    conditions: List[Dict[str, Any]]
    conclusions: List[Dict[str, Any]]
    priority: int = 1
    confidence: float = 1.0
    strategy: ReasoningStrategy = ReasoningStrategy.RULE_BASED
    active: bool = True
    conditions_evaluated: int = 0
    times_fired: int = 0
    last_fired: Optional[str] = None

@dataclass
class Goal:
    """A goal to achieve through reasoning"""
    id: str
    description: str
    target_predicate: str
    target_conditions: Dict[str, Any]
    strategy: ReasoningStrategy = ReasoningStrategy.RULE_BASED
    timeout_seconds: int = 300
    priority: int = 1
    context: Optional[Dict[str, Any]] = None

@dataclass
class InferenceResult:
    """Result of reasoning operation"""
    success: bool
    conclusions: List[Fact]
    reasoning_path: List[str]
    confidence: float = 1.0
    strategy_used: ReasoningStrategy = ReasoningStrategy.RULE_BASED
    inference_time_ms: int = 0
    explanation: Optional[str] = None
    conflicting_facts: List[Fact] = None
    alternative_paths: List[List[str]] = None

@dataclass
class Explanation:
    """Explanation of reasoning process"""
    inference_id: str
    steps: List[Dict[str, Any]]
    rule_applications: List[str]
    fact_chain: List[str]
    confidence_progression: List[float]
    alternative_explanations: List[str]
    total_time_ms: int = 0
    strategy_switches: List[Dict[str, str]] = None

@dataclass
class Uncertainty:
    """Uncertainty representation"""
    fact_id: str
    probability: float
    confidence_interval: Tuple[float, float]
    evidence: List[str]
    last_updated: str
    calculation_method: str = "bayesian"

class ReasoningInterface(ABC):
    """Common interface for all reasoning components"""
    
    def __init__(self, name: str, strategy: ReasoningStrategy):
        self.name = name
        self.strategy = strategy
        self.is_initialized = False
        self.performance_metrics = {
            "total_inferences": 0,
            "successful_inferences": 0,
            "average_confidence": 1.0,
            "average_time_ms": 0,
            "errors": 0
        }
    
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the reasoning component"""
        pass
    
    @abstractmethod
    async def add_fact(self, fact: Fact) -> bool:
        """Add a fact to the reasoning system"""
        pass
    
    @abstractmethod
    async def remove_fact(self, fact_id: str) -> bool:
        """Remove a fact from the reasoning system"""
        pass
    
    @abstractmethod
    async def add_rule(self, rule: Rule) -> bool:
        """Add a rule to the reasoning system"""
        pass
    
    @abstractmethod
    async def remove_rule(self, rule_id: str) -> bool:
        """Remove a rule from the reasoning system"""
        pass
    
    @abstractmethod
    async def infer(self, goal: Goal, facts: List[Fact] = None, 
                 rules: List[Rule] = None) -> InferenceResult:
        """Perform inference to achieve a goal"""
        pass
    
    @abstractmethod
    async def explain(self, inference_id: str) -> Explanation:
        """Explain how a conclusion was reached"""
        pass
    
    @abstractmethod
    async def get_confidence(self, fact_id: str) -> float:
        """Get confidence level for a fact"""
        pass
    
    @abstractmethod
    async def detect_conflicts(self, facts: List[Fact] = None) -> List[Tuple[Fact, Fact]]:
        """Detect conflicting facts"""
        pass
    
    @abstractmethod
    async def resolve_conflicts(self, conflicts: List[Tuple[Fact, Fact]]) -> List[Fact]:
        """Resolve conflicting facts"""
        pass
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for this reasoning component"""
        return self.performance_metrics.copy()
    
    async def update_performance_metrics(self, success: bool, time_ms: int, confidence: float):
        """Update performance metrics"""
        self.performance_metrics["total_inferences"] += 1
        if success:
            self.performance_metrics["successful_inferences"] += 1
        
        # Update averages
        total = self.performance_metrics["total_inferences"]
        successful = self.performance_metrics["successful_inferences"]
        self.performance_metrics["average_confidence"] = (
            (self.performance_metrics["average_confidence"] * (total - 1) + confidence
        ) / total
        
        self.performance_metrics["average_time_ms"] = (
            (self.performance_metrics["average_time_ms"] * (total - 1) + time_ms
        ) / total
        
        logger.debug(f"Updated performance metrics for {self.name}: {self.performance_metrics}")
    
    def get_strategy(self) -> ReasoningStrategy:
        """Get the reasoning strategy"""
        return self.strategy
    
    async def cleanup(self):
        """Cleanup resources"""
        pass

# Factory for creating reasoning components
class ReasoningComponentFactory:
    """Factory for creating reasoning components"""
    
    @staticmethod
    def create_reasoner(strategy: ReasoningStrategy, config: Dict[str, Any] = None):
        """Create a reasoner based on strategy"""
        if strategy == ReasoningStrategy.RULE_BASED:
            from .rule_engine import RuleEngine
            return RuleEngine(config or {})
        elif strategy == ReasoningStrategy.PROBABILISTIC:
            from .probabilistic_engine import ProbabilisticEngine
            return ProbabilisticEngine(config or {})
        elif strategy == ReasoningStrategy.TEMPORAL:
            from .temporal_engine import TemporalEngine
            return TemporalEngine(config or {})
        elif strategy == ReasoningStrategy.HYBRID:
            from .hybrid_engine import HybridEngine
            return HybridEngine(config or {})
        elif strategy == ReasoningStrategy.META_REASONING:
            from .meta_reasoning_engine import MetaReasoningEngine
            return MetaReasoningEngine(config or {})
        else:
            raise ValueError(f"Unsupported reasoning strategy: {strategy}")

# Utility functions for reasoning systems
def normalize_confidence(confidence: float) -> float:
    """Normalize confidence to 0-1 range"""
    return max(0.0, min(1.0, confidence))

def calculate_certainty(probability: float, confidence: float) -> float:
    """Calculate certainty from probability and confidence"""
    return probability * confidence

def format_explanation(explanation: Explanation) -> str:
    """Format explanation for display"""
    if not explanation.steps:
        return "No explanation available"
    
    formatted = f"Reasoning Path for {explanation.inference_id}:\n"
    for i, step in enumerate(explanation.steps, 1):
        formatted += f"  {i}. {step.get('description', 'Unknown step')}\n"
    
    formatted += f"Final Confidence: {explanation.confidence_progression[-1] if explanation.confidence_progression else 'N/A'}\n"
    formatted += f"Total Time: {explanation.total_time_ms}ms\n"
    
    if explanation.alternative_explanations:
        formatted += "Alternative Paths:\n"
        for alt in explanation.alternative_explanations:
            formatted += f"  - {alt}\n"
    
    return formatted

# Conflict resolution utilities
class ConflictResolution:
    """Utilities for resolving conflicts in reasoning"""
    
    @staticmethod
    def temporal_conflict_resolution(fact1: Fact, fact2: Fact) -> Fact:
        """Resolve temporal conflicts by choosing the most recent"""
        if fact1.timestamp and fact2.timestamp:
            return fact1 if fact1.timestamp > fact2.timestamp else fact2
        return fact1  # Default fallback
    
    @staticmethod
    def confidence_conflict_resolution(fact1: Fact, fact2: Fact) -> Fact:
        """Resolve conflicts by choosing the fact with higher confidence"""
        return fact1 if fact1.confidence > fact2.confidence else fact2
    
    @staticmethod
    def source_reliability_conflict_resolution(fact1: Fact, fact2: Fact, 
                                        source_reliability: Dict[str, float]) -> Fact:
        """Resolve conflicts based on source reliability"""
        reliability1 = source_reliability.get(fact1.source or "", 0.5)
        reliability2 = source_reliability.get(fact2.source or "", 0.5)
        return fact1 if reliability1 > reliability2 else fact2

# Validation utilities
class ReasoningValidator:
    """Utilities for validating reasoning components"""
    
    @staticmethod
    def validate_fact(fact: Fact) -> List[str]:
        """Validate a fact and return list of issues"""
        issues = []
        
        if not fact.id:
            issues.append("Fact ID is required")
        if not fact.predicate:
            issues.append("Fact predicate is required")
        if not fact.subject:
            issues.append("Fact subject is required")
        if fact.confidence < 0 or fact.confidence > 1:
            issues.append("Fact confidence must be between 0 and 1")
        
        return issues
    
    @staticmethod
    def validate_rule(rule: Rule) -> List[str]:
        """Validate a rule and return list of issues"""
        issues = []
        
        if not rule.id:
            issues.append("Rule ID is required")
        if not rule.name:
            issues.append("Rule name is required")
        if not rule.conditions:
            issues.append("Rule conditions are required")
        if not rule.conclusions:
            issues.append("Rule conclusions are required")
        if rule.priority < 1:
            issues.append("Rule priority must be positive")
        if rule.confidence < 0 or rule.confidence > 1:
            issues.append("Rule confidence must be between 0 and 1")
        
        return issues
    
    @staticmethod
    def validate_goal(goal: Goal) -> List[str]:
        """Validate a goal and return list of issues"""
        issues = []
        
        if not goal.id:
            issues.append("Goal ID is required")
        if not goal.target_predicate:
            issues.append("Goal target predicate is required")
        if goal.timeout_seconds <= 0:
            issues.append("Goal timeout must be positive")
        if goal.priority < 1:
            issues.append("Goal priority must be positive")
        
        return issues