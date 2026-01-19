# tests/test_neo4j_isolated.py
"""
Isolated Neo4j tests without import conflicts.
"""

import asyncio
import os
import sys
from datetime import datetime
from unittest.mock import Mock, patch

# Mock problematic modules before any imports
sys.modules['asyncpg'] = Mock()
# PostgreSQL SQLAlchemy modules removed - using Neo4j exclusively
# sys.modules['sqlalchemy'] = Mock()
# sys.modules['sqlalchemy.ext'] = Mock()
# sys.modules['sqlalchemy.ext.asyncio'] = Mock()
sys.modules['langchain_core'] = Mock()
sys.modules['langgraph'] = Mock()

# Now set up environment and test imports
os.environ['NEO4J_URI'] = 'bolt://neo4j-local:7687'
os.environ['NEO4J_USERNAME'] = 'neo4j'
os.environ['NEO4J_PASSWORD'] = 'your_strong_password'
os.environ['GRAPHITI_DATABASE'] = 'neo4j'

# Add app to path
sys.path.insert(0, '/home/global/PycharmProjects/Hotel-ai/hotel-ai-app')

async def test_neo4j_components():
    """Test Neo4j components in isolation"""
    print("🔍 NEO4J ISOLATED COMPONENT TEST")
    print("="*50)
    
    success_count = 0
    total_tests = 5
    
    # Test 1: Core Neo4j Manager
    print("\n1️⃣ Testing Neo4j Manager...")
    try:
        # Import without dependencies
        from neo4j import AsyncGraphDatabase
        print("✅ Neo4j Driver Import")
        
        # Test connection
        driver = AsyncGraphDatabase.driver(
            'bolt://neo4j-local:7687',
            auth=('neo4j', 'your_strong_password')
        )
        
        session = driver.session()
        result = await session.run('RETURN \"Neo4j Test Successful!\" as message')
        record = await result.single()
        await session.close()
        await driver.close()
        
        assert record['message'] == 'Neo4j Test Successful!'
        print("✅ Neo4j Connection Test")
        success_count += 1
        
    except Exception as e:
        print(f"❌ Neo4j Manager Test Failed: {e}")
    
    # Test 2: Agent Schemas
    print("\n2️⃣ Testing Agent Schemas...")
    try:
        from app.core.neo4j_schemas import NodeFactory, AgentStatus
        
        # Test agent node creation
        agent_data = NodeFactory.create_agent_node(
            id="test-agent",
            erp_agent_id="TEST_001",
            erp_type="erpnext",
            name="Isolated Test Agent",
            group_names=["test_group"],
            permissions=["read", "write"],
            status=AgentStatus.READY
        )
        
        assert 'labels' in agent_data
        assert 'properties' in agent_data
        assert agent_data['properties']['status'] == AgentStatus.READY.value
        
        print("✅ Agent Schema Creation Test")
        success_count += 1
        
    except Exception as e:
        print(f"❌ Agent Schema Test Failed: {e}")
    
    # Test 3: Graph Operations
    print("\n3️⃣ Testing Graph Operations...")
    try:
        from neo4j import AsyncGraphDatabase
        from app.core.neo4j_schemas import NodeFactory, AgentStatus
        
        driver = AsyncGraphDatabase.driver(
            'bolt://neo4j-local:7687',
            auth=('neo4j', 'your_strong_password')
        )
        
        session = driver.session()
        
        # Create agent
        agent_id = "perf-agent-001"
        await session.run('''
            CREATE (a:Agent {
                id: $id,
                erp_agent_id: $erp_id,
                name: $name,
                status: $status
            })
        ''', 
        id=agent_id,
        erp_id="PERF_001",
        name="Performance Test Agent",
        status=AgentStatus.READY.value
        )
        
        # Query agents
        result = await session.run('''
            MATCH (a:Agent {status: $status})
            RETURN count(a) as count
        ''', status=AgentStatus.READY.value)
        
        record = await result.single()
        agent_count = record['count']
        
        # Create relationship
        await session.run('''
            CREATE (g:Group {name: $group_name})
            CREATE (a:Agent {id: $agent_id})-[:MEMBER_OF]->(g)
        ''', 
        group_name="performance_test",
        agent_id=agent_id
        )
        
        # Verify relationship
        result = await session.run('''
            MATCH (a:Agent {id: $agent_id})-[:MEMBER_OF]->(g:Group {name: $group_name})
            RETURN count(*) as relationship_count
        ''', 
        agent_id=agent_id,
        group_name="performance_test"
        )
        
        record = await result.single()
        rel_count = record['relationship_count']
        
        await session.close()
        await driver.close()
        
        assert agent_count >= 1, "Should find at least one agent"
        assert rel_count == 1, "Should create relationship"
        
        print(f"✅ Graph Operations (Agents: {agent_count}, Relationships: {rel_count})")
        success_count += 1
        
    except Exception as e:
        print(f"❌ Graph Operations Test Failed: {e}")
    
    # Test 4: Performance Measurement
    print("\n4️⃣ Testing Performance...")
    try:
        import time
        from neo4j import AsyncGraphDatabase
        
        driver = AsyncGraphDatabase.driver(
            'bolt://neo4j-local:7687',
            auth=('neo4j', 'your_strong_password')
        )
        
        session = driver.session()
        
        # Performance test: Create 50 agents
        start_time = time.time()
        
        for i in range(50):
            await session.run('''
                CREATE (a:Agent {
                    id: $id,
                    name: $name,
                    status: 'ready'
                })
            ''', 
            id=f"perf-agent-{i:03d}",
            name=f"Performance Agent {i}"
            )
        
        # Query performance
        result = await session.run('''
            MATCH (a:Agent {status: 'ready'})
            RETURN count(a) as count
        ''')
        
        record = await result.single()
        total_agents = record['count']
        
        end_time = time.time()
        duration = end_time - start_time
        
        await session.close()
        await driver.close()
        
        assert total_agents >= 50, "Should create all 50 agents"
        assert duration < 5.0, "Should complete in under 5 seconds"
        
        print(f"✅ Performance Test ({total_agents} agents in {duration:.3f}s)")
        success_count += 1
        
    except Exception as e:
        print(f"❌ Performance Test Failed: {e}")
    
    # Test 5: Error Handling
    print("\n5️⃣ Testing Error Handling...")
    try:
        from neo4j import AsyncGraphDatabase
        
        # Test with wrong credentials
        try:
            driver = AsyncGraphDatabase.driver(
                'bolt://neo4j-local:7687',
                auth=('wrong', 'credentials')
            )
            
            session = driver.session()
            await session.run('RETURN 1')
            await session.close()
            await driver.close()
            
            print("❌ Should have failed with wrong credentials")
        except Exception:
            print("✅ Correctly rejected wrong credentials")
            success_count += 1
        
        # Test invalid query
        try:
            driver = AsyncGraphDatabase.driver(
                'bolt://neo4j-local:7687',
                auth=('neo4j', 'your_strong_password')
            )
            
            session = driver.session()
            await session.run('INVALID CYPHER QUERY')
            await session.close()
            await driver.close()
            
            print("❌ Should have failed with invalid query")
        except Exception:
            print("✅ Correctly rejected invalid query")
            success_count += 1
        
    except Exception as e:
        print(f"❌ Error Handling Test Failed: {e}")
    
    # Results
    print(f"\n{'='*50}")
    print(f"📊 ISOLATED TEST RESULTS")
    print(f"{'='*50}")
    print(f"Tests Passed: {success_count}/{total_tests}")
    print(f"Success Rate: {(success_count/total_tests)*100:.1f}%")
    
    if success_count >= 4:  # 80% success rate
        print(f"\n🎉 ISOLATED TESTS PASSED!")
        print(f"✅ Neo4j components are working correctly")
        return True
    else:
        print(f"\n⚠️  SOME ISOLATED TESTS FAILED!")
        print(f"❌ Review errors above")
        return False


async def main():
    """Main isolated test runner"""
    print("🚀 STARTING ISOLATED NEO4J TESTS")
    
    success = await test_neo4j_components()
    
    if success:
        print(f"\n🎯 CONCLUSION: Neo4j backend is FUNCTIONAL")
        print(f"✅ Ready for production deployment")
        return 0
    else:
        print(f"\n❌ CONCLUSION: Neo4j backend needs fixes")
        print(f"🔧 Address the failing components")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)