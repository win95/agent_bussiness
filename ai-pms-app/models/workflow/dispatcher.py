"""
Workflow Dispatcher and Analysis Models
Consolidated from multiple locations:
- workflows/dynamic/dispatcher.py
- application/workflows/dynamic/dispatcher.py
- app/workflows/dynamic/dispatcher.py
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class InitialAnalysis(BaseModel):
    """Initial analysis result from dispatcher"""

    intent: str
    confidence: float = Field(ge=0.0, le=1.0)
    entities: Dict[str, Any] = Field(default_factory=dict)
    suggested_tasks: List[str] = Field(default_factory=list)
    priority: Optional[str] = None
    estimated_complexity: Optional[str] = None
    requires_human_input: bool = False
    analysis_metadata: Dict[str, Any] = Field(default_factory=dict)


class FlowDecision(BaseModel):
    """Flow decision from analysis"""

    decision: str  # continue, switch, parallel, stop, pending_human
    reasoning: str
    confidence: float = Field(ge=0.0, le=1.0)
    next_step: Optional[str] = None
    branch_conditions: Dict[str, Any] = Field(default_factory=dict)
    decision_metadata: Dict[str, Any] = Field(default_factory=dict)


__all__ = ["InitialAnalysis", "FlowDecision"]
