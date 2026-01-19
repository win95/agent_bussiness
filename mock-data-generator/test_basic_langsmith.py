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

async def test_basic_langsmith():
    """Test basic LangSmith integration functionality"""
    
    try:
        from virtualization.langsmith_integration import create_langsmith_config
        
        # Test config creation
        config = create_langsmith_config()
        print(f"✅ LangSmith config created successfully")
        print(f"   API URL: {config.api_url}")
        print(f"   Project: {config.project_name}")
        print(f"   Tracing: {config.enable_tracing}")
        
        # Test enhanced engine import
        from virtualization.langsmith_enhanced_engine import HotelAIVirtualizationEngineWithLangSmith
        
        print(f"✅ Enhanced engine import successful")
        
        # Test engine creation
        engine = HotelAIVirtualizationEngineWithLangSmith()
        print(f"✅ Enhanced engine created successfully")
        
        # Test experiment manager import
        from virtualization.experiment_manager import ExperimentManager, ExperimentType
        
        print(f"✅ Experiment manager import successful")
        
        # Test experiment manager creation
        exp_manager = ExperimentManager()
        print(f"✅ Experiment manager created successfully")
        
        # Test evaluators import
        from virtualization.langsmith_evaluators import get_all_evaluators
        
        print(f"✅ Evaluators import successful")
        
        # Get all evaluators
        evaluators = get_all_evaluators()
        print(f"✅ Found {len(evaluators)} evaluators:")
        for name in evaluators.keys():
            print(f"   - {name}")
        
        print(f"\n🎉 All basic LangSmith integration tests passed!")
        return True
        
    except Exception as e:
        logger.error(f"Basic test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main test function"""
    print("🧪 Basic LangSmith Integration Test")
    print("=" * 50)
    
    success = await test_basic_langsmith()
    
    if success:
        print("\n✅ All tests passed - LangSmith integration is ready!")
        print("\nNext steps:")
        print("1. Set up LangSmith environment variables:")
        print("   export LANGSMITH_ENDPOINT=http://localhost:1980/api/v1")
        print("   export LANGSMITH_API_KEY=your_api_key")
        print("   export LANGSMITH_PROJECT=hotel-ai-virtualization")
        print("2. Start your local LangSmith instance:")
        print("   cd langsmith-local && docker-compose up -d")
        print("3. Run the full integration test:")
        print("   python test_langsmith_integration.py")
    else:
        print("\n❌ Tests failed - check the errors above")

if __name__ == "__main__":
    asyncio.run(main())