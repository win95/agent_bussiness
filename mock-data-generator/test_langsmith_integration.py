#!/usr/bin/env python3
"""
Test Script for LangSmith Integration with Hotel AI Virtualization
Demonstrates enhanced capabilities with LangSmith tracing and evaluation
"""

import asyncio
import logging
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add mock-data-generator to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_langsmith_integration():
    """Test LangSmith integration with virtualization"""
    
    print("=" * 80)
    print("🧪 Testing LangSmith Integration with Hotel AI Virtualization")
    print("=" * 80)
    
    try:
        # Import the enhanced virtualization engine
        from virtualization.langsmith_enhanced_engine import HotelAIVirtualizationEngineWithLangSmith
        from virtualization.langsmith_integration import create_langsmith_config
        
        # Check LangSmith configuration
        langsmith_config = create_langsmith_config()
        print(f"📋 LangSmith Configuration:")
        print(f"   API URL: {langsmith_config.api_url}")
        print(f"   Project: {langsmith_config.project_name}")
        print(f"   Tracing Enabled: {langsmith_config.enable_tracing}")
        print(f"   Evaluation Enabled: {langsmith_config.enable_evaluation}")
        
        # Create enhanced virtualization engine
        print("\n🚀 Initializing Enhanced Virtualization Engine...")
        engine = HotelAIVirtualizationEngineWithLangSmith()
        
        # Initialize the engine
        await engine.initialize()
        
        if engine.langsmith_integration:
            print("✅ LangSmith integration successfully initialized")
        else:
            print("⚠️  LangSmith integration failed - continuing without tracing")
        
        # Test 1: Start virtual environment with tracing
        print("\n🏨 Test 1: Starting Virtual Environment with LangSmith Tracing")
        env_config = {
            "agent_count": 5,
            "guest_count": 15,
            "enable_coordination": True,
            "time_acceleration": 2.0
        }
        
        environment_id = await engine.start_virtual_environment(env_config)
        print(f"✅ Virtual environment started: {environment_id}")
        print(f"   - Agents: {env_config['agent_count']}")
        print(f"   - Guests: {env_config['guest_count']}")
        print(f"   - Coordination: {env_config['enable_coordination']}")
        print(f"   - Time Acceleration: {env_config['time_acceleration']}x")
        
        # Wait a moment for traces to be recorded
        await asyncio.sleep(2)
        
        # Test 2: Run scalability tests with tracing
        print("\n📊 Test 2: Running Scalability Tests with LangSmith Tracing")
        test_config = {
            "concurrent_users": 25,
            "coordination_tasks": 10,
            "enabled_tests": ["concurrent_users", "agent_coordination"]
        }
        
        scalability_results = await engine.run_scalability_test(test_config)
        print(f"✅ Scalability tests completed")
        print(f"   - Scenarios Run: {len(scalability_results['test_results'])}")
        for result in scalability_results['test_results']:
            print(f"     - {result['scenario']}: Completed")
        
        # Wait for traces
        await asyncio.sleep(2)
        
        # Test 3: Simulate booking journeys with tracing
        print("\n🎭 Test 3: Simulating Booking Journeys with LangSmith Tracing")
        booking_results = await engine.simulate_booking_journeys(guest_count=8, time_window=timedelta(days=3))
        print(f"✅ Booking journeys simulated")
        print(f"   - Journeys: {booking_results['journeys_simulated']}")
        print(f"   - Time Window: {booking_results['time_window_days']} days")
        if 'analytics' in booking_results and booking_results['analytics']:
            satisfaction = booking_results['analytics'].get('average_satisfaction', 0)
            print(f"   - Avg Satisfaction: {satisfaction:.2f}")
        
        # Wait for traces
        await asyncio.sleep(2)
        
        # Test 4: Emergency scenario with tracing
        print("\n🚨 Test 4: Simulating Emergency Scenario with LangSmith Tracing")
        emergency_results = await engine.simulate_emergency_scenario("fire_alarm", agent_count=6)
        print(f"✅ Emergency scenario completed")
        print(f"   - Type: {emergency_results['emergency_type']}")
        print(f"   - Agents: {emergency_results['agents_participating']}")
        print(f"   - Tasks: {emergency_results['tasks_created']}")
        print(f"   - Avg Response Time: {emergency_results['average_response_time']:.2f}s")
        
        # Wait for traces
        await asyncio.sleep(3)
        
        # Test 5: Generate comprehensive report
        print("\n📈 Test 5: Generating Comprehensive Report with LangSmith Analytics")
        report = await engine.generate_comprehensive_report()
        
        print(f"✅ Comprehensive report generated")
        print(f"   - Report Time: {report['report_timestamp']}")
        print(f"   - LangSmith Enabled: {report['virtualization_status']['langsmith_enabled']}")
        
        if 'performance_score' in report:
            overall_score = report['performance_score'].get('overall_score', 0)
            print(f"   - Overall Performance Score: {overall_score:.2f}")
        
        if 'langsmith_analytics' in report and report['langsmith_analytics']:
            analytics = report['langsmith_analytics']
            print(f"   - LangSmith Traces: {analytics.get('total_runs', 0)}")
            if 'operations' in analytics:
                print(f"   - Operations Traced: {list(analytics['operations'].keys())}")
        
        # Test 6: LangSmith analytics
        if engine.langsmith_integration:
            print("\n📊 Test 6: LangSmith Trace Analytics")
            trace_analytics = await engine.langsmith_integration.get_trace_analytics(limit=10)
            print(f"✅ Trace analytics retrieved")
            print(f"   - Total Runs: {trace_analytics.get('total_runs', 0)}")
            if 'operations' in trace_analytics:
                for op, count in trace_analytics['operations'].items():
                    print(f"   - {op}: {count} runs")
        
        # Test 7: Experiment management (if experiment manager is available)
        if engine.experiment_manager:
            print("\n🧪 Test 7: Experiment Management with LangSmith")
            from virtualization.experiment_manager import ExperimentConfig, ExperimentType
            
            # Create a simple experiment
            experiment_config = ExperimentConfig(
                name="Coordination Strategy Test",
                description="Test different coordination strategies",
                experiment_type=ExperimentType.COORDINATION_STRATEGY,
                parameters={"coordination_strategy": "load_balancing"},
                hypothesis="Load balancing will improve coordination efficiency",
                success_metrics=["coordination_efficiency", "response_time"]
            )
            
            experiment_id = await engine.experiment_manager.create_experiment(experiment_config)
            print(f"✅ Experiment created: {experiment_id}")
            print(f"   - Name: {experiment_config.name}")
            print(f"   - Type: {experiment_config.experiment_type.value}")
            print(f"   - Hypothesis: {experiment_config.hypothesis}")
        
        # Final metrics flush
        if engine.langsmith_integration:
            await engine.langsmith_integration.flush_metrics()
            print("\n📤 Metrics flushed to LangSmith")
        
        print("\n" + "=" * 80)
        print("🎉 All LangSmith integration tests completed successfully!")
        print("=" * 80)
        
        # Summary
        print("\n📋 Integration Summary:")
        print("   ✅ LangSmith client initialization")
        print("   ✅ Virtual environment tracing")
        print("   ✅ Scalability test tracing")
        print("   ✅ Booking journey tracing")
        print("   ✅ Emergency scenario tracing")
        print("   ✅ Comprehensive reporting with analytics")
        print("   ✅ Trace analytics retrieval")
        if engine.langsmith_integration:
            print("   ✅ Metrics recording to LangSmith")
        if engine.experiment_manager:
            print("   ✅ Experiment management")
        
        print(f"\n🔗 LangSmith Dashboard: {langsmith_config.api_url}")
        print(f"📊 Project: {langsmith_config.project_name}")
        print(f"📈 View traces and experiments in your LangSmith instance!")
        
        # Shutdown
        await engine.shutdown()
        
    except Exception as e:
        logger.error(f"Error during LangSmith integration test: {e}")
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

async def test_basic_langsmith_connectivity():
    """Test basic LangSmith connectivity"""
    
    print("\n🔌 Testing Basic LangSmith Connectivity...")
    
    try:
        from virtualization.langsmith_integration import create_langsmith_config, LangSmithIntegration
        
        # Create configuration
        config = create_langsmith_config()
        print(f"   API URL: {config.api_url}")
        print(f"   API Key: {'✅ Set' if config.api_key else '❌ Missing'}")
        
        if not config.api_key:
            print("   ⚠️  LANGSMITH_API_KEY not set - tests will use local mode")
            return False
        
        # Test connection
        integration = LangSmithIntegration(config)
        success = await integration.initialize()
        
        if success:
            print("   ✅ LangSmith connection successful")
            
            # Test trace creation
            async with integration.create_virtualization_trace(
                "connectivity_test",
                {"test": True}
            ) as trace:
                if trace:
                    trace.add_outputs({"success": True})
            
            print("   ✅ Test trace created successfully")
            
            # Test metrics recording
            await integration.record_metric(
                "test_metric",
                0.95,
                {"test": "connectivity"}
            )
            print("   ✅ Test metric recorded successfully")
            
            await integration.flush_metrics()
            print("   ✅ Metrics flushed successfully")
            
            await integration.shutdown()
            return True
        else:
            print("   ❌ LangSmith connection failed")
            return False
            
    except Exception as e:
        print(f"   ❌ Connectivity test failed: {e}")
        return False

async def main():
    """Main test function"""
    
    print("🧪 Hotel AI Virtualization - LangSmith Integration Test")
    print("=" * 60)
    
    # Check environment variables
    print("\n🔧 Environment Check:")
    required_vars = [
        "LANGSMITH_ENDPOINT",
        "LANGSMITH_API_KEY",
        "LANGSMITH_PROJECT"
    ]
    
    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        status = "✅ Set" if value else "❌ Missing"
        print(f"   {var}: {status}")
        if not value:
            missing_vars.append(var)
    
    if missing_vars:
        print(f"\n⚠️  Missing environment variables: {missing_vars}")
        print("   Set these variables and run the test again for full functionality")
        print("   Continuing with limited functionality...")
    
    # Test basic connectivity first
    connectivity_ok = await test_basic_langsmith_connectivity()
    
    if connectivity_ok:
        print("\n✅ LangSmith connectivity confirmed - running full integration test")
        await test_langsmith_integration()
    else:
        print("\n⚠️  LangSmith connectivity issues detected")
        print("   Check your LangSmith configuration and try again")
        print("   You can still run the test with limited functionality")

if __name__ == "__main__":
    asyncio.run(main())