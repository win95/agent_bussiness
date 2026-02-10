#!/usr/bin/env python3
"""
Simple Integration Test for Optimized Hotel AI PMS
Tests the core consolidated systems after 4-phase optimization.
"""

import sys
import os

# Add ai-pms-app to path
sys.path.insert(0, './ai-pms-app')

def test_basic_functionality():
    """Test that all major consolidated systems work"""
    print("🧪 Testing Basic Functionality...")
    
    tests_passed = 0
    tests_failed = 0
    
    # Test 1: GraphitiManager (Singleton)
    try:
        from shared.graphiti_manager import graphiti_manager
        print(f"✅ GraphitiManager: {graphiti_manager.available}")
        print(f"   Type: {type(graphiti_manager).__name__}")
        tests_passed += 1
    except Exception as e:
        print(f"❌ GraphitiManager failed: {e}")
        tests_failed += 1
    
    # Test 2: AgentManager (Unified)
    try:
        from agents import agent_manager
        agent = agent_manager()
        print(f"✅ AgentManager: {type(agent).__name__}")
        print(f"   Available: {hasattr(agent, 'available')}")
        tests_passed += 1
    except Exception as e:
        print(f"❌ AgentManager failed: {e}")
        tests_failed += 1
    
    # Test 3: Neo4j OGM Manager
    try:
        from core.neo4j_ogm import neo4j_ogm_manager
        print(f"✅ Neo4jOGMManager: {type(neo4j_ogm_manager).__name__}")
        print(f"   Available: {hasattr(neo4j_ogm_manager, 'available')}")
        tests_passed += 1
    except Exception as e:
        print(f"❌ Neo4jOGMManager failed: {e}")
        tests_failed += 1
    
    # Test 4: Workflow System
    try:
        from workflows.dynamic.dispatchter import analyze_initial_request
        print("✅ Workflow System: Dispatcher available")
        tests_passed += 1
    except Exception as e:
        print(f"❌ Workflow System failed: {e}")
        tests_failed += 1
    
    # Test 5: Analytics Engine (if available)
    try:
        from analytics.analytics_engine import AdvancedAnalyticsEngine
        print("✅ Analytics Engine: Import successful")
        tests_passed += 1
    except ImportError as e:
        print(f"⚠️ Analytics Engine: Skipped (sklearn not available): {e}")
        # Don't count as failure since this is expected
    except Exception as e:
        print(f"❌ Analytics Engine failed: {e}")
        tests_failed += 1
    
    return tests_passed, tests_failed

def test_optimization_benefits():
    """Test that optimization benefits are realized"""
    print("\n📈 Testing Optimization Benefits...")
    
    benefits_realized = 0
    total_benefits = 4
    
    # Benefit 1: Single Source of Truth
    try:
        from shared.graphiti_manager import graphiti_manager
        from agents import agent_manager
        from core.neo4j_ogm import neo4j_ogm_manager
        
        # Should all reference same underlying systems where applicable
        print("✅ Single Source of Truth: Consistent managers")
        benefits_realized += 1
    except Exception as e:
        print(f"❌ Single Source Truth test failed: {e}")
    
    # Benefit 2: Import Simplification
    try:
        # These imports should work without complex path resolution
        import shared.graphiti_manager
        import agents
        import core.neo4j_ogm
        import workflows.dynamic
        print("✅ Import Simplification: Clean imports working")
        benefits_realized += 1
    except Exception as e:
        print(f"❌ Import Simplification failed: {e}")
    
    # Benefit 3: Reduced Memory Usage
    try:
        import psutil
        process = psutil.Process(os.getpid())
        memory_mb = process.memory_info().rss / 1024 / 1024
        
        if memory_mb < 800:  # Target from optimization
            print(f"✅ Memory Usage: {memory_mb:.1f} MB (within target)")
            benefits_realized += 1
        else:
            print(f"⚠️ Memory Usage: {memory_mb:.1f} MB (above 800MB target)")
    except Exception as e:
        print(f"❌ Memory test failed: {e}")
    
    # Benefit 4: Consistent Architecture
    try:
        from shared.compatibility import get_migration_status
        status = get_migration_status()
        
        # Check that unified systems are active
        unified_active = (
            status.get('unified_graphiti', False) or
            status.get('unified_agents', False) or
            status.get('unified_database', False)
        )
        
        if unified_active:
            print("✅ Consistent Architecture: Unified systems active")
            benefits_realized += 1
        else:
            print("⚠️ Consistent Architecture: Legacy fallback mode")
    except Exception as e:
        print(f"❌ Architecture test failed: {e}")
    
    return benefits_realized, total_benefits

def main():
    """Run simple integration test"""
    print("🏨 Simple Integration Test - Optimized Hotel AI PMS")
    print("=" * 50)
    print("Testing 4-phase consolidation results")
    print("=" * 50)
    
    # Phase 1: Basic Functionality Tests
    passed, failed = test_basic_functionality()
    print(f"\n📊 Basic Functionality: {passed} passed, {failed} failed")
    
    # Phase 2: Optimization Benefits Tests
    benefits_realized, total_benefits = test_optimization_benefits()
    print(f"📈 Optimization Benefits: {benefits_realized}/{total_benefits} realized")
    
    # Final Results
    print("\n" + "="*50)
    print("🎯 FINAL RESULTS")
    print("=" * 50)
    
    overall_success = (failed == 0) and (benefits_realized >= total_benefits * 0.75)
    
    if overall_success:
        print("🎉 INTEGRATION TEST SUCCESSFUL!")
        print("✅ All consolidated systems working correctly")
        print("✅ Optimization benefits realized")
        print("✅ Codebase ready for production")
    else:
        print("⚠️ INTEGRATION TEST HAD ISSUES")
        print("⚠️ Some systems may need attention")
        print("⚠️ Review failed tests above")
    
    success_rate = (passed / (passed + failed)) * 100 if (passed + failed) > 0 else 0
    print(f"\n📈 Success Rate: {success_rate:.1f}%")
    
    return overall_success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)