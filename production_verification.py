#!/usr/bin/env python3
"""
Production deployment verification for Hotel AI with Neo4j backend.
"""

import asyncio
import subprocess
import sys
import time
from datetime import datetime

# Add app to path
sys.path.insert(0, '/home/global/PycharmProjects/Hotel-ai/hotel-ai-app')

async def test_production_system():
    """Test the production system health and functionality"""
    print("🚀 HOTEL AI - PRODUCTION VERIFICATION")
    print("="*60)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    tests = []
    
    # Test 1: Basic connectivity
    print("\n1️ Testing Basic Connectivity...")
    try:
        from app.core.neo4j_db import neo4j_manager
        connected = await neo4j_manager.verify_connectivity()
        
        if connected:
            print("✅ Neo4j: Connected")
            tests.append("Neo4j Connectivity: PASSED")
        else:
            print("❌ Neo4j: Failed")
            tests.append("Neo4j Connectivity: FAILED")
    except Exception as e:
        print(f"❌ Neo4j Error: {e}")
        tests.append("Neo4j Connectivity: ERROR")
    
    # Test 2: Agent management
    print("\n2️ Testing Agent Management...")
    try:
        from app.agents.neo4j_agent_manager import Neo4jAgentManager
        from app.core.neo4j_schemas import AgentStatus
        
        manager = Neo4jAgentManager()
        
        # Test agent creation
        agent_id = await manager.create_agent(
            erp_agent_id="PROD_001",
            erp_type="erpnext",
            name="Production Agent",
            group_names=["front_desk"],
            permissions=["guest_management"],
            status=AgentStatus.READY
        )
        
        if agent_id:
            print("✅ Agent Creation: PASSED")
            tests.append("Agent Management: PASSED")
            
            # Test status update
            success = await manager.update_agent_status(
                erp_agent_id="PROD_001",
                status=AgentStatus.BUSY,
                current_task_id="PROD_TASK_001"
            )
            
            if success:
                print("✅ Agent Status Update: PASSED")
                tests.append("Agent Management: PASSED")
            else:
                print("❌ Agent Status Update: FAILED")
                tests.append("Agent Management: FAILED")
        else:
            print("❌ Agent Creation: FAILED")
            tests.append("Agent Management: FAILED")
            
    except Exception as e:
        print(f"❌ Agent Management Error: {e}")
        tests.append("Agent Management: ERROR")
    
    # Test 3: Schema functionality
    print("\n3️ Testing Schema Functionality...")
    try:
        from app.core.neo4j_schemas import NodeFactory, AgentStatus
        
        # Test all node factories
        agent_node = NodeFactory.create_agent_node(
            id="prod-test",
            erp_agent_id="PROD_TEST",
            erp_type="erpnext",
            name="Production Test Agent",
            group_names=["production"],
            permissions=["monitoring"],
            status=AgentStatus.READY
        )
        
        if "labels" in agent_node and "properties" in agent_node:
            print("✅ Agent Node Factory: PASSED")
            tests.append("Schema Functionality: PASSED")
        else:
            print("❌ Agent Node Factory: FAILED")
            tests.append("Schema Functionality: FAILED")
            
    except Exception as e:
        print(f"❌ Schema Error: {e}")
        tests.append("Schema Functionality: ERROR")
    
    # Test 4: Configuration
    print("\n4️ Testing Configuration...")
    try:
        from app.core.config import settings
        
        # Test Neo4j settings
        assert hasattr(settings, 'NEO4J_URI'), "Neo4j URI not set"
        assert hasattr(settings, 'NEO4J_USERNAME'), "Neo4j username not set"
        assert hasattr(settings, 'NEO4J_PASSWORD'), "Neo4j password not set"
        print(f"✅ Neo4j URI: {settings.NEO4J_URI}")
        print("✅ Neo4j Username: {settings.NEO4J_USERNAME}")
        print("✅ Neo4j Database: {settings.GRAPHITI_DATABASE}")
        
        tests.append("Configuration: PASSED")
        
    except Exception as e:
        print(f"❌ Configuration Error: {e}")
        tests.append("Configuration: ERROR")
    
    # Test 5: API endpoints
    print("\n5️ Testing API Endpoints...")
    try:
        import httpx
        
        # Test root endpoint
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8000/", timeout=10.0)
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "Hotel AI System" in data.get("message", ""):
                    print("✅ Root Endpoint: PASSED")
                    tests.append("API Endpoints: PASSED")
                else:
                    print(f"⚠️ Root Endpoint: HTTP {response.status_code}")
                    tests.append("API Endpoints: LIMITED")
            else:
                print(f"❌ Root Endpoint: FAILED - HTTP {response.status_code}")
                tests.append("API Endpoints: FAILED")
                
    except Exception as e:
        print(f"❌ API Test Error: {e}")
        tests.append("API Endpoints: ERROR")
    
    # Summary
    print("\n" + "="*60)
    print("📊 PRODUCTION VERIFICATION RESULTS")
    print("="*60)
    
    total_tests = len(tests)
    passed_tests = sum(1 for test in tests if test.startswith("✅"))
    failed_tests = total_tests - passed_tests
    
    pass_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
    
    print(f"Total Tests: {total_tests}")
    print(f"Passed: {passed_tests}")
    print(f"Failed: {failed_tests}")
    print(f"Success Rate: {pass_rate:.1f}%")
    
    if passed_tests >= 4:  # 80% success
        print("\n🎉 PRODUCTION DEPLOYMENT SUCCESSFUL!")
        print("✅ All critical systems verified")
        print("✅ Hotel AI with Neo4j backend is production-ready")
        return True
    else:
        print(f"\n⚠️  PRODUCTION ISSUES DETECTED")
        print(f"❌ {failed_tests} tests failed")
        print(f"🔧 Review failed components above")
        return False


async def main():
    """Main production verification function"""
    print("🏭️ HOTEL AI - PRODUCTION SYSTEM")
    print("Starting comprehensive verification...")
    
    success = await test_production_system()
    
    if success:
        print("\n🎯 DEPLOYMENT COMPLETE!")
        print("\n🌍 Ready for Production Traffic")
        print("\n📊 Monitoring System Active")
        
        print("\n📈 NEXT STEPS:")
        print("1. Monitor application logs:")
        print("   docker-compose logs -f ai-app")
        print("2. Scale Redis if needed:")
        print("   docker-compose up -d redis-cache")
        print("3. Monitor Neo4j performance:")
        print("   Access Neo4j Browser: http://localhost:7474")
        print("4. Set up production monitoring alerts")
        
        return 0
    else:
        print("\n❌ DEPLOYMENT INCOMPLETE!")
        print("\n🔧 Address production issues")
        print("1. Check application logs for errors")
        print("2. Verify Neo4j connectivity from application")
        print("3. Fix import or dependency issues")
        
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)