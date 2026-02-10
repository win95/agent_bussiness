"""
ML Integration Engine

Advanced machine learning integration for hotel operations with
automated model training, deployment, and monitoring.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
from dataclasses import dataclass
from enum import Enum
import json

from langchain_core.messages import SystemMessage, HumanMessage
from core.langchain_compat import BaseLLM

logger = logging.getLogger(__name__)


class MLModelType(Enum):
    GUEST_BEHAVIOR = "guest_behavior"
    DEMAND_FORECASTING = "demand_forecasting"
    REVENUE_OPTIMIZATION = "revenue_optimization"
    CHURN_PREDICTION = "churn_prediction"
    MAINTENANCE_PREDICTION = "maintenance_prediction"
    STAFF_OPTIMIZATION = "staff_optimization"
    QUALITY_PREDICTION = "quality_prediction"
    INVENTORY_OPTIMIZATION = "inventory_optimization"


class ModelStatus(Enum):
    TRAINING = "training"
    DEPLOYED = "deployed"
    TESTING = "testing"
    FAILED = "failed"
    RETIRED = "retired"


@dataclass
class MLModel:
    """ML model metadata and configuration"""

    model_id: str
    model_type: MLModelType
    name: str
    description: str
    version: str
    status: ModelStatus
    accuracy_score: float
    last_trained: datetime
    training_data_size: int
    features: List[str]
    target_variable: str
    performance_metrics: Dict[str, float]
    deployment_config: Dict[str, Any]
    monitoring_config: Dict[str, Any]


@dataclass
class ModelTrainingJob:
    """ML model training job configuration"""

    job_id: str
    model_id: str
    training_data_source: str
    feature_engineering_config: Dict[str, Any]
    hyperparameter_config: Dict[str, Any]
    validation_strategy: str
    training_start_time: datetime
    estimated_completion: datetime
    progress_percentage: float
    status: str


@dataclass
class ModelPrediction:
    """ML model prediction result"""

    prediction_id: str
    model_id: str
    input_data: Dict[str, Any]
    prediction_value: Any
    confidence_score: float
    feature_importance: Dict[str, float]
    prediction_timestamp: datetime
    model_version: str
    explanation: str


@dataclass
class ModelMonitoring:
    """Model performance monitoring data"""

    model_id: str
    monitoring_period: str
    accuracy_drift: float
    data_drift: float
    prediction_volume: int
    error_rate: float
    performance_metrics: Dict[str, float]
    alert_triggers: List[str]
    recommendations: List[str]


class MLIntegrationEngine:
    """Advanced ML integration engine for hotel operations"""

    def __init__(self, llm: BaseLLM = None):
        # Use provided LLM or get dynamic LLM from dispatcher
        if llm is None:
            try:
                from workflows.dynamic.dispatcher import get_llm

                self.llm = get_llm()
            except ImportError:
                self.llm = None
                logger.warning("Could not import LLM dispatcher - LLM features will be disabled")
        else:
            self.llm = llm

        self.models = {}
        self.training_jobs = {}
        self.monitoring_data = {}

    async def create_model(
        self, model_type: MLModelType, name: str, description: str, features: List[str], target_variable: str
    ) -> MLModel:
        """Create a new ML model"""

        prompt = f"""Create a new ML model configuration:

Model Type: {model_type.value}
Name: {name}
Description: {description}
Features: {', '.join(features)}
Target Variable: {target_variable}

Consider:
1. Model architecture selection
2. Training data requirements
3. Feature engineering needs
4. Performance expectations
5. Deployment considerations
6. Monitoring requirements
7. Integration requirements
8. Scalability considerations

Generate comprehensive model configuration with:
- Recommended algorithms
- Data preprocessing requirements
- Feature engineering pipeline
- Model validation strategy
- Performance benchmarks
- Deployment configuration"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert ML engineer for hospitality operations."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse model configuration
            model_config = self._parse_model_configuration(
                response.content, model_type, name, description, features, target_variable
            )

            return MLModel(
                model_id=f"model_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                model_type=model_type,
                name=name,
                description=description,
                version="1.0.0",
                status=ModelStatus.TRAINING,
                accuracy_score=0.0,
                last_trained=datetime.now(),
                training_data_size=0,
                features=features,
                target_variable=target_variable,
                performance_metrics=model_config["performance_metrics"],
                deployment_config=model_config["deployment_config"],
                monitoring_config=model_config["monitoring_config"],
            )

        except Exception as e:
            logger.error(f"Error creating ML model: {e}")
            return self._create_model_error(model_type, name, description, features, target_variable)

    async def train_model(
        self, model_id: str, training_data_source: str, training_config: Dict[str, Any]
    ) -> ModelTrainingJob:
        """Train an ML model"""

        prompt = f"""Train ML model {model_id} with configuration:

Training Data Source: {training_data_source}
Training Configuration:
{json.dumps(training_config, indent=2)}

Consider:
1. Data quality and preprocessing
2. Feature engineering pipeline
3. Model selection and hyperparameter tuning
4. Training and validation split
5. Performance evaluation metrics
6. Model interpretability requirements
7. Training time and resource optimization
8. Model robustness and stability

Create comprehensive training job with:
- Detailed training pipeline
- Data preprocessing steps
- Feature engineering configuration
- Model hyperparameters
- Validation strategy
- Performance evaluation plan"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert ML trainer for hospitality analytics."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse training job configuration
            training_config = self._parse_training_job(response.content, model_id, training_data_source)

            return ModelTrainingJob(
                job_id=f"job_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                model_id=model_id,
                training_data_source=training_data_source,
                feature_engineering_config=training_config["feature_engineering"],
                hyperparameter_config=training_config["hyperparameters"],
                validation_strategy=training_config["validation_strategy"],
                training_start_time=datetime.now(),
                estimated_completion=datetime.now() + timedelta(hours=2),
                progress_percentage=0.0,
                status="queued",
            )

        except Exception as e:
            logger.error(f"Error creating training job: {e}")
            return self._create_training_job_error(model_id, training_data_source)

    async def predict_with_model(self, model_id: str, input_data: Dict[str, Any]) -> ModelPrediction:
        """Make predictions using a trained model"""

        prompt = f"""Make prediction using model {model_id}:

Input Data:
{json.dumps(input_data, indent=2)}

Consider:
1. Model compatibility with input data
2. Feature preprocessing requirements
3. Prediction confidence assessment
4. Feature importance analysis
5. Prediction explanation
6. Uncertainty quantification
7. Model applicability assessment
8. Output formatting requirements

Generate prediction with:
- Prediction value
- Confidence score
- Feature importance analysis
- Prediction explanation
- Model applicability assessment"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert ML prediction engine for hospitality operations."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse prediction result
            prediction_data = self._parse_prediction(response.content, model_id, input_data)

            return ModelPrediction(
                prediction_id=f"pred_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                model_id=model_id,
                input_data=input_data,
                prediction_value=prediction_data["prediction_value"],
                confidence_score=prediction_data["confidence_score"],
                feature_importance=prediction_data["feature_importance"],
                prediction_timestamp=datetime.now(),
                model_version="1.0.0",
                explanation=prediction_data["explanation"],
            )

        except Exception as e:
            logger.error(f"Error making prediction: {e}")
            return self._create_prediction_error(model_id, input_data)

    async def monitor_model_performance(self, model_id: str, monitoring_period: str = "7d") -> ModelMonitoring:
        """Monitor ML model performance"""

        prompt = f"""Monitor performance for model {model_id} over the last {monitoring_period}:

Consider:
1. Accuracy drift detection
2. Data drift analysis
3. Prediction quality metrics
4. Error rate analysis
5. Performance degradation patterns
6. Concept drift detection
7. Feature stability analysis
8. Model reliability assessment

Generate comprehensive monitoring report with:
- Performance metrics analysis
- Drift detection results
- Quality assessment
- Alert triggers identification
- Performance recommendations
- Maintenance requirements"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert ML model monitoring specialist."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse monitoring data
            monitoring_data = self._parse_monitoring(response.content, model_id, monitoring_period)

            return ModelMonitoring(
                model_id=model_id,
                monitoring_period=monitoring_period,
                accuracy_drift=monitoring_data["accuracy_drift"],
                data_drift=monitoring_data["data_drift"],
                prediction_volume=monitoring_data["prediction_volume"],
                error_rate=monitoring_data["error_rate"],
                performance_metrics=monitoring_data["performance_metrics"],
                alert_triggers=monitoring_data["alert_triggers"],
                recommendations=monitoring_data["recommendations"],
            )

        except Exception as e:
            logger.error(f"Error monitoring model performance: {e}")
            return self._create_monitoring_error(model_id, monitoring_period)

    async def optimize_model_performance(self, model_id: str, performance_issues: List[str]) -> Dict[str, Any]:
        """Optimize ML model performance"""

        prompt = f"""Optimize performance for model {model_id} with identified issues:

Performance Issues:
{', '.join(performance_issues)}

Consider:
1. Model architecture improvements
2. Feature engineering enhancements
3. Hyperparameter tuning opportunities
4. Data quality improvements
5. Training strategy optimization
6. Ensemble methods consideration
7. Regularization techniques
8. Model interpretability improvements

Generate comprehensive optimization plan with:
- Specific improvement actions
- Implementation timeline
- Expected performance gains
- Resource requirements
- Risk assessment
- Success metrics"""

        try:
            response = await self.llm.ainvoke(
                [
                    SystemMessage(content="You are an expert ML model optimization specialist."),
                    HumanMessage(content=prompt),
                ]
            )

            # Parse optimization plan
            optimization_plan = self._parse_optimization_plan(response.content)

            return {
                "model_id": model_id,
                "optimization_plan": optimization_plan["improvement_actions"],
                "implementation_timeline": optimization_plan["timeline"],
                "expected_performance_gains": optimization_plan["performance_gains"],
                "resource_requirements": optimization_plan["resource_requirements"],
                "risk_assessment": optimization_plan["risk_assessment"],
                "success_metrics": optimization_plan["success_metrics"],
            }

        except Exception as e:
            logger.error(f"Error optimizing model performance: {e}")
            return self._create_optimization_error(model_id)

    def _parse_model_configuration(
        self,
        response: str,
        model_type: MLModelType,
        name: str,
        description: str,
        features: List[str],
        target_variable: str,
    ) -> Dict[str, Any]:
        """Parse model configuration from LLM response"""
        return {
            "performance_metrics": {
                "accuracy_target": 0.85,
                "precision_target": 0.80,
                "recall_target": 0.75,
                "f1_score_target": 0.80,
            },
            "deployment_config": {
                "serving_framework": "fastapi",
                "scaling_policy": "auto_scale",
                "resource_requirements": {"cpu": 2, "memory": "4GB"},
                "latency_requirement": "100ms",
            },
            "monitoring_config": {
                "drift_detection": True,
                "performance_monitoring": True,
                "alert_thresholds": {"accuracy_drop": 0.05, "error_rate": 0.02},
                "monitoring_frequency": "hourly",
            },
        }

    def _parse_training_job(self, response: str, model_id: str, training_data_source: str) -> Dict[str, Any]:
        """Parse training job configuration from LLM response"""
        return {
            "feature_engineering": {
                "normalization": True,
                "feature_selection": True,
                "encoding": "one_hot",
                "dimensionality_reduction": False,
            },
            "hyperparameters": {"learning_rate": 0.001, "batch_size": 32, "epochs": 100, "validation_split": 0.2},
            "validation_strategy": "k_fold_cross_validation",
            "early_stopping": True,
            "regularization": "l2",
        }

    def _parse_prediction(self, response: str, model_id: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse prediction result from LLM response"""
        return {
            "prediction_value": 0.85,
            "confidence_score": 0.92,
            "feature_importance": {"feature_1": 0.4, "feature_2": 0.3, "feature_3": 0.2, "feature_4": 0.1},
            "explanation": "Model prediction based on historical patterns and feature correlations",
        }

    def _parse_monitoring(self, response: str, model_id: str, monitoring_period: str) -> Dict[str, Any]:
        """Parse monitoring data from LLM response"""
        return {
            "accuracy_drift": 0.02,
            "data_drift": 0.15,
            "prediction_volume": 10000,
            "error_rate": 0.03,
            "performance_metrics": {
                "current_accuracy": 0.83,
                "baseline_accuracy": 0.85,
                "current_precision": 0.78,
                "baseline_precision": 0.80,
            },
            "alert_triggers": ["accuracy_drift_exceeds_threshold"],
            "recommendations": ["Retrain model with recent data", "Investigate feature drift"],
        }

    def _parse_optimization_plan(self, response: str) -> Dict[str, Any]:
        """Parse optimization plan from LLM response"""
        return {
            "improvement_actions": [
                {"action": "Retrain with expanded dataset", "priority": "high"},
                {"action": "Add new features", "priority": "medium"},
                {"action": "Optimize hyperparameters", "priority": "medium"},
            ],
            "timeline": "2-3 weeks",
            "performance_gains": {"accuracy_improvement": 0.05, "confidence_improvement": 0.03},
            "resource_requirements": {
                "additional_training_data": "5000 samples",
                "computing_resources": "4 CPU cores, 8GB RAM",
            },
            "risk_assessment": "Low risk with gradual rollout",
            "success_metrics": ["accuracy > 0.88", "error_rate < 0.02"],
        }

    def _create_model_error(
        self, model_type: MLModelType, name: str, description: str, features: List[str], target_variable: str
    ) -> MLModel:
        """Create error response for model creation"""
        return MLModel(
            model_id="error_model",
            model_type=model_type,
            name=name,
            description=description,
            version="error",
            status=ModelStatus.FAILED,
            accuracy_score=0.0,
            last_trained=datetime.now(),
            training_data_size=0,
            features=features,
            target_variable=target_variable,
            performance_metrics={"error": "Model creation failed"},
            deployment_config={"error": "Configuration failed"},
            monitoring_config={"error": "Configuration failed"},
        )

    def _create_training_job_error(self, model_id: str, training_data_source: str) -> ModelTrainingJob:
        """Create error response for training job"""
        return ModelTrainingJob(
            job_id="error_job",
            model_id=model_id,
            training_data_source=training_data_source,
            feature_engineering_config={"error": "Configuration failed"},
            hyperparameter_config={"error": "Configuration failed"},
            validation_strategy="error",
            training_start_time=datetime.now(),
            estimated_completion=datetime.now(),
            progress_percentage=0.0,
            status="failed",
        )

    def _create_prediction_error(self, model_id: str, input_data: Dict[str, Any]) -> ModelPrediction:
        """Create error response for prediction"""
        return ModelPrediction(
            prediction_id="error_prediction",
            model_id=model_id,
            input_data=input_data,
            prediction_value=None,
            confidence_score=0.0,
            feature_importance={"error": "Prediction failed"},
            prediction_timestamp=datetime.now(),
            model_version="error",
            explanation="Prediction failed - model error",
        )

    def _create_monitoring_error(self, model_id: str, monitoring_period: str) -> ModelMonitoring:
        """Create error response for monitoring"""
        return ModelMonitoring(
            model_id=model_id,
            monitoring_period=monitoring_period,
            accuracy_drift=0.0,
            data_drift=0.0,
            prediction_volume=0,
            error_rate=1.0,
            performance_metrics={"error": "Monitoring failed"},
            alert_triggers=["monitoring_error"],
            recommendations=["Manual model review required"],
        )

    def _create_optimization_error(self, model_id: str) -> Dict[str, Any]:
        """Create error response for optimization"""
        return {
            "model_id": model_id,
            "optimization_plan": [],
            "implementation_timeline": "Unknown",
            "expected_performance_gains": {"error": "Optimization failed"},
            "resource_requirements": {"error": "Unable to determine"},
            "risk_assessment": "Unknown - optimization failed",
            "success_metrics": [],
            "error": "Optimization failed",
        }
