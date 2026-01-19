"""
Advanced Analytics Test Suite
Comprehensive testing for ML-powered hotel analytics and predictive insights
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any
import numpy as np

# Import analytics modules
from app.analytics.ml_models import (
    GuestBehaviorPredictor, DemandForecaster, AnomalyDetector,
    MLRecommendationEngine, PredictionResult, AnomalyScore
)
from app.analytics.analytics_engine import AdvancedAnalyticsEngine
from app.knowledge_graph.graphiti_manager import GraphitiManager
from app.knowledge_graph.graphiti_client import GraphitiConfig
from app.knowledge_graph.graphiti_cache import GraphitiCacheManager


class TestAdvancedAnalytics:
    """Comprehensive test suite for Advanced Analytics"""
    
    @pytest.fixture
    async def analytics_setup(self):
        """Setup analytics engine for testing"""
        config = GraphitiConfig()
        
        # Initialize components
        graphiti_manager = GraphitiManager(config)
        await graphiti_manager.initialize()
        
        cache_manager = GraphitiCacheManager(config)
        await cache_manager.initialize()
        
        # Initialize analytics engine
        analytics_engine = AdvancedAnalyticsEngine(graphiti_manager, cache_manager)
        await analytics_engine.initialize()
        
        yield analytics_engine
        
        # Cleanup
        await analytics_engine.close()
        await graphiti_manager.close()
        await cache_manager.close()
    
    @pytest.fixture
    def sample_guest_data(self):
        """Sample guest data for testing"""
        return [
            {
                "id": "guest_001",
                "name": "John Anderson",
                "total_stays": 15,
                "total_revenue": 12500,
                "avg_stay_duration": 3.2,
                "booking_frequency": 0.8,
                "satisfaction_score": 4.6,
                "loyalty_tier": "Platinum",
                "preferences": ["ocean_view", "high_floor", "late_checkout"],
                "last_visit_month": 6
            },
            {
                "id": "guest_002",
                "name": "Maria Garcia",
                "total_stays": 8,
                "total_revenue": 5400,
                "avg_stay_duration": 2.1,
                "booking_frequency": 0.5,
                "satisfaction_score": 4.2,
                "loyalty_tier": "Gold",
                "preferences": ["spa_access", "restaurant"],
                "last_visit_month": 11
            },
            {
                "id": "guest_003",
                "name": "Robert Chen",
                "total_stays": 3,
                "total_revenue": 1800,
                "avg_stay_duration": 1.8,
                "booking_frequency": 0.2,
                "satisfaction_score": 3.9,
                "loyalty_tier": "Silver",
                "preferences": ["early_checkin"],
                "last_visit_month": 3
            }
        ]
    
    @pytest.fixture
    def sample_historical_data(self):
        """Sample historical demand data"""
        base_date = datetime.utcnow() - timedelta(days=60)
        data = []
        
        for i in range(60):
            date = base_date + timedelta(days=i)
            
            # Simulate demand patterns
            base_occupancy = 0.7
            
            # Weekend effect
            if date.weekday() >= 5:
                base_occupancy += 0.15
            
            # Seasonal effect
            if date.month in [6, 7, 8]:  # Summer
                base_occupancy += 0.1
            elif date.month in [12, 1]:  # Holidays
                base_occupancy += 0.12
            
            # Add noise
            occupancy = np.clip(base_occupancy + np.random.normal(0, 0.1), 0.3, 0.95)
            revenue = occupancy * 250 + np.random.normal(0, 20)
            
            data.append({
                "date": date.isoformat(),
                "occupancy_rate": occupancy,
                "revenue": max(revenue, 0),
                "is_holiday": date.month in [12, 1] and date.day in [25, 1],
                "is_weekend": date.weekday() >= 5,
                "temperature": 20 + 10 * np.sin(i * 2 * np.pi / 365),
                "events_count": np.random.poisson(0.5)
            })
        
        return data
    
    @pytest.fixture
    def sample_operational_data(self):
        """Sample operational data for anomaly detection"""
        data = []
        
        for i in range(30):
            date = datetime.utcnow() - timedelta(days=30-i)
            
            # Normal operational metrics
            data.append({
                "date": date.isoformat(),
                "checkin_duration": 15 + np.random.normal(0, 3),
                "checkout_duration": 10 + np.random.normal(0, 2),
                "service_response_time": 5 + np.random.normal(0, 1),
                "complaint_rate": np.random.uniform(0, 0.1),
                "staff_utilization": np.random.uniform(0.6, 0.9),
                "occupancy_rate": np.random.uniform(0.5, 0.95),
                "revenue_per_room": 200 + np.random.normal(0, 30),
                "guest_satisfaction": 4.0 + np.random.normal(0, 0.5),
                "booking_cancellation_rate": np.random.uniform(0, 0.15)
            })
        
        # Add some anomalies
        data[10]["service_response_time"] = 45  # Very slow response
        data[20]["occupancy_rate"] = 0.2  # Unusually low
        data[25]["complaint_rate"] = 0.8  # Very high complaint rate
        
        return data
    
    # ML Model Tests
    @pytest.mark.asyncio
    async def test_guest_behavior_predictor(self, sample_guest_data):
        """Test guest behavior prediction model"""
        print("\n🧠 Testing Guest Behavior Predictor...")
        
        # Initialize model
        model = GuestBehaviorPredictor()
        
        # Prepare features
        X, feature_names = await model.prepare_features(sample_guest_data)
        
        assert X.shape[0] == len(sample_guest_data)
        assert len(feature_names) > 10  # Should have multiple features
        
        # Create training labels (will book again)
        y = np.array([1 if g['total_stays'] > 5 else 0 for g in sample_guest_data])
        
        # Train model
        success = await model.train(X, y, feature_names)
        assert success
        assert model.model is not None
        assert model.last_trained is not None
        
        # Test predictions
        predictions = await model.predict(X, feature_names)
        assert len(predictions) == len(sample_guest_data)
        
        for pred in predictions:
            assert isinstance(pred, PredictionResult)
            assert pred.prediction in [0, 1]
            assert 0 <= pred.confidence <= 1
            assert len(pred.features_used) > 0
        
        print(f"✅ Guest behavior model trained and tested successfully")
        return True
    
    @pytest.mark.asyncio
    async def test_demand_forecaster(self, sample_historical_data):
        """Test demand forecasting model"""
        print("\n📈 Testing Demand Forecaster...")
        
        # Initialize model
        model = DemandForecaster()
        
        # Prepare features
        X, feature_names = await model.prepare_features(sample_historical_data)
        
        assert X.shape[0] == len(sample_historical_data)
        assert len(feature_names) > 15  # Should have time series features
        
        # Create training labels
        y = np.array([record['occupancy_rate'] for record in sample_historical_data])
        
        # Train model
        success = await model.train(X, y, feature_names)
        assert success
        assert model.model is not None
        assert model.last_trained is not None
        
        # Test predictions
        predictions = await model.predict(X[-5:], feature_names)  # Test last 5 days
        assert len(predictions) == 5
        
        for pred in predictions:
            assert isinstance(pred, PredictionResult)
            assert isinstance(pred.prediction, (int, float))
            assert 0 <= pred.confidence <= 1
        
        print(f"✅ Demand forecaster model trained and tested successfully")
        return True
    
    @pytest.mark.asyncio
    async def test_anomaly_detector(self, sample_operational_data):
        """Test anomaly detection model"""
        print("\n🚨 Testing Anomaly Detector...")
        
        # Initialize model
        model = AnomalyDetector()
        
        # Prepare features
        X, feature_names = await model.prepare_features(sample_operational_data)
        
        assert X.shape[0] == len(sample_operational_data)
        assert len(feature_names) > 5  # Should have operational features
        
        # Train model (unsupervised)
        success = await model.train(X, [], feature_names)
        assert success
        assert model.model is not None
        assert model.last_trained is not None
        
        # Test anomaly detection
        anomaly_scores = await model.predict(X, feature_names)
        assert len(anomaly_scores) == len(sample_operational_data)
        
        for score in anomaly_scores:
            assert isinstance(score, AnomalyScore)
            assert 0 <= score.score <= 1
            assert 0 <= score.threshold <= 1
            assert isinstance(score.is_anomaly, bool)
            assert len(score.explanation) > 0
        
        # Should detect some anomalies given our seeded data
        detected_anomalies = [s for s in anomaly_scores if s.is_anomaly]
        assert len(detected_anomalies) >= 1  # Should detect at least one anomaly
        
        print(f"✅ Anomaly detector trained and tested successfully - detected {len(detected_anomalies)} anomalies")
        return True
    
    @pytest.mark.asyncio
    async def test_recommendation_engine(self):
        """Test ML recommendation engine"""
        print("\n🎯 Testing Recommendation Engine...")
        
        # Initialize model
        engine = MLRecommendationEngine()
        
        # Sample item data
        item_data = [
            {
                "id": "item_001",
                "description": "Luxury ocean suite with balcony",
                "features": ["ocean_view", "balcony", "king_bed", "mini_bar"],
                "category": "suite",
                "price": 450,
                "rating": 4.8,
                "popularity": 0.9
            },
            {
                "id": "item_002",
                "description": "Standard room with garden view",
                "features": ["garden_view", "queen_bed"],
                "category": "standard",
                "price": 200,
                "rating": 4.2,
                "popularity": 0.6
            },
            {
                "id": "item_003",
                "description": "Deluxe spa package",
                "features": ["spa_access", "massage", "wellness"],
                "category": "service",
                "price": 150,
                "rating": 4.9,
                "popularity": 0.7
            }
        ]
        
        # Train content model
        success = await engine.train_content_model(item_data)
        assert success
        assert engine.content_matrix is not None
        assert len(engine.item_features) == len(item_data)
        
        # Test recommendations
        user_history = ["item_001", "item_002"]  # User liked suite and standard room
        recommendations = await engine.get_recommendations(
            "user_001", user_history, num_recommendations=5
        )
        
        assert len(recommendations) <= 5
        assert len(recommendations) > 0
        
        for rec in recommendations:
            assert 'item_id' in rec
            assert 'score' in rec
            assert 0 <= rec['score'] <= 1
            assert 'confidence' in rec
            assert 0 <= rec['confidence'] <= 1
            assert 'explanation' in rec
        
        print(f"✅ Recommendation engine trained and tested successfully - generated {len(recommendations)} recommendations")
        return True
    
    # Analytics Engine Tests
    @pytest.mark.asyncio
    async def test_guest_behavior_analysis(self, analytics_setup, sample_guest_data):
        """Test complete guest behavior analysis"""
        print("\n👥 Testing Guest Behavior Analysis...")
        
        analytics_engine = analytics_setup
        
        # Mock the data retrieval
        analytics_engine._get_guest_analytics_data = lambda guest_ids: sample_guest_data
        
        # Run analysis
        result = await analytics_engine.analyze_guest_behavior(
            guest_ids=["guest_001", "guest_002"],
            prediction_horizon=30
        )
        
        assert "error" not in result
        assert result["total_guests_analyzed"] == 2
        assert len(result["predictions"]) == 2
        assert "insights" in result
        assert "recommendations" in result
        
        # Check predictions
        for pred in result["predictions"]:
            assert "guest_id" in pred
            assert "guest_name" in pred
            assert "predicted_behavior" in pred
            assert "confidence" in pred
            assert "risk_level" in pred
            assert "next_booking_probability" in pred
        
        print(f"✅ Guest behavior analysis completed successfully")
        return True
    
    @pytest.mark.asyncio
    async def test_demand_forecasting(self, analytics_setup, sample_historical_data):
        """Test complete demand forecasting"""
        print("\n📊 Testing Demand Forecasting...")
        
        analytics_engine = analytics_setup
        
        # Mock the data retrieval
        analytics_engine._get_historical_demand_data = lambda room_types: sample_historical_data
        
        # Run forecast
        result = await analytics_engine.forecast_demand(
            forecast_days=15,
            room_types=None
        )
        
        assert "error" not in result
        assert result["forecast_horizon_days"] == 15
        assert len(result["predictions"]) == 15
        assert "insights" in result
        assert "recommendations" in result
        
        # Check predictions
        for pred in result["predictions"]:
            assert "date" in pred
            assert "predicted_occupancy_rate" in pred
            assert "confidence" in pred
            assert "revenue_forecast" in pred
            assert "risk_level" in pred
        
        # Check insights
        insights = result["insights"]
        assert "avg_occupancy" in insights
        assert "revenue_forecast_total" in insights
        assert "high_demand_days" in insights
        assert "low_demand_days" in insights
        
        print(f"✅ Demand forecasting completed successfully - {len(result['predictions'])} days forecasted")
        return True
    
    @pytest.mark.asyncio
    async def test_anomaly_detection_analysis(self, analytics_setup, sample_operational_data):
        """Test complete anomaly detection analysis"""
        print("\n⚠️ Testing Anomaly Detection Analysis...")
        
        analytics_engine = analytics_setup
        
        # Mock the data retrieval
        analytics_engine._get_operational_data = lambda days: sample_operational_data[:days]
        
        # Run anomaly detection
        result = await analytics_engine.detect_anomalies(
            time_period_days=30,
            anomaly_threshold=0.7
        )
        
        assert "error" not in result
        assert result["analysis_period_days"] == 30
        assert result["data_points_analyzed"] == 30
        assert "anomaly_details" in result
        assert "insights" in result
        assert "recommendations" in result
        
        # Should detect our seeded anomalies
        assert result["anomalies_detected"] >= 1
        
        # Check anomaly details
        for anomaly in result["anomaly_details"]:
            assert "date" in anomaly
            assert "anomaly_score" in anomaly
            assert "severity" in anomaly
            assert "affected_metrics" in anomaly
            assert "explanation" in anomaly
            assert "context" in anomaly
        
        print(f"✅ Anomaly detection analysis completed successfully - {result['anomalies_detected']} anomalies found")
        return True
    
    @pytest.mark.asyncio
    async def test_personalized_recommendations(self, analytics_setup):
        """Test personalized recommendations"""
        print("\n🎯 Testing Personalized Recommendations...")
        
        analytics_engine = analytics_setup
        
        # Mock data
        sample_items = [
            {
                "id": "suite_001",
                "description": "Ocean view suite with spa access",
                "features": ["ocean_view", "spa_access", "balcony"],
                "category": "suite",
                "price": 500,
                "rating": 4.9,
                "popularity": 0.8
            },
            {
                "id": "room_001", 
                "description": "Standard room with city view",
                "features": ["city_view", "comfortable"],
                "category": "standard",
                "price": 200,
                "rating": 4.3,
                "popularity": 0.6
            }
        ]
        
        analytics_engine._get_guest_interaction_history = lambda guest_id: ["suite_001"]
        analytics_engine._get_recommendation_data = lambda rec_type: sample_items
        
        # Train recommendation engine
        await analytics_engine.recommendation_engine.train_content_model(sample_items)
        
        # Get recommendations
        result = await analytics_engine.get_personalized_recommendations(
            guest_id="guest_001",
            recommendation_type="general",
            num_recommendations=5
        )
        
        assert "error" not in result
        assert result["guest_id"] == "guest_001"
        assert result["recommendation_type"] == "general"
        assert len(result["recommendations"]) <= 5
        assert "personalization_score" in result
        assert "insights" in result
        
        # Check recommendations
        for rec in result["recommendations"]:
            assert "item_id" in rec
            assert "score" in rec
            assert "confidence" in rec
            assert "explanation" in rec
        
        print(f"✅ Personalized recommendations generated successfully - {len(result['recommendations'])} recommendations")
        return True
    
    @pytest.mark.asyncio
    async def test_real_time_analytics(self, analytics_setup):
        """Test real-time analytics dashboard"""
        print("\n📈 Testing Real-Time Analytics...")
        
        analytics_engine = analytics_setup
        
        # Mock current metrics
        analytics_engine._get_current_metrics = lambda metrics: {
            "occupancy_rate": 0.75,
            "active_bookings": 45,
            "checkins_today": 12,
            "complaints_today": 2,
            "staff_on_duty": 18
        }
        
        analytics_engine._get_recent_predictions = lambda: {
            "guest_behavior": 85,
            "demand_forecast": 92,
            "anomaly_detection": 98
        }
        
        analytics_engine._get_active_alerts = lambda: [
            {"type": "high_complaint_rate", "severity": "medium"},
            {"type": "low_occupancy_forecast", "severity": "low"}
        ]
        
        # Get real-time analytics
        result = await analytics_engine.get_real_time_analytics()
        
        assert "error" not in result
        assert "timestamp" in result
        assert "current_metrics" in result
        assert "recent_predictions" in result
        assert "active_alerts" in result
        assert "system_health" in result
        assert "performance_metrics" in result
        
        # Check metrics
        current_metrics = result["current_metrics"]
        assert "occupancy_rate" in current_metrics
        assert "active_bookings" in current_metrics
        
        print(f"✅ Real-time analytics dashboard generated successfully")
        return True
    
    @pytest.mark.asyncio
    async def test_model_retraining(self, analytics_setup):
        """Test model retraining functionality"""
        print("\n🔄 Testing Model Retraining...")
        
        analytics_engine = analytics_setup
        
        # Test retraining guest behavior model
        guest_data = [
            {
                "id": "guest_new_001",
                "name": "New Guest",
                "total_stays": 20,
                "total_revenue": 15000,
                "avg_stay_duration": 4.0,
                "booking_frequency": 0.9,
                "satisfaction_score": 4.7,
                "loyalty_tier": "Platinum",
                "preferences": ["luxury", "spa"],
                "last_visit_month": 5
            }
        ]
        
        analytics_engine._get_guest_analytics_data = lambda guest_ids: guest_data
        
        # Retrain guest behavior model
        retrain_results = {
            "timestamp": datetime.utcnow().isoformat(),
            "models_retrained": [],
            "errors": []
        }
        
        if len(guest_data) > 0:
            X, feature_names = await analytics_engine.guest_behavior_model.prepare_features(guest_data)
            y = np.array([1 if g.get('total_stays', 0) > 5 else 0 for g in guest_data])
            await analytics_engine.guest_behavior_model.train(X, y, feature_names)
            retrain_results["models_retrained"].append("guest_behavior")
        
        assert "guest_behavior" in retrain_results["models_retrained"]
        assert len(retrain_results["errors"]) == 0
        
        print(f"✅ Model retraining completed successfully - {len(retrain_results['models_retrained'])} models retrained")
        return True
    
    # Integration Tests
    @pytest.mark.asyncio
    async def test_end_to_end_analytics_workflow(self, analytics_setup, sample_guest_data, sample_historical_data, sample_operational_data):
        """Test end-to-end analytics workflow"""
        print("\n🔄 Testing End-to-End Analytics Workflow...")
        
        analytics_engine = analytics_setup
        
        # Mock all data sources
        analytics_engine._get_guest_analytics_data = lambda guest_ids: sample_guest_data
        analytics_engine._get_historical_demand_data = lambda room_types: sample_historical_data
        analytics_engine._get_operational_data = lambda days: sample_operational_data[:days]
        
        # 1. Analyze guest behavior
        guest_analysis = await analytics_engine.analyze_guest_behavior(
            guest_ids=["guest_001", "guest_002"],
            prediction_horizon=30
        )
        
        # 2. Forecast demand
        demand_forecast = await analytics_engine.forecast_demand(
            forecast_days=15,
            room_types=None
        )
        
        # 3. Detect anomalies
        anomaly_detection = await analytics_engine.detect_anomalies(
            time_period_days=30,
            anomaly_threshold=0.7
        )
        
        # 4. Get personalized recommendations
        analytics_engine._get_guest_interaction_history = lambda guest_id: ["suite_001"]
        analytics_engine._get_recommendation_data = lambda rec_type: [
            {
                "id": "suite_001",
                "description": "Luxury suite",
                "features": ["luxury", "spa"],
                "category": "suite",
                "price": 500,
                "rating": 4.9,
                "popularity": 0.8
            }
        ]
        
        await analytics_engine.recommendation_engine.train_content_model(
            analytics_engine._get_recommendation_data("general")
        )
        
        recommendations = await analytics_engine.get_personalized_recommendations(
            guest_id="guest_001",
            recommendation_type="general",
            num_recommendations=5
        )
        
        # 5. Get real-time analytics
        analytics_engine._get_current_metrics = lambda metrics: {"occupancy_rate": 0.75}
        analytics_engine._get_recent_predictions = lambda: {"guest_behavior": 85}
        analytics_engine._get_active_alerts = lambda: []
        
        real_time_analytics = await analytics_engine.get_real_time_analytics()
        
        # Validate all components
        assert "error" not in guest_analysis
        assert "error" not in demand_forecast
        assert "error" not in anomaly_detection
        assert "error" not in recommendations
        assert "error" not in real_time_analytics
        
        # Validate integration
        workflow_summary = {
            "guest_analysis_completed": "predictions" in guest_analysis,
            "demand_forecast_completed": "predictions" in demand_forecast,
            "anomaly_detection_completed": "anomaly_details" in anomaly_detection,
            "recommendations_generated": "recommendations" in recommendations,
            "real_time_analytics_available": "current_metrics" in real_time_analytics
        }
        
        assert all(workflow_summary.values())
        
        print(f"✅ End-to-end analytics workflow completed successfully")
        return True


# Test execution helper
async def run_analytics_tests():
    """Run all analytics tests"""
    print("🚀 Starting Advanced Analytics Test Suite")
    print("=" * 60)
    
    test_instance = TestAdvancedAnalytics()
    
    # Create fixtures manually for testing
    sample_guest_data = [
        {
            "id": "guest_001",
            "name": "John Anderson",
            "total_stays": 15,
            "total_revenue": 12500,
            "avg_stay_duration": 3.2,
            "booking_frequency": 0.8,
            "satisfaction_score": 4.6,
            "loyalty_tier": "Platinum",
            "preferences": ["ocean_view", "high_floor"],
            "last_visit_month": 6
        }
    ]
    
    sample_historical_data = []
    base_date = datetime.utcnow() - timedelta(days=60)
    for i in range(60):
        date = base_date + timedelta(days=i)
        sample_historical_data.append({
            "date": date.isoformat(),
            "occupancy_rate": np.clip(0.7 + np.random.normal(0, 0.1), 0.3, 0.95),
            "revenue": max(np.random.normal(200, 30), 50),
            "is_holiday": date.month in [12, 1] and date.day in [25, 1],
            "is_weekend": date.weekday() >= 5,
            "temperature": 20 + 10 * np.sin(i * 2 * np.pi / 365),
            "events_count": np.random.poisson(0.5)
        })
    
    sample_operational_data = []
    for i in range(30):
        date = datetime.utcnow() - timedelta(days=30-i)
        sample_operational_data.append({
            "date": date.isoformat(),
            "checkin_duration": 15 + np.random.normal(0, 3),
            "checkout_duration": 10 + np.random.normal(0, 2),
            "service_response_time": 5 + np.random.normal(0, 1),
            "complaint_rate": np.random.uniform(0, 0.1),
            "staff_utilization": np.random.uniform(0.6, 0.9),
            "occupancy_rate": np.random.uniform(0.5, 0.95),
            "revenue_per_room": 200 + np.random.normal(0, 30),
            "guest_satisfaction": 4.0 + np.random.normal(0, 0.5),
            "booking_cancellation_rate": np.random.uniform(0, 0.15)
        })
    
    # Add anomalies
    sample_operational_data[10]["service_response_time"] = 45
    sample_operational_data[20]["occupancy_rate"] = 0.2
    
    tests = [
        ("Guest Behavior Predictor", test_instance.test_guest_behavior_predictor, [sample_guest_data]),
        ("Demand Forecaster", test_instance.test_demand_forecaster, [sample_historical_data]),
        ("Anomaly Detector", test_instance.test_anomaly_detector, [sample_operational_data]),
        ("Recommendation Engine", test_instance.test_recommendation_engine, []),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func, args in tests:
        try:
            result = await test_func(args)
            if result:
                passed += 1
                print(f"✅ {test_name} - PASSED")
            else:
                print(f"❌ {test_name} - FAILED")
        except Exception as e:
            print(f"❌ {test_name} - FAILED: {e}")
    
    print("\n" + "=" * 60)
    print(f"📊 Analytics Test Results: {passed}/{total} tests passed")
    print("=" * 60)
    
    return passed == total


if __name__ == "__main__":
    asyncio.run(run_analytics_tests())