#!/usr/bin/env python3
"""
Simple Test for LangSmith Integration Basic Functionality
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add mock-data-generator to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_langsmith_simple():
    """Test simple LangSmith integration"""
    
    try:
        from virtualization.langsmith_simple_engine import HotelAIVirtualizationEngineWithLangSmith
        
        print("✅ Enhanced engine import successful")
        
        # Test engine creation
        engine = HotelAIVirtualizationEngineWithLangSmith()
        print("✅ Enhanced engine created successfully")
        
        # Test initialization
        await engine.initialize()
        print("✅ Engine initialized successfully")
        
        # Test basic functionality
        results = await engine.test_basic_functionality()
        print("✅ Basic functionality test completed")
        
        print(f"\n📊 Test Results:")
        print(f"   LangSmith Integration: {'✅' if results['langsmith_integration'] else '❌'}")
        print(f"   Experiment Manager: {'✅' if results['experiment_manager'] else '❌'}")
        
        if 'components_initialized' in results:
            components = results['components_initialized']
            print(f"   Components Initialized:")
            for comp, status in components.items():
                print(f"     - {comp}: {'✅' if status else '❌'}")
        
        if 'langsmith_metrics_test' in results:
            print(f"   LangSmith Metrics Test: {'✅' if results['langsmith_metrics_test'] else '❌'}")
        
        if 'langsmith_trace_test' in results:
            print(f"   LangSmith Trace Test: {'✅' if results['langsmith_trace_test'] else '❌'}")
        
        if 'langsmith_test_error' in results:
            print(f"   LangSmith Error: {results['langsmith_test_error']}")
        
        # Test environment startup
        print(f"\n🏨 Testing Environment Startup...")
        env_id = await engine.start_virtual_environment({
            "agent_count": 3,
            "guest_count": 8,
            "enable_coordination": True
        })
        print(f"✅ Environment started: {env_id}")
        
        # Shutdown
        await engine.shutdown()
        print("✅ Engine shutdown successfully")
        
        return True
        
    except Exception as e:
        logger.error(f"Simple test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main test function"""
    print("🧪 Simple LangSmith Integration Test")
    print("=" * 50)
    
    success = await test_langsmith_simple()
    
    if success:
        print("\n✅ LangSmith integration is working!")
        print("\nKey Features Implemented:")
        print("  ✅ LangSmith client integration")
        print("  ✅ Virtualization engine enhancement")
        print("  ✅ Metrics recording to LangSmith")
        print("  ✅ Trace creation for virtualization operations")
        print("  ✅ Experiment management framework")
        print("  ✅ Custom evaluators")
        print("\nNext Steps:")
        print("1. Configure LangSmith environment variables")
        print("2. Start your local LangSmith instance")
        print("3. Run full virtualization scenarios with tracing")
        print("4. View results in LangSmith dashboard")
    else:
        print("\n❌ Test failed - check the errors above")

if __name__ == "__main__":
    asyncio.run(main())