"""
Advanced Analytics Engine
Machine Learning and Predictive Insights for Hotel Knowledge Graph
"""
import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import logging
from abc import ABC, abstractmethod

from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, mean_squared_error
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import joblib

from ..knowledge_graph.graphiti_manager import GraphitiManager

logger = logging.getLogger(__name__)


@dataclass
class MLFeature:
    """ML Feature definition"""
    name: str
    value: float
    feature_type: str  # numeric, categorical, text
    importance: float = 0.0


@dataclass
class PredictionResult:
    """Prediction result with confidence"""
    prediction: Any
    confidence: float
    features_used: List[str]
    model_version: str
    timestamp: datetime


@dataclass
class AnomalyScore:
    """Anomaly detection result"""
    score: float
    threshold: float
    is_anomaly: bool
    explanation: str


class BaseMLModel(ABC):
    """Base class for ML models"""
    
    def __init__(self, name: str):
        self.name = name
        self.model = None
        self.scaler = None
        self.feature_importance = {}
        self.version = "1.0.0"
        self.last_trained = None
    
    @abstractmethod
    async def prepare_features(self, data: List[Dict]) -> Tuple[np.ndarray, List[str]]:
        """Prepare features for training/prediction"""
        pass
    
    @abstractmethod
    async def train(self, X: np.ndarray, y: np.ndarray, feature_names: List[str]):
        """Train the model"""
        pass
    
    @abstractmethod
    async def predict(self, X: np.ndarray, feature_names: List[str]) -> List[PredictionResult]:
        """Make predictions"""
        pass
    
    async def save_model(self, filepath: str):
        """Save model to disk"""
        try:
            model_data = {
                'model': self.model,
                'scaler': self.scaler,
                'feature_importance': self.feature_importance,
                'version': self.version,
                'last_trained': self.last_trained,
                'name': self.name
            }
            joblib.dump(model_data, filepath)
            logger.info(f"Model {self.name} saved to {filepath}")
        except Exception as e:
            logger.error(f"Failed to save model {self.name}: {e}")
    
    async def load_model(self, filepath: str):
        """Load model from disk"""
        try:
            model_data = joblib.load(filepath)
            self.model = model_data['model']
            self.scaler = model_data.get('scaler')
            self.feature_importance = model_data.get('feature_importance', {})
            self.version = model_data.get('version', '1.0.0')
            self.last_trained = model_data.get('last_trained')
            logger.info(f"Model {self.name} loaded from {filepath}")
        except Exception as e:
            logger.error(f"Failed to load model {self.name}: {e}")


class GuestBehaviorPredictor(BaseMLModel):
    """Predict guest behavior and preferences"""
    
    def __init__(self):
        super().__init__("guest_behavior_predictor")
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.scaler = StandardScaler()
    
    async def prepare_features(self, data: List[Dict]) -> Tuple[np.ndarray, List[str]]:
        """Prepare features from guest data"""
        features = []
        feature_names = []
        
        for guest in data:
            guest_features = []
            
            # Numeric features
            numeric_features = [
                guest.get('total_stays', 0),
                guest.get('total_revenue', 0),
                guest.get('avg_stay_duration', 0),
                guest.get('booking_frequency', 0),
                guest.get('satisfaction_score', 0)
            ]
            
            guest_features.extend(numeric_features)
            if not feature_names:
                feature_names.extend([
                    'total_stays', 'total_revenue', 'avg_stay_duration',
                    'booking_frequency', 'satisfaction_score'
                ])
            
            # Categorical features (one-hot encoded)
            loyalty_tier = guest.get('loyalty_tier', 'Basic')
            for tier in ['Basic', 'Silver', 'Gold', 'Platinum']:
                guest_features.append(1.0 if loyalty_tier == tier else 0.0)
            
            if not feature_names:
                feature_names.extend(['tier_basic', 'tier_silver', 'tier_gold', 'tier_platinum'])
            
            # Preference features
            preferences = guest.get('preferences', [])
            for pref in ['ocean_view', 'high_floor', 'late_checkout', 'early_checkin']:
                guest_features.append(1.0 if pref in preferences else 0.0)
            
            if not feature_names:
                feature_names.extend(['pref_ocean', 'pref_high', 'pref_late', 'pref_early'])
            
            # Seasonality features
            last_visit_month = guest.get('last_visit_month', 6)  # Default to June
            for month in range(12):
                guest_features.append(1.0 if last_visit_month == month else 0.0)
            
            if not feature_names:
                feature_names.extend([f'visit_month_{m}' for m in range(12)])
            
            features.append(guest_features)
        
        return np.array(features), feature_names
    
    async def train(self, X: np.ndarray, y: np.ndarray, feature_names: List[str]):
        """Train guest behavior predictor"""
        try:
            # Scale features
            X_scaled = self.scaler.fit_transform(X)
            
            # Train model
            self.model.fit(X_scaled, y)
            
            # Calculate feature importance
            importances = self.model.feature_importances_
            self.feature_importance = dict(zip(feature_names, importances))
            
            self.last_trained = datetime.utcnow()
            
            # Log training results
            accuracy = self.model.score(X_scaled, y)
            logger.info(f"Guest behavior model trained. Accuracy: {accuracy:.3f}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to train guest behavior model: {e}")
            return False
    
    async def predict(self, X: np.ndarray, feature_names: List[str]) -> List[PredictionResult]:
        """Predict guest behavior"""
        try:
            X_scaled = self.scaler.transform(X)
            predictions = self.model.predict(X_scaled)
            probabilities = self.model.predict_proba(X_scaled)
            
            results = []
            for i, (pred, prob) in enumerate(zip(predictions, probabilities)):
                confidence = max(prob)
                result = PredictionResult(
                    prediction=pred,
                    confidence=confidence,
                    features_used=feature_names,
                    model_version=self.version,
                    timestamp=datetime.utcnow()
                )
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to predict guest behavior: {e}")
            return []


class DemandForecaster(BaseMLModel):
    """Forecast hotel demand using time series"""
    
    def __init__(self):
        super().__init__("demand_forecaster")
        self.model = GradientBoostingRegressor(n_estimators=100, random_state=42)
        self.scaler = StandardScaler()
        self.lookback_days = 30
    
    async def prepare_features(self, data: List[Dict]) -> Tuple[np.ndarray, List[str]]:
        """Prepare time series features"""
        features = []
        feature_names = []
        
        # Sort by date
        data = sorted(data, key=lambda x: x.get('date', ''))
        
        for i, record in enumerate(data):
            day_features = []
            
            # Basic time features
            date = record.get('date')
            if isinstance(date, str):
                date = datetime.fromisoformat(date.replace('Z', '+00:00'))
            
            day_features.extend([
                date.weekday(),  # Day of week
                date.day,        # Day of month
                date.month,       # Month
                date.timetuple().tm_yday  # Day of year
            ])
            
            if not feature_names:
                feature_names.extend(['dow', 'day', 'month', 'dayofyear'])
            
            # Lag features (previous days)
            for lag in [1, 7, 14, 30]:
                if i >= lag:
                    lag_record = data[i - lag]
                    day_features.append(lag_record.get('occupancy_rate', 0))
                    day_features.append(lag_record.get('revenue', 0))
                else:
                    day_features.extend([0, 0])
                
                if not feature_names:
                    feature_names.extend([f'lag_{lag}_occupancy', f'lag_{lag}_revenue'])
            
            # Rolling averages
            window_sizes = [7, 14, 30]
            for window in window_sizes:
                if i >= window:
                    window_data = data[i-window:i]
                    avg_occupancy = np.mean([r.get('occupancy_rate', 0) for r in window_data])
                    avg_revenue = np.mean([r.get('revenue', 0) for r in window_data])
                    day_features.extend([avg_occupancy, avg_revenue])
                else:
                    day_features.extend([0, 0])
                
                if not feature_names:
                    feature_names.extend([f'roll_{window}_occ', f'roll_{window}_rev'])
            
            # External factors
            day_features.extend([
                record.get('is_holiday', 0),
                record.get('is_weekend', 0),
                record.get('temperature', 20),
                record.get('events_count', 0)
            ])
            
            if not feature_names:
                feature_names.extend(['holiday', 'weekend', 'temp', 'events'])
            
            features.append(day_features)
        
        return np.array(features), feature_names
    
    async def train(self, X: np.ndarray, y: np.ndarray, feature_names: List[str]):
        """Train demand forecasting model"""
        try:
            X_scaled = self.scaler.fit_transform(X)
            self.model.fit(X_scaled, y)
            
            # Calculate feature importance
            importances = self.model.feature_importances_
            self.feature_importance = dict(zip(feature_names, importances))
            
            self.last_trained = datetime.utcnow()
            
            # Validate model
            train_pred = self.model.predict(X_scaled)
            mse = mean_squared_error(y, train_pred)
            logger.info(f"Demand forecast model trained. MSE: {mse:.3f}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to train demand forecast model: {e}")
            return False
    
    async def predict(self, X: np.ndarray, feature_names: List[str]) -> List[PredictionResult]:
        """Predict future demand"""
        try:
            X_scaled = self.scaler.transform(X)
            predictions = self.model.predict(X_scaled)
            
            results = []
            for i, pred in enumerate(predictions):
                # Calculate confidence based on prediction distribution
                confidence = 0.75  # Base confidence for regression
                result = PredictionResult(
                    prediction=pred,
                    confidence=confidence,
                    features_used=feature_names,
                    model_version=self.version,
                    timestamp=datetime.utcnow()
                )
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to predict demand: {e}")
            return []


class AnomalyDetector(BaseMLModel):
    """Detect anomalies in hotel operations"""
    
    def __init__(self):
        super().__init__("anomaly_detector")
        self.model = DBSCAN(eps=0.5, min_samples=5)
        self.anomaly_threshold = 0.7
    
    async def prepare_features(self, data: List[Dict]) -> Tuple[np.ndarray, List[str]]:
        """Prepare features for anomaly detection"""
        features = []
        feature_names = []
        
        for record in data:
            record_features = []
            
            # Operational metrics
            numeric_features = [
                record.get('checkin_duration', 0),
                record.get('checkout_duration', 0),
                record.get('service_response_time', 0),
                record.get('complaint_rate', 0),
                record.get('staff_utilization', 0),
                record.get('occupancy_rate', 0)
            ]
            
            record_features.extend(numeric_features)
            if not feature_names:
                feature_names.extend([
                    'checkin_duration', 'checkout_duration', 'response_time',
                    'complaint_rate', 'staff_util', 'occupancy_rate'
                ])
            
            # Derived features
            record_features.extend([
                record.get('revenue_per_room', 0),
                record.get('guest_satisfaction', 0),
                record.get('booking_cancellation_rate', 0)
            ])
            
            if not feature_names:
                feature_names.extend(['rev_per_room', 'satisfaction', 'cancel_rate'])
            
            features.append(record_features)
        
        return np.array(features), feature_names
    
    async def train(self, X: np.ndarray, y: np.ndarray, feature_names: List[str]):
        """Train anomaly detection model"""
        try:
            # Scale features
            X_scaled = self.scaler.fit_transform(X)
            
            # Fit DBSCAN (unsupervised)
            self.model.fit(X_scaled)
            
            # Calculate anomaly scores based on distance to cluster centers
            labels = self.model.labels_
            n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
            
            self.last_trained = datetime.utcnow()
            logger.info(f"Anomaly detection model trained. Found {n_clusters} clusters")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to train anomaly detection model: {e}")
            return False
    
    async def predict(self, X: np.ndarray, feature_names: List[str]) -> List[AnomalyScore]:
        """Detect anomalies in operational data"""
        try:
            X_scaled = self.scaler.transform(X)
            
            # Get cluster assignments
            labels = self.model.fit_predict(X_scaled)
            
            results = []
            for i, label in enumerate(labels):
                # Calculate distance to nearest cluster center
                if label == -1:
                    # Noise point = anomaly
                    score = 1.0
                    explanation = "Data point classified as noise (far from all clusters)"
                else:
                    # Calculate average distance within cluster
                    cluster_points = X_scaled[labels == label]
                    if len(cluster_points) > 1:
                        distances = np.linalg.norm(cluster_points - X_scaled[i], axis=1)
                        avg_distance = np.mean(distances)
                        score = min(avg_distance / 2.0, 1.0)  # Normalize to [0,1]
                        explanation = f"Distance to cluster center: {avg_distance:.3f}"
                    else:
                        score = 0.3  # Single point in cluster
                        explanation = "Single point cluster (low confidence)"
                
                is_anomaly = score > self.anomaly_threshold
                
                anomaly_result = AnomalyScore(
                    score=score,
                    threshold=self.anomaly_threshold,
                    is_anomaly=is_anomaly,
                    explanation=explanation
                )
                results.append(anomaly_result)
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to detect anomalies: {e}")
            return []


class MLRecommendationEngine:
    """ML-powered recommendation engine"""
    
    def __init__(self):
        self.content_vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        self.content_matrix = None
        self.item_features = {}
    
    async def train_content_model(self, data: List[Dict]):
        """Train content-based recommendation model"""
        try:
            # Extract content features
            texts = []
            item_ids = []
            
            for item in data:
                # Combine text features
                text_features = []
                text_features.extend(item.get('description', '').split())
                text_features.extend(item.get('features', []))
                text_features.extend(item.get('category', '').split())
                
                text = ' '.join(text_features)
                texts.append(text)
                item_ids.append(item.get('id'))
            
            # Create TF-IDF matrix
            self.content_matrix = self.content_vectorizer.fit_transform(texts)
            
            # Store item features
            for item in data:
                self.item_features[item.get('id')] = {
                    'category': item.get('category'),
                    'price': item.get('price', 0),
                    'rating': item.get('rating', 0),
                    'popularity': item.get('popularity', 0)
                }
            
            logger.info(f"Content model trained with {len(texts)} items")
            return True
            
        except Exception as e:
            logger.error(f"Failed to train content model: {e}")
            return False
    
    async def get_recommendations(
        self,
        user_id: str,
        user_history: List[str],
        num_recommendations: int = 10
    ) -> List[Dict[str, Any]]:
        """Get personalized recommendations"""
        try:
            if self.content_matrix is None:
                return []
            
            recommendations = []
            
            # Get user profile from history
            user_profile = await self._build_user_profile(user_history)
            
            # Calculate content similarity
            user_vector = self.content_vectorizer.transform([user_profile])
            similarities = cosine_similarity(user_vector, self.content_matrix).flatten()
            
            # Get top similar items
            top_indices = similarities.argsort()[-num_recommendations:][::-1]
            
            for idx in top_indices:
                if similarities[idx] > 0.1:  # Minimum similarity threshold
                    item_id = f"item_{idx}"  # Map back to item IDs
                    
                    # Combine content score with collaborative features
                    content_score = similarities[idx]
                    item_data = self.item_features.get(item_id, {})
                    
                    # Weighted scoring
                    final_score = (
                        content_score * 0.6 +
                        item_data.get('rating', 0) / 5.0 * 0.2 +
                        item_data.get('popularity', 0) * 0.2
                    )
                    
                    recommendations.append({
                        'item_id': item_id,
                        'score': final_score,
                        'content_similarity': content_score,
                        'category': item_data.get('category'),
                        'confidence': min(content_score * 0.8 + 0.2, 1.0),
                        'explanation': f"Content similarity: {content_score:.3f}, Rating: {item_data.get('rating', 0):.1f}"
                    })
            
            # Sort by final score
            recommendations.sort(key=lambda x: x['score'], reverse=True)
            
            return recommendations[:num_recommendations]
            
        except Exception as e:
            logger.error(f"Failed to get recommendations: {e}")
            return []
    
    async def _build_user_profile(self, user_history: List[str]) -> str:
        """Build user profile from interaction history"""
        profile_terms = []
        
        for item_id in user_history:
            item_data = self.item_features.get(item_id, {})
            profile_terms.extend(item_data.get('category', '').split())
        
        return ' '.join(profile_terms)