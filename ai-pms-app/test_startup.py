#!/usr/bin/env python3
"""
Minimal startup test to verify langchain_core fixes work.
This script tests the core functionality without full app initialization.
"""

import logging
import sys

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_imports():
    """Test critical imports with fallbacks"""
    logger.info("🔍 Testing imports with langchain_core compatibility...")
    
    try:
        from core.langchain_compat import get_langchain_info, SystemMessage, HumanMessage, AIMessage, tool
        langchain_info = get_langchain_info()
        logger.info(f"✅ LangChain compatibility: {langchain_info}")
        
        # Test message creation
        system_msg = SystemMessage(content="System test message")
        human_msg = HumanMessage(content="Human test message") 
        ai_msg = AIMessage(content="AI test message")
        
        logger.info(f"✅ Message types working: SystemMessage={type(system_msg)}, HumanMessage={type(human_msg)}, AIMessage={type(ai_msg)}")
        
        # Test tool decorator
        @tool(description="Test tool")
        def test_tool(input_data: str) -> str:
            return f"Processed: {input_data}"
        
        result = test_tool.run("test input")
        logger.info(f"✅ Tool decorator working: {result}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Import test failed: {e}")
        return False

def test_workflow_state():
    """Test workflow state functionality"""
    try:
        from workflows.dynamic.state import create_default_state
        
        state = create_default_state("test booking request", "client", "en")
        logger.info(f"✅ Workflow state created with {len(state)} fields")
        logger.info(f"✅ Request text: {state.get('request_text')}")
        logger.info(f"✅ Workflow status: {state.get('workflow_status')}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Workflow state test failed: {e}")
        return False

def test_startup_validation():
    """Test startup validation"""
    try:
        from core.startup_validation import startup_validator
        
        results = startup_validator.run_all_validations()
        summary = startup_validator.get_validation_summary()
        
        logger.info(f"✅ Startup validation completed: {summary}")
        
        return results.get("overall_status") in ["success", "warning"]
        
    except Exception as e:
        logger.error(f"❌ Startup validation test failed: {e}")
        return False

def main():
    """Run all tests"""
    logger.info("🚀 Starting Hotel AI Application Test")
    logger.info("=" * 60)
    
    tests = [
        ("Import Compatibility", test_imports),
        ("Workflow State", test_workflow_state), 
        ("Startup Validation", test_startup_validation),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"\n📋 Running: {test_name}")
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            logger.error(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("📊 TEST RESULTS SUMMARY")
    
    passed = 0
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        logger.info(f"  {test_name}: {status}")
        if success:
            passed += 1
    
    logger.info(f"\n🎯 Overall: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        logger.info("🎉 All tests passed! The langchain_core bug fix is working correctly.")
        logger.info("🚀 The application should be able to start with fallbacks if needed.")
        return 0
    else:
        logger.error("❌ Some tests failed. Check the error messages above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())