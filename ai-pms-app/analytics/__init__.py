"""
Advanced Analytics Module
Machine Learning and Predictive Insights for Hotel Operations
"""

try:
    # ML Models (being refactored)
    from .ml_models import (
        BaseMLModel,
        GuestBehaviorPredictor,
        DemandForecaster,
        AnomalyDetector,
        MLRecommendationEngine,
        MLFeature,
        PredictionResult,
        AnomalyScore,
    )
except ImportError:
    # Handle missing sklearn gracefully for testing
    BaseMLModel = None
    GuestBehaviorPredictor = None
    DemandForecaster = None
    AnomalyDetector = None
    MLRecommendationEngine = None
    MLFeature = None
    PredictionResult = None
    AnomalyScore = None

try:
    from .analytics_engine import AdvancedAnalyticsEngine
except ImportError:
    AdvancedAnalyticsEngine = None

try:
    # New Modular Architecture
    from .data import (
        UnifiedDataManager,
        KnowledgeGraphSource,
        ExternalAPISource,
        BaseDataSource,
        DataSourceType,
        DataPriority,
        DataFreshness,
        DataRecord,
        DataQuality,
        GuestSchema,
        BookingSchema,
        OperationalSchema,
    )
except ImportError:
    UnifiedDataManager = None
    KnowledgeGraphSource = None
    ExternalAPISource = None
    BaseDataSource = None
    DataSourceType = None
    DataPriority = None
    DataFreshness = None
    DataRecord = None
    DataQuality = None
    GuestSchema = None
    BookingSchema = None
    OperationalSchema = None

try:
    from .operations_analytics import OperationsAnalytics, OperationsInsight
except ImportError:
    OperationsAnalytics = None
    OperationsInsight = None

__all__ = [
    # Legacy ML Models (being refactored)
    "BaseMLModel",
    "GuestBehaviorPredictor",
    "DemandForecaster",
    "AnomalyDetector",
    "MLRecommendationEngine",
    "MLFeature",
    "PredictionResult",
    "AnomalyScore",
    "AdvancedAnalyticsEngine",
    # New Modular Architecture
    "UnifiedDataManager",
    "BaseDataSource",
    "DataSourceType",
    "DataPriority",
    "DataFreshness",
    "DataRecord",
    "DataQuality",
    "GuestSchema",
    "BookingSchema",
    "OperationalSchema",
    "KnowledgeGraphSource",
    "ExternalAPISource",
    # Operations Analytics
    "OperationsAnalytics",
    "OperationsInsight",
]

__version__ = "2.0.0"
__description__ = "Advanced Analytics and Multi-Source Data Architecture for Hotel AI"
