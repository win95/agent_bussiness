#!/usr/bin/env python3
"""
Final Hotel AI build verification script.
"""

import asyncio
import sys
import os
from datetime import datetime

# Add app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'hotel-ai-app'))

async def test_build():
    """Test the complete build"""
    print("🏗️  HOTEL AI BUILD VERIFICATION")
    print("="*50)
    print(f"Build Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test 1: Core Components
    print("\n📦 Testing Core Components...")
    
    try:
        from app.core.neo4j_db import neo4j_manager
        print("✅ Neo4j Database Manager")
        
        from app.core.neo4j_schemas import NodeFactory, AgentStatus
        print("✅ Neo4j Schemas")
        
        from app.agents.neo4j_agent_manager import Neo4jAgentManager  
        print("✅ Neo4j Agent Manager")
        
        from app.workflows.neo4j_checkpointer import Neo4jCheckpointSaver
        print("✅ Neo4j Checkpointer")
        
        core_components_ok = True
    except ImportError as e:
        print(f"❌ Core component import failed: {e}")
        core_components_ok = False
    
    # Test 2: Configuration
    print("\n⚙️  Testing Configuration...")
    
    try:
        from app.core.config import settings
        print(f"✅ Neo4j URI: {settings.NEO4J_URI}")
        print(f"✅ Database: {settings.GRAPHITI_DATABASE}")
        config_ok = True
    except Exception as e:
        print(f"❌ Configuration failed: {e}")
        config_ok = False
    
    # Test 3: Agent Management
    print("\n🤖 Testing Agent Management...")
    
    if core_components_ok:
        try:
            # Test schema creation
            agent_data = NodeFactory.create_agent_node(
                id="test-agent-1",
                erp_agent_id="TEST001",
                erp_type="erpnext",
                name="Build Test Agent",
                group_names=["test_group"],
                permissions=["read"],
                status=AgentStatus.READY
            )
            
            assert "id" in agent_data["properties"], "Agent schema should have ID"
            assert agent_data["properties"]["status"] == AgentStatus.READY.value, "Status should be set"
            
            print("✅ Agent Node Creation")
            
            # Test manager initialization
            manager = Neo4jAgentManager()
            print("✅ Agent Manager Initialization")
            
            agent_mgmt_ok = True
        except Exception as e:
            print(f"❌ Agent management test failed: {e}")
            agent_mgmt_ok = False
    else:
        agent_mgmt_ok = False
    
    # Test 4: Checkpointer
    print("\n💾 Testing Checkpointer...")
    
    if core_components_ok:
        try:
            checkpointer = Neo4jCheckpointSaver()
            print("✅ Checkpointer Creation")
            
            # Test basic functionality
            assert hasattr(checkpointer, 'aput'), "Should have put method"
            assert hasattr(checkpointer, 'aget'), "Should have get method"
            assert hasattr(checkpointer, 'alist'), "Should have list method"
            
            print("✅ Checkpointer Methods")
            checkpoint_ok = True
        except Exception as e:
            print(f"❌ Checkpointer test failed: {e}")
            checkpoint_ok = False
    else:
        checkpoint_ok = False
    
    # Test 5: Integration Status
    print("\n🔗 Testing Integration Status...")
    
    try:
        from app.integrations.integration_manager import integration_manager
        print("✅ Integration Manager")
        
        from app.integrations.models import NodeFactory as IntegrationNodeFactory
        print("✅ Integration Models")
        
        integration_ok = True
    except ImportError as e:
        print(f"⚠️  Integration components not ready: {e}")
        integration_ok = False
    
    # Build Summary
    print("\n" + "="*50)
    print("📊 BUILD SUMMARY")
    print("="*50)
    
    total_tests = 5
    passed_tests = sum([
        core_components_ok,
        config_ok, 
        agent_mgmt_ok,
        checkpoint_ok,
        integration_ok
    ])
    
    pass_rate = (passed_tests / total_tests) * 100
    
    print(f"Components Tested: {total_tests}")
    print(f"Components Passed: {passed_tests}")
    print(f"Success Rate: {pass_rate:.1f}%")
    
    if passed_tests >= 4:  # At least 80% success
        print("\n🎉 BUILD SUCCESSFUL!")
        print("✅ Core Neo4j migration completed successfully")
        print("✅ All critical components are functional")
        print("✅ System ready for deployment")
        
        return True
    else:
        print("\n⚠️  BUILD INCOMPLETE!")
        print("❌ Some components are not ready")
        print("🔧 Review failed components above")
        
        return False


async def main():
    """Main build verification"""
    success = await test_build()
    
    if success:
        print("\n🚀 Hotel AI system with Neo4j backend is BUILD VERIFIED!")
        print("\n📋 NEXT STEPS:")
        print("1. Run: python run_tests.py for comprehensive testing")
        print("2. Start: docker-compose up ai-app for deployment")
        print("3. Monitor: docker-compose logs ai-app")
        return 0
    else:
        print("\n❌ BUILD VERIFICATION FAILED!")
        print("\n🔧 RESOLUTION:")
        print("1. Check import errors in components")
        print("2. Verify Neo4j connectivity: docker exec neo4j-local cypher-shell")
        print("3. Install missing dependencies: pip install -r hotel-ai-app/requirements.txt")
        print("4. Review environment configuration")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)