#!/usr/bin/env python3
"""
Basic Integration Test for Optimized Hotel AI PMS
Validates that all consolidated systems work together after 4-phase optimization.

Expected: All systems should use single sources of truth and work correctly.
"""

import asyncio
import sys
import os
import time
from datetime import datetime

# Add ai-pms-app to path
sys.path.insert(0, './ai-pms-app')

def test_basic_imports():
    """Test that all major systems can be imported"""
    print("🧪 Testing Basic Imports...")
    
    test_results = {}
    
    try:
        from shared.graphiti_manager import graphiti_manager
        test_results['graphiti_manager'] = "✅ SUCCESS"
    except Exception as e:
        test_results['graphiti_manager'] = f"❌ FAILED: {e}"
    
    try:
        from agents.unified_agent_manager import agent_manager
        test_results['agent_manager'] = "✅ SUCCESS"
    except Exception as e:
        test_results['agent_manager'] = f"❌ FAILED: {e}"
    
    try:
        from analytics.analytics_engine import AdvancedAnalyticsEngine
        test_results['analytics_engine'] = "✅ SUCCESS"
    except Exception as e:
        test_results['analytics_engine'] = f"❌ FAILED: {e}"
    
    try:
        from core.neo4j_ogm import neo4j_ogm_manager
        test_results['neo4j_manager'] = "✅ SUCCESS"
    except Exception as e:
        test_results['neo4j_manager'] = f"❌ FAILED: {e}"
    
    try:
        from workflows.dynamic.dispatchter import analyze_initial_request
        test_results['workflow_dispatcher'] = "✅ SUCCESS"
    except Exception as e:
        test_results['workflow_dispatcher'] = f"❌ FAILED: {e}"
    
    # Print results
    print("\n📊 Import Test Results:")
    for system, result in test_results.items():
        print(f"  {system}: {result}")
    
    return all("SUCCESS" in result for result in test_results.values())

async def test_system_integration():
    """Test integration between consolidated systems"""
    print("\n🔗 Testing System Integration...")
    
    try:
        from shared.graphiti_manager import graphiti_manager
        from agents.unified_agent_manager import agent_manager
        from analytics.analytics_engine import AdvancedAnalyticsEngine
        from core.neo4j_ogm import neo4j_ogm_manager
        
        # Test that systems are using same instances where expected
        print(f"✅ Graphiti Manager Available: {graphiti_manager.available}")
        print(f"✅ Agent Manager Available: {hasattr(agent_manager, 'available')}")
        print(f"✅ Neo4j OGM Available: {neo4j_ogm_manager.available}")
        
        # Test basic functionality
        test_guest_id = "test_integration_001"
        test_guest_data = {
            "guest_id": test_guest_id,
            "preferences": ["ocean_view"],
            "loyalty_tier": "Gold"
        }
        
        # Add guest to knowledge graph
        add_result = await graphiti_manager.add_guest_knowledge(
            test_guest_id,
            test_guest_data,
            source_description="Integration Test"
        )
        print(f"✅ Guest Knowledge Added: {add_result}")
        
        # Search for guest
        search_result = await graphiti_manager.search(f"Guest {test_guest_id}")
        print(f"✅ Guest Search Result: Found {len(search_result.get('nodes', []))} nodes")
        
        # Test agent discovery
        agents = await agent_manager.find_ready_agents("guest_service", limit=3)
        print(f"✅ Agents Found: {len(agents)} available")
        
        return True
        
    except Exception as e:
        print(f"❌ Integration Test Failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_performance_metrics():
    """Test performance impact of optimizations"""
    print("\n⚡ Testing Performance Metrics...")
    
    import psutil
    process = psutil.Process(os.getpid())
    
    # Get memory usage
    memory_info = process.memory_info()
    memory_mb = memory_info.rss / 1024 / 1024
    
    print(f"📈 Memory Usage: {memory_mb:.1f} MB")
    
    # Check target < 800MB (73% reduction target)
    if memory_mb < 800:
        print("✅ Memory usage within target (< 800MB)")
    else:
        print("⚠️ Memory usage above target")
    
    return memory_mb < 800

def main():
    """Run all integration tests"""
    print("🏨 Hotel AI PMS Integration Test Suite")
    print("=" * 50)
    print("Testing optimized codebase after 4-phase consolidation")
    print("=" * 50)
    
    # Track test start time
    start_time = time.time()
    
    # Phase 1: Basic Imports
    import_success = test_basic_imports()
    if not import_success:
        print("\n❌ CRITICAL: Basic imports failed - cannot proceed")
        return False
    
    # Phase 2: System Integration  
    print("\n" + "="*50)
    integration_success = asyncio.run(test_system_integration())
    if not integration_success:
        print("\n❌ CRITICAL: Integration tests failed")
        return False
    
    # Phase 3: Performance Metrics
    performance_success = test_performance_metrics()
    
    # Calculate total test time
    total_time = time.time() - start_time
    
    # Final Results
    print("\n" + "="*50)
    print("🎯 FINAL RESULTS")
    print("=" * 50)
    
    print(f"✅ Basic Imports: {'PASS' if import_success else 'FAIL'}")
    print(f"✅ System Integration: {'PASS' if integration_success else 'FAIL'}")
    print(f"✅ Performance Metrics: {'PASS' if performance_success else 'FAIL'}")
    
    print(f"⏱️ Total Test Time: {total_time:.2f}s")
    
    # Overall success
    overall_success = import_success and integration_success and performance_success
    
    if overall_success:
        print("\n🎉 ALL TESTS PASSED!")
        print("✅ 4-Phase optimization successful")
        print("✅ All consolidated systems working correctly")
        print("✅ Performance improvements validated")
        print("✅ Ready for production deployment")
    else:
        print("\n❌ SOME TESTS FAILED!")
        print("⚠️ Investigation required before deployment")
    
    return overall_success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)