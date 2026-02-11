# ai-pms-app/workflows/dynamic/rules/core/structures.py
"""
Simplified workflow rule data structures
Extracted and streamlined from reasoning engine interface
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid


@dataclass
class WorkflowFact:
    """Simplified fact structure for workflow rules"""
    id: str
    predicate: str
    subject: str
    object: Any
    confidence: float = 1.0
    timestamp: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    source: str = "workflow"
    expiration_time: Optional[str] = None
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
        if not self.id:
            self.id = str(uuid.uuid4())


@dataclass
class WorkflowRule:
    """Simplified rule structure for workflow decision making"""
    id: str
    name: str
    conditions: List[Dict[str, Any]]
    actions: List[Dict[str, Any]]
    priority: int = 1
    confidence: float = 1.0
    active: bool = True
    category: str = "general"
    description: str = ""
    
    # Performance tracking
    times_applied: int = 0
    last_applied: Optional[str] = None
    success_rate: float = 1.0
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())


@dataclass
class RuleResult:
    """Result of rule application"""
    rule_id: str
    rule_name: str
    success: bool
    confidence: float
    actions_taken: List[Dict[str, Any]] = field(default_factory=list)
    explanation: str = ""
    processing_time_ms: int = 0
    conflicting_results: List[Dict[str, Any]] = field(default_factory=list)
    
    def add_action(self, action_type: str, action_data: Dict[str, Any]):
        """Add an action that was taken"""
        self.actions_taken.append({
            "type": action_type,
            "data": action_data,
            "timestamp": datetime.utcnow().isoformat()
        })


@dataclass
class RuleConflict:
    """Represents a conflict between rule results"""
    fact_id: str
    conflicting_results: List[RuleResult]
    resolution_strategy: str = "confidence_based"
    resolved_result: Optional[RuleResult] = None
    resolution_explanation: str = ""


@dataclass
class RuleEvaluationContext:
    """Context for rule evaluation"""
    workflow_state: Dict[str, Any]
    available_facts: List[WorkflowFact]
    evaluation_timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    rule_categories: List[str] = field(default_factory=list)
    max_confidence_threshold: float = 0.5
    enable_conflict_resolution: bool = True
    
    def get_fact_by_predicate(self, predicate: str) -> List[WorkflowFact]:
        """Get facts matching a predicate"""
        return [fact for fact in self.available_facts if fact.predicate == predicate]
    
    def get_fact_by_subject(self, subject: str) -> List[WorkflowFact]:
        """Get facts matching a subject"""
        return [fact for fact in self.available_facts if fact.subject == subject]


# Utility functions for creating common structures
def create_fact(predicate: str, subject: str, object: Any, confidence: float = 1.0, **kwargs) -> WorkflowFact:
    """Create a workflow fact with default values"""
    return WorkflowFact(
        id=str(uuid.uuid4()),
        predicate=predicate,
        subject=subject,
        object=object,
        confidence=confidence,
        **kwargs
    )


def create_rule(id: str, name: str, conditions: List[Dict], actions: List[Dict], **kwargs) -> WorkflowRule:
    """Create a workflow rule with default values"""
    return WorkflowRule(
        id=id,
        name=name,
        conditions=conditions,
        actions=actions,
        **kwargs
    )


def extract_facts_from_state(state: Dict[str, Any]) -> List[WorkflowFact]:
    """Extract workflow facts from state dictionary"""
    facts = []
    
    # Extract basic request facts
    if "request_text" in state:
        facts.append(create_fact(
            "has_request", "workflow", state["request_text"], 1.0
        ))
    
    if "intent" in state:
        facts.append(create_fact(
            "has_intent", "workflow", state["intent"], state.get("confidence", 1.0)
        ))
    
    # Extract agent coordination facts
    if "primary_agent_id" in state:
        facts.append(create_fact(
            "has_primary_agent", "workflow", state["primary_agent_id"], 1.0
        ))
    
    if "involved_departments" in state:
        for dept in state["involved_departments"]:
            facts.append(create_fact(
                "involves_department", "workflow", dept, 1.0
            ))
    
    # Extract hotel-specific facts
    if "requires_rooms" in state and state["requires_rooms"]:
        facts.append(create_fact(
            "requires_rooms", "workflow", True, 1.0
        ))
    
    if "requires_guests" in state and state["requires_guests"]:
        facts.append(create_fact(
            "requires_guests", "workflow", True, 1.0
        ))
    
    return facts