"""
Analytics and ML Models
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class MLModelConfig(BaseModel):
    """Machine learning model configuration"""

    model_type: str  # classification, regression, clustering
    algorithm: Optional[str] = None
    hyperparameters: Dict[str, Any] = Field(default_factory=dict)
    training_data_path: Optional[str] = None
    validation_split: float = Field(default=0.2, ge=0.1, le=0.5)
    metrics: List[str] = Field(default_factory=lambda: ["accuracy", "precision", "recall"])


class OperationsAnalytics(BaseModel):
    """Operations analytics models"""

    period_start: datetime
    period_end: datetime
    total_operations: int = Field(ge=0)
    successful_operations: int = Field(ge=0)
    failed_operations: int = Field(ge=0)
    average_duration_minutes: Optional[float] = None
    resource_utilization: Dict[str, float] = Field(default_factory=dict)
    error_rates: Dict[str, float] = Field(default_factory=dict)
    performance_scores: Dict[str, float] = Field(default_factory=dict)


__all__ = ["MLModelConfig", "OperationsAnalytics"]
