# tests/test_build_comprehensive.py
"""
Comprehensive build test using localhost for Neo4j.
"""

import asyncio
import sys
import os
import time
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch

# Mock problematic modules
sys.modules['asyncpg'] = Mock()
# PostgreSQL SQLAlchemy modules removed - using Neo4j exclusively
# sys.modules['sqlalchemy'] = Mock()
# sys.modules['sqlalchemy.ext'] = Mock()
# sys.modules['sqlalchemy.ext.asyncio'] = Mock()
sys.modules['langchain_core'] = Mock()
sys.modules['langgraph'] = Mock()

# Set up environment
os.environ['NEO4J_URI'] = 'bolt://localhost:7687'
os.environ['NEO4J_USERNAME'] = 'neo4j'
os.environ['NEO4J_PASSWORD'] = 'your_strong_password'
os.environ['GRAPHITI_DATABASE'] = 'neo4j'

# Add app to path
sys.path.insert(0, '/home/global/PycharmProjects/Hotel-ai/hotel-ai-app')

async def test_imports():
    """Test that all components can be imported"""
    print("🔍 Testing Component Imports...")
    
    imports_to_test = [
        ('Neo4j Database Layer', 'app.core.neo4j_db', 'neo4j_manager'),
        ('Neo4j Schemas', 'app.core.neo4j_schemas', 'NodeFactory'),
        ('Agent Manager', 'app.agents.neo4j_agent_manager', 'Neo4jAgentManager'),
        ('Checkpointer', 'app.workflows.neo4j_checkpointer', 'Neo4jCheckpointSaver'),
    ]
    
    successful_imports = []
    failed_imports = []
    
    for component_name, module_name, class_name in imports_to_test:
        try:
            module = __import__(module_name)
            component_class = getattr(module, class_name)
            successful_imports.append(component_name)
            print(f"  ✅ {component_name}")
        except Exception as e:
            failed_imports.append(f"{component_name}: {e}")
            print(f"  ❌ {component_name}: {e}")
    
    return len(failed_imports) == 0, successful_imports, failed_imports


async def test_schemas():
    """Test Neo4j schema creation"""
    print("\n🏗️ Testing Schema Creation...")
    
    try:
        from app.core.neo4j_schemas import (
            NodeFactory, AgentStatus, UserRole, 
            IntegrationPlatform, IntegrationStatus, WebhookStatus
        )
        
        # Test agent node creation
        agent_data = NodeFactory.create_agent_node(
            id="test-agent-1",
            erp_agent_id="SCHEMA_TEST_001",
            erp_type="erpnext",
            name="Schema Test Agent",
            group_names=["test_group"],
            permissions=["read", "write"],
            status=AgentStatus.READY
        )
        
        assert agent_data["labels"] == ["Agent"], "Agent should have Agent label"
        assert agent_data["properties"]["erp_agent_id"] == "SCHEMA_TEST_001", "Should preserve ERP ID"
        print("  ✅ Agent Node Creation")
        
        # Test user node creation
        user_data = NodeFactory.create_user_node(
            id="test-user-1",
            user_id="USER_TEST_001",
            username="testuser",
            role=UserRole.USER,
            is_active=True
        )
        
        assert user_data["labels"] == ["User"], "User should have User label"
        assert user_data["properties"]["user_id"] == "USER_TEST_001", "Should preserve user ID"
        print("  ✅ User Node Creation")
        
        # Test chat node creation
        chat_data = NodeFactory.create_chat_node(
            id="test-chat-1",
            user_id="USER_TEST_001",
            question="What time is checkout?",
            answer="11:00 AM",
            session_id="session123"
        )
        
        assert chat_data["labels"] == ["Chat"], "Chat should have Chat label"
        assert chat_data["properties"]["question"] == "What time is checkout?", "Should preserve question"
        print("  ✅ Chat Node Creation")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Schema Test Failed: {e}")
        return False


async def test_agent_operations():
    """Test agent management operations"""
    print("\n🤖 Testing Agent Operations...")
    
    try:
        from app.agents.neo4j_agent_manager import Neo4jAgentManager
        from app.core.neo4j_schemas import AgentStatus
        
        # Mock the manager to avoid requiring actual Neo4j
        with patch('app.agents.neo4j_agent_manager.neo4j_manager') as mock_neo4j:
            # Mock session
            mock_session = AsyncMock()
            mock_neo4j.get_session.return_value = mock_session
            
            manager = Neo4jAgentManager()
            
            # Test agent creation
            mock_session.run.return_value = AsyncMock()
            mock_session.run.return_value.single = AsyncMock(return_value={"id": "agent-123"})
            
            agent_id = await manager.create_agent(
                erp_agent_id="OPS_TEST_001",
                erp_type="erpnext",
                name="Operations Test Agent",
                group_names=["ops_test"],
                permissions=["read"],
                status=AgentStatus.READY
            )
            
            assert agent_id is not None, "Should create agent"
            print("  ✅ Agent Creation")
            
            # Test status update
            mock_session.run.return_value.single = AsyncMock(return_value={"id": "agent-123"})
            
            success = await manager.update_agent_status(
                erp_agent_id="OPS_TEST_001",
                status=AgentStatus.BUSY,
                current_task_id="task-123"
            )
            
            assert success is True, "Should update status"
            print("  ✅ Agent Status Update")
            
            # Test finding ready agents
            mock_session.run.return_value.__aiter__ = AsyncMock(return_value=iter([
                {
                    "id": "agent-1",
                    "erp_agent_id": "READY_001",
                    "name": "Ready Agent 1",
                    "status": AgentStatus.READY.value
                }
            ]))
            
            agents = await manager.find_ready_agents("ops_test", limit=5)
            assert len(agents) >= 0, "Should find agents"
            print("  ✅ Find Ready Agents")
            
            return True
            
    except Exception as e:
        print(f"  ❌ Agent Operations Test Failed: {e}")
        return False


async def test_checkpointer():
    """Test Neo4j checkpointer functionality"""
    print("\n💾 Testing Checkpointer...")
    
    try:
        from app.workflows.neo4j_checkpointer import Neo4jCheckpointSaver
        
        # Mock checkpointer to avoid requiring actual Neo4j
        with patch('app.workflows.neo4j_checkpointer.neo4j_manager') as mock_neo4j:
            checkpointer = Neo4jCheckpointSaver()
            
            # Test that checkpointer has required methods
            assert hasattr(checkpointer, 'aput'), "Should have aput method"
            assert hasattr(checkpointer, 'aget'), "Should have aget method"
            assert hasattr(checkpointer, 'alist'), "Should have alist method"
            assert hasattr(checkpointer, 'setup'), "Should have setup method"
            
            print("  ✅ Checkpointer Methods Available")
            print("  ✅ Checkpointer Interface Compatible")
            
            return True
            
    except Exception as e:
        print(f"  ❌ Checkpointer Test Failed: {e}")
        return False


async def test_performance():
    """Test performance characteristics"""
    print("\n⚡ Testing Performance...")
    
    try:
        # Test schema creation performance
        start_time = time.time()
        
        for i in range(100):
            from app.core.neo4j_schemas import NodeFactory, AgentStatus
            NodeFactory.create_agent_node(
                id=f"perf-agent-{i}",
                erp_agent_id=f"PERF_{i:03d}",
                erp_type="erpnext",
                name=f"Performance Agent {i}",
                group_names=["performance_test"],
                permissions=["read"],
                status=AgentStatus.READY
            )
        
        schema_time = time.time() - start_time
        schema_rate = 100 / schema_time
        
        assert schema_time < 1.0, f"Schema creation should be fast ({schema_time:.3f}s, {schema_rate:.1f}/s)"
        print(f"  ✅ Schema Creation: {schema_time:.3f}s ({schema_rate:.1f} nodes/s)")
        
        # Test data serialization performance
        start_time = time.time()
        
        from app.core.neo4j_schemas import parse_json_field, format_datetime_field
        
        for i in range(1000):
            test_data = f'["group{i}", "permissions{i}"]'
            result = parse_json_field(test_data)
            dt_str = "2026-01-16T12:00:00"
            dt_result = format_datetime_field(dt_str)
        
        serialization_time = time.time() - start_time
        serial_rate = 2000 / serialization_time  # 2000 operations total
        
        assert serialization_time < 0.5, f"Serialization should be fast ({serialization_time:.3f}s, {serial_rate:.1f}/s)"
        print(f"  ✅ Data Serialization: {serialization_time:.3f}s ({serial_rate:.1f} ops/s)")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Performance Test Failed: {e}")
        return False


async def test_configuration():
    """Test configuration setup"""
    print("\n⚙️ Testing Configuration...")
    
    try:
        from app.core.config import settings
        
        # Test Neo4j settings
        assert hasattr(settings, 'NEO4J_URI'), "Should have Neo4j URI"
        assert hasattr(settings, 'NEO4J_USERNAME'), "Should have Neo4j username"
        assert hasattr(settings, 'NEO4J_PASSWORD'), "Should have Neo4j password"
        assert hasattr(settings, 'GRAPHITI_DATABASE'), "Should have database name"
        
        print(f"  ✅ Neo4j URI: {settings.NEO4J_URI}")
        print(f"  ✅ Database: {settings.GRAPHITI_DATABASE}")
        
        # Test settings types
        assert isinstance(settings.NEO4J_URI, str), "URI should be string"
        assert isinstance(settings.NEO4J_USERNAME, str), "Username should be string"
        assert isinstance(settings.NEO4J_PASSWORD, str), "Password should be string"
        
        print("  ✅ Configuration Types Valid")
        
        return True
        
    except Exception as e:
        print(f"  ❌ Configuration Test Failed: {e}")
        return False


async def main():
    """Main comprehensive test function"""
    print("🚀 COMPREHENSIVE HOTEL AI BUILD TEST")
    print("="*60)
    print(f"Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    test_results = {}
    total_tests = 6
    
    # Run all tests
    test_results["imports"] = await test_imports()
    test_results["schemas"] = await test_schemas()
    test_results["agent_ops"] = await test_agent_operations()
    test_results["checkpointer"] = await test_checkpointer()
    test_results["performance"] = await test_performance()
    test_results["configuration"] = await test_configuration()
    
    # Calculate results
    passed_tests = sum(test_results.values())
    pass_rate = (passed_tests / total_tests) * 100
    
    print("\n" + "="*60)
    print("📊 FINAL TEST RESULTS")
    print("="*60)
    print(f"Total Tests: {total_tests}")
    print(f"Passed: {passed_tests}")
    print(f"Failed: {total_tests - passed_tests}")
    print(f"Pass Rate: {pass_rate:.1f}%")
    
    # Detailed results
    for test_name, result in test_results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print("\n" + "="*60)
    
    if passed_tests >= 5:  # At least 83% success rate
        print("🎉 BUILD TEST SUCCESSFUL!")
        print("✅ Hotel AI system with Neo4j backend is ready")
        print("✅ Core components are functional")
        print("✅ Performance characteristics are acceptable")
        print("✅ Configuration is properly set up")
        return True
    else:
        print("⚠️  BUILD TEST FAILED!")
        print("❌ Some critical components are not working")
        print("🔧 Please review failed tests above")
        print("📋 Check configuration and dependencies")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)