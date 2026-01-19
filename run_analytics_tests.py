#!/usr/bin/env python3
"""
Advanced Analytics Test Runner
Simple test runner for ML-powered hotel analytics
"""
import os
import sys
import asyncio
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any
import numpy as np

# Add the app directory to Python path
app_dir = Path(__file__).parent / "hotel-ai-app"
sys.path.insert(0, str(app_dir))
sys.path.insert(0, str(app_dir / "app"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('analytics_test_results.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AdvancedAnalyticsTester:
    """Test suite for Advanced Analytics"""
    
    def __init__(self):
        self.results = {
            "total_tests": 0,
            "passed_tests": 0,
            "failed_tests": 0,
            "test_details": [],
            "start_time": None,
            "end_time": None
        }
    
    async def run_test(self, test_name: str, test_func, **kwargs):
        """Run a single test and track results"""
        self.results["total_tests"] += 1
        
        logger.info(f"🧠 Running test: {test_name}")
        
        try:
            start_time = datetime.utcnow()
            result = await test_func(**kwargs)
            end_time = datetime.utcnow()
            
            execution_time = (end_time - start_time).total_seconds()
            
            self.results["passed_tests"] += 1
            self.results["test_details"].append({
                "name": test_name,
                "status": "PASSED",
                "execution_time": execution_time,
                "details": result
            })
            
            logger.info(f"✅ {test_name} - PASSED ({execution_time:.3f}s)")
            
        except Exception as e:
            self.results["failed_tests"] += 1
            self.results["test_details"].append({
                "name": test_name,
                "status": "FAILED",
                "error": str(e),
                "execution_time": 0
            })
            
            logger.error(f"❌ {test_name} - FAILED: {e}")
    
    async def test_guest_behavior_predictor(self):
        """Test guest behavior prediction model"""
        try:
            from app.analytics.ml_models import GuestBehaviorPredictor
            
            # Sample guest data
            guest_data = [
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
                }
            ]
            
            # Initialize and train model
            model = GuestBehaviorPredictor()
            X, feature_names = await model.prepare_features(guest_data)
            y = np.array([1 if g['total_stays'] > 5 else 0 for g in guest_data])
            
            success = await model.train(X, y, feature_names)
            predictions = await model.predict(X, feature_names)
            
            assert success
            assert len(predictions) == len(guest_data)
            
            return {
                "model_trained": success,
                "predictions_generated": len(predictions),
                "feature_count": len(feature_names),
                "avg_confidence": np.mean([p.confidence for p in predictions])
            }
            
        except Exception as e:
            logger.error(f"Guest behavior predictor test failed: {e}")
            raise
    
    async def test_demand_forecaster(self):
        """Test demand forecasting model"""
        try:
            from app.analytics.ml_models import DemandForecaster
            
            # Sample historical data
            historical_data = []
            base_date = datetime.utcnow() - timedelta(days=60)
            
            for i in range(60):
                date = base_date + timedelta(days=i)
                occupancy = np.clip(0.7 + np.random.normal(0, 0.1), 0.3, 0.95)
                revenue = occupancy * 250 + np.random.normal(0, 20)
                
                historical_data.append({
                    "date": date.isoformat(),
                    "occupancy_rate": occupancy,
                    "revenue": max(revenue, 0),
                    "is_holiday": date.month in [12, 1] and date.day in [25, 1],
                    "is_weekend": date.weekday() >= 5,
                    "temperature": 20 + 10 * np.sin(i * 2 * np.pi / 365),
                    "events_count": np.random.poisson(0.5)
                })
            
            # Initialize and train model
            model = DemandForecaster()
            X, feature_names = await model.prepare_features(historical_data)
            y = np.array([record['occupancy_rate'] for record in historical_data])
            
            success = await model.train(X, y, feature_names)
            predictions = await model.predict(X[-5:], feature_names)
            
            assert success
            assert len(predictions) == 5
            
            return {
                "model_trained": success,
                "forecast_days": len(predictions),
                "feature_count": len(feature_names),
                "avg_predicted_occupancy": np.mean([p.prediction for p in predictions])
            }
            
        except Exception as e:
            logger.error(f"Demand forecaster test failed: {e}")
            raise
    
    async def test_anomaly_detector(self):
        """Test anomaly detection model"""
        try:
            from app.analytics.ml_models import AnomalyDetector
            
            # Sample operational data with anomalies
            operational_data = []
            
            for i in range(30):
                date = datetime.utcnow() - timedelta(days=30-i)
                operational_data.append({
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
            operational_data[10]["service_response_time"] = 45  # Very slow response
            operational_data[20]["occupancy_rate"] = 0.2  # Unusually low
            
            # Initialize and train model
            model = AnomalyDetector()
            X, feature_names = await model.prepare_features(operational_data)
            
            success = await model.train(X, [], feature_names)
            anomaly_scores = await model.predict(X, feature_names)
            
            assert success
            assert len(anomaly_scores) == len(operational_data)
            
            # Should detect some anomalies
            detected_anomalies = [s for s in anomaly_scores if s.is_anomaly]
            
            return {
                "model_trained": success,
                "data_points_analyzed": len(operational_data),
                "anomalies_detected": len(detected_anomalies),
                "feature_count": len(feature_names),
                "detection_rate": len(detected_anomalies) / len(operational_data)
            }
            
        except Exception as e:
            logger.error(f"Anomaly detector test failed: {e}")
            raise
    
    async def test_recommendation_engine(self):
        """Test ML recommendation engine"""
        try:
            from app.analytics.ml_models import MLRecommendationEngine
            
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
            
            # Initialize and train model
            engine = MLRecommendationEngine()
            success = await engine.train_content_model(item_data)
            
            user_history = ["item_001", "item_002"]
            recommendations = await engine.get_recommendations(
                "user_001", user_history, num_recommendations=5
            )
            
            assert success
            assert len(recommendations) <= 5
            assert len(recommendations) > 0
            
            return {
                "model_trained": success,
                "items_indexed": len(item_data),
                "recommendations_generated": len(recommendations),
                "avg_score": np.mean([r['score'] for r in recommendations]) if recommendations else 0
            }
            
        except Exception as e:
            logger.error(f"Recommendation engine test failed: {e}")
            raise
    
    async def test_analytics_engine_integration(self):
        """Test analytics engine integration"""
        try:
            from app.analytics.analytics_engine import AdvancedAnalyticsEngine
            from app.knowledge_graph.graphiti_manager import GraphitiManager
            from app.knowledge_graph.graphiti_client import GraphitiConfig
            from app.knowledge_graph.graphiti_cache import GraphitiCacheManager
            
            # Initialize components
            config = GraphitiConfig()
            
            graphiti_manager = GraphitiManager(config)
            await graphiti_manager.initialize()
            
            cache_manager = GraphitiCacheManager(config)
            await cache_manager.initialize()
            
            # Initialize analytics engine
            analytics_engine = AdvancedAnalyticsEngine(graphiti_manager, cache_manager)
            await analytics_engine.initialize()
            
            # Test guest behavior analysis
            sample_guests = [
                {
                    "id": "test_guest_001",
                    "name": "Test Guest",
                    "total_stays": 10,
                    "total_revenue": 8000,
                    "avg_stay_duration": 2.5,
                    "booking_frequency": 0.6,
                    "satisfaction_score": 4.3,
                    "loyalty_tier": "Gold",
                    "preferences": ["ocean_view"],
                    "last_visit_month": 5
                }
            ]
            
            analytics_engine._get_guest_analytics_data = lambda guest_ids: sample_guests
            
            guest_analysis = await analytics_engine.analyze_guest_behavior(
                guest_ids=["test_guest_001"],
                prediction_horizon=30
            )
            
            success = "error" not in guest_analysis
            models_loaded = len([
                m for m in [analytics_engine.guest_behavior_model, 
                           analytics_engine.demand_forecaster, 
                           analytics_engine.anomaly_detector] 
                if m.model is not None
            ])
            
            # Cleanup
            await analytics_engine.close()
            await graphiti_manager.close()
            await cache_manager.close()
            
            return {
                "integration_successful": success,
                "models_loaded": models_loaded,
                "guest_analysis_completed": "predictions" in guest_analysis,
                "analytics_engine_initialized": analytics_engine._initialized
            }
            
        except Exception as e:
            logger.error(f"Analytics engine integration test failed: {e}")
            raise
    
    async def run_all_tests(self):
        """Execute all analytics tests"""
        logger.info("🚀 Starting Advanced Analytics Test Suite")
        self.results["start_time"] = datetime.utcnow().isoformat()
        
        tests = [
            ("Guest Behavior Predictor", self.test_guest_behavior_predictor),
            ("Demand Forecaster", self.test_demand_forecaster),
            ("Anomaly Detector", self.test_anomaly_detector),
            ("Recommendation Engine", self.test_recommendation_engine),
            ("Analytics Engine Integration", self.test_analytics_engine_integration)
        ]
        
        for test_name, test_func in tests:
            await self.run_test(test_name, test_func)
        
        self.results["end_time"] = datetime.utcnow().isoformat()
        await self.generate_report()
        
        return self.results["failed_tests"] == 0
    
    async def generate_report(self):
        """Generate comprehensive test report"""
        logger.info("📊 Generating analytics test report...")
        
        # Calculate performance metrics
        total_time = sum(test["execution_time"] for test in self.results["test_details"])
        avg_time = total_time / self.results["total_tests"] if self.results["total_tests"] > 0 else 0
        
        self.results["performance_metrics"] = {
            "total_execution_time": total_time,
            "average_test_time": avg_time,
            "fastest_test": min(self.results["test_details"], key=lambda x: x["execution_time"])["name"] if self.results["test_details"] else None,
            "slowest_test": max(self.results["test_details"], key=lambda x: x["execution_time"])["name"] if self.results["test_details"] else None
        }
        
        # Save report to file
        report_file = f"analytics_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        import json
        with open(report_file, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        
        # Print summary
        print("\n" + "="*80)
        print("🧠 ADVANCED ANALYTICS TEST REPORT")
        print("="*80)
        print(f"📊 Total Tests: {self.results['total_tests']}")
        print(f"✅ Passed: {self.results['passed_tests']}")
        print(f"❌ Failed: {self.results['failed_tests']}")
        print(f"📈 Success Rate: {(self.results['passed_tests']/self.results['total_tests']*100):.1f}%")
        print(f"⏱️ Total Execution Time: {total_time:.3f}s")
        print(f"📄 Detailed Report: {report_file}")
        
        if self.results["failed_tests"] > 0:
            print("\n❌ Failed Tests:")
            for test in self.results["test_details"]:
                if test["status"] == "FAILED":
                    print(f"  • {test['name']}: {test.get('error', 'Unknown error')}")
        
        print("="*80)


async def main():
    """Main test runner entry point"""
    tester = AdvancedAnalyticsTester()
    success = await tester.run_all_tests()
    
    if success:
        logger.info("🎉 All analytics tests passed! Advanced Analytics system is working correctly.")
        sys.exit(0)
    else:
        logger.error("❌ Some analytics tests failed. Please check the detailed report.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())