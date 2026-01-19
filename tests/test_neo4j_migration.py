# tests/test_neo4j_migration.py
"""
Comprehensive QA tests for PostgreSQL to Neo4j migration.
Tests core functionality, data integrity, and performance.
"""

import pytest
import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List

# Neo4j imports
from app.core.neo4j_db import neo4j_manager, get_neo4j_session
from app.core.neo4j_schemas import (
    NodeFactory, 
    RelationshipFactory, 
    AgentStatus,
    UserRole,
    IntegrationPlatform,
    IntegrationStatus,
    WebhookStatus
)
from app.agents.neo4j_agent_manager import Neo4jAgentManager
from app.workflows.neo4j_checkpointer import Neo4jCheckpointSaver

import logging

logger = logging.getLogger(__name__)


class TestNeo4jBasics:
    """Test basic Neo4j connectivity and setup"""
    
    @pytest.mark.asyncio
    async def test_neo4j_connectivity(self):
        """Test that Neo4j is accessible and responding"""
        connected = await neo4j_manager.verify_connectivity()
        assert connected is True, "Neo4j should be accessible"
    
    @pytest.mark.asyncio
    async def test_session_creation(self):
        """Test that sessions can be created and closed properly"""
        session = neo4j_manager.get_session()
        assert session is not None, "Session should be created"
        
        # Test basic query
        result = await session.run("RETURN 1 as test")
        record = await result.single()
        assert record["test"] == 1, "Basic query should work"
        
        await session.close()
    
    @pytest.mark.asyncio
    async def test_constraints_and_indexes(self):
        """Test that constraints and indexes are properly created"""
        async with get_neo4j_session() as session:
            # Test unique constraints
            agent_id = str(uuid.uuid4())
            
            # Create first agent
            await session.run("""
                CREATE (a:Agent {id: $id, name: 'Test Agent'})
            """, id=agent_id)
            
            # Try to create duplicate - should fail
            with pytest.raises(Exception):
                await session.run("""
                    CREATE (a:Agent {id: $id, name: 'Test Agent 2'})
                """, id=agent_id)


class TestNeo4jSchemas:
    """Test Neo4j schema creation and validation"""
    
    @pytest.mark.asyncio
    async def test_agent_node_creation(self):
        """Test Agent node creation with all properties"""
        agent_data = NodeFactory.create_agent_node(
            id=str(uuid.uuid4()),
            erp_agent_id="ERP001",
            erp_type="erpnext",
            name="Test Agent",
            group_names=["front_desk", "housekeeping"],
            permissions=["read", "write"],
            status=AgentStatus.READY
        )
        
        async with get_neo4j_session() as session:
            result = await session.run("""
                CREATE (a:Agent $properties)
                RETURN a
            """, properties=agent_data["properties"])
            
            record = await result.single()
            assert record is not None, "Agent should be created"
            
            agent_node = record["a"]
            assert agent_node["name"] == "Test Agent"
            assert agent_node["status"] == AgentStatus.READY.value
    
    @pytest.mark.asyncio
    async def test_user_node_creation(self):
        """Test User node creation"""
        user_data = NodeFactory.create_user_node(
            id=str(uuid.uuid4()),
            user_id="USER001",
            username="testuser",
            role=UserRole.USER,
            is_active=True
        )
        
        async with get_neo4j_session() as session:
            result = await session.run("""
                CREATE (u:User $properties)
                RETURN u
            """, properties=user_data["properties"])
            
            record = await result.single()
            assert record is not None, "User should be created"
            
            user_node = record["u"]
            assert user_node["user_id"] == "USER001"
            assert user_node["role"] == UserRole.USER.value
    
    @pytest.mark.asyncio
    async def test_chat_node_creation(self):
        """Test Chat node creation"""
        chat_data = NodeFactory.create_chat_node(
            id=str(uuid.uuid4()),
            user_id="USER001",
            question="What time is check-out?",
            answer="Check-out is at 11:00 AM",
            session_id="session123"
        )
        
        async with get_neo4j_session() as session:
            result = await session.run("""
                CREATE (c:Chat $properties)
                RETURN c
            """, properties=chat_data["properties"])
            
            record = await result.single()
            assert record is not None, "Chat should be created"
            
            chat_node = record["c"]
            assert chat_node["question"] == "What time is check-out?"
            assert chat_node["session_id"] == "session123"


class TestNeo4jAgentManager:
    """Test Neo4j-based agent management"""
    
    @pytest.fixture
    async def agent_manager(self):
        """Fixture for agent manager"""
        return Neo4jAgentManager()
    
    @pytest.mark.asyncio
    async def test_create_agent(self, agent_manager):
        """Test agent creation with group memberships"""
        agent_id = await agent_manager.create_agent(
            erp_agent_id="TEST001",
            erp_type="erpnext",
            name="Test Agent",
            group_names=["front_desk", "reception"],
            permissions=["read_reservations", "write_reservations"],
            status=AgentStatus.READY
        )
        
        assert agent_id is not None, "Agent ID should be returned"
        assert len(agent_id) > 0, "Agent ID should be valid UUID"
    
    @pytest.mark.asyncio
    async def test_find_ready_agents(self, agent_manager):
        """Test finding ready agents by group"""
        # Create test agents
        await agent_manager.create_agent(
            erp_agent_id="READY001",
            erp_type="erpnext",
            name="Ready Agent 1",
            group_names=["front_desk"],
            permissions=["read"],
            status=AgentStatus.READY
        )
        
        await agent_manager.create_agent(
            erp_agent_id="BUSY001",
            erp_type="erpnext",
            name="Busy Agent 1",
            group_names=["front_desk"],
            permissions=["read"],
            status=AgentStatus.BUSY
        )
        
        ready_agents = await agent_manager.find_ready_agents("front_desk", limit=10)
        assert len(ready_agents) >= 1, "Should find at least one ready agent"
        
        # Check that all returned agents are ready
        for agent in ready_agents:
            assert agent["status"] == AgentStatus.READY.value, "All returned agents should be ready"
    
    @pytest.mark.asyncio
    async def test_update_agent_status(self, agent_manager):
        """Test updating agent status"""
        agent_id = await agent_manager.create_agent(
            erp_agent_id="STATUS001",
            erp_type="erpnext",
            name="Status Test Agent",
            group_names=["test"],
            permissions=["read"],
            status=AgentStatus.READY
        )
        
        # Update to busy
        success = await agent_manager.update_agent_status(
            erp_agent_id="STATUS001",
            status=AgentStatus.BUSY,
            current_task_id="TASK123"
        )
        
        assert success is True, "Status update should succeed"
        
        # Verify update
        status = await agent_manager.get_agent_status("STATUS001")
        assert status == AgentStatus.BUSY.value, "Status should be updated"
    
    @pytest.mark.asyncio
    async def test_group_management(self, agent_manager):
        """Test adding and removing agents from groups"""
        agent_id = await agent_manager.create_agent(
            erp_agent_id="GROUP001",
            erp_type="erpnext",
            name="Group Test Agent",
            group_names=["initial_group"],
            permissions=["read"],
            status=AgentStatus.READY
        )
        
        # Add to new group
        success = await agent_manager.add_agent_to_group("GROUP001", "new_group")
        assert success is True, "Should be added to new group"
        
        # Check group membership
        groups = await agent_manager.get_agent_groups("GROUP001")
        assert "new_group" in groups, "Should be member of new group"
        
        # Remove from group
        success = await agent_manager.remove_agent_from_group("GROUP001", "new_group")
        assert success is True, "Should be removed from group"
        
        # Verify removal
        groups = await agent_manager.get_agent_groups("GROUP001")
        assert "new_group" not in groups, "Should not be member of removed group"


class TestNeo4jCheckpointer:
    """Test Neo4j-based LangGraph checkpointer"""
    
    @pytest.fixture
    async def checkpointer(self):
        """Fixture for checkpointer"""
        return Neo4jCheckpointSaver()
    
    @pytest.mark.asyncio
    async def test_checkpointer_setup(self, checkpointer):
        """Test checkpointer initialization"""
        await checkpointer.setup()
        # Should not raise any exceptions
        assert True
    
    @pytest.mark.asyncio
    async def test_checkpoint_storage_and_retrieval(self, checkpointer):
        """Test storing and retrieving checkpoints"""
        config = {"thread_id": "test_thread_123"}
        checkpoint = {
            "id": "checkpoint_123",
            "step": 1,
            "data": {"test": "value", "timestamp": datetime.utcnow().isoformat()}
        }
        metadata = {"source": "test", "version": "1.0"}
        
        # Store checkpoint
        updated_config = await checkpointer.aput(config, checkpoint, metadata)
        
        # Retrieve checkpoint
        retrieved_checkpoint = await checkpointer.aget(updated_config)
        
        assert retrieved_checkpoint is not None, "Checkpoint should be retrieved"
        assert retrieved_checkpoint["id"] == checkpoint["id"], "Checkpoint ID should match"
        assert retrieved_checkpoint["step"] == checkpoint["step"], "Step should match"
        assert retrieved_checkpoint["data"]["test"] == "value", "Data should match"
    
    @pytest.mark.asyncio
    async def test_checkpoint_listing(self, checkpointer):
        """Test listing checkpoints for a thread"""
        thread_id = f"test_thread_{uuid.uuid4()}"
        
        # Create multiple checkpoints
        for i in range(3):
            config = {"thread_id": thread_id}
            checkpoint = {
                "id": f"checkpoint_{i}",
                "step": i,
                "data": {"iteration": i}
            }
            await checkpointer.aput(config, checkpoint)
        
        # List checkpoints
        checkpoints = []
        async for checkpoint_tuple in checkpointer.alist({"thread_id": thread_id}):
            checkpoints.append(checkpoint_tuple)
        
        assert len(checkpoints) >= 3, "Should find all created checkpoints"
        
        # Check ordering (should be in reverse step order)
        steps = [cp.step for cp in checkpoints]
        assert steps == sorted(steps, reverse=True), "Should be ordered by step descending"


class TestNeo4jPerformance:
    """Test Neo4j performance characteristics"""
    
    @pytest.mark.asyncio
    async def test_agent_query_performance(self):
        """Test performance of agent queries"""
        agent_manager = Neo4jAgentManager()
        
        # Create test data
        agent_ids = []
        for i in range(10):
            agent_id = await agent_manager.create_agent(
                erp_agent_id=f"PERF_TEST_{i:03d}",
                erp_type="erpnext",
                name=f"Performance Test Agent {i}",
                group_names=["performance_test"],
                permissions=["read"],
                status=AgentStatus.READY
            )
            agent_ids.append(agent_id)
        
        # Test query performance
        start_time = datetime.utcnow()
        ready_agents = await agent_manager.find_ready_agents("performance_test", limit=10)
        end_time = datetime.utcnow()
        
        query_time = (end_time - start_time).total_seconds()
        
        assert len(ready_agents) >= 10, "Should find all test agents"
        assert query_time < 2.0, f"Query should complete in under 2 seconds (took {query_time}s)"
    
    @pytest.mark.asyncio
    async def test_relationship_query_performance(self):
        """Test performance of relationship queries"""
        # Create complex relationship structure
        async with get_neo4j_session() as session:
            group_id = str(uuid.uuid4())
            
            # Create group
            await session.run("CREATE (g:Group {id: $id, name: 'Test Group'})", id=group_id)
            
            # Create multiple agents and connect them to group
            for i in range(20):
                agent_id = str(uuid.uuid4())
                await session.run("""
                    CREATE (a:Agent {id: $id, name: 'Agent ' + $i, status: 'ready'})
                    MERGE (g:Group {id: $group_id})
                    MERGE (a)-[:MEMBER_OF]->(g)
                """, id=agent_id, i=i, group_id=group_id)
            
            # Test query performance
            start_time = datetime.utcnow()
            result = await session.run("""
                MATCH (a:Agent)-[:MEMBER_OF]->(g:Group {id: $group_id})
                RETURN count(a) as agent_count
            """, group_id=group_id)
            
            record = await result.single()
            end_time = datetime.utcnow()
            
            query_time = (end_time - start_time).total_seconds()
            
            assert record["agent_count"] >= 20, "Should find all agents in group"
            assert query_time < 1.0, f"Relationship query should be fast (took {query_time}s)"


class TestNeo4jDataIntegrity:
    """Test data integrity and consistency"""
    
    @pytest.mark.asyncio
    async def test_relationship_integrity(self):
        """Test that relationships maintain data integrity"""
        user_id = str(uuid.uuid4())
        agent_id = str(uuid.uuid4())
        chat_id = str(uuid.uuid4())
        
        async with get_neo4j_session() as session:
            # Create entities
            await session.run("CREATE (u:User {id: $id, user_id: 'USER123'})", id=user_id)
            await session.run("CREATE (a:Agent {id: $id, name: 'Test Agent'})", id=agent_id)
            await session.run("CREATE (c:Chat {id: $id, question: 'Test question'})", id=chat_id)
            
            # Create relationships
            await session.run("""
                MATCH (u:User {id: $user_id}), (c:Chat {id: $chat_id})
                MERGE (u)-[:PARTICIPATES_IN]->(c)
            """, user_id=user_id, chat_id=chat_id)
            
            await session.run("""
                MATCH (a:Agent {id: $agent_id}), (c:Chat {id: $chat_id})
                MERGE (a)-[:OWNS_CHAT]->(c)
            """, agent_id=agent_id, chat_id=chat_id)
            
            # Verify relationships exist
            result = await session.run("""
                MATCH (u:User {id: $user_id})-[:PARTICIPATES_IN]->(c:Chat {id: $chat_id})
                RETURN count(*) as count
            """, user_id=user_id, chat_id=chat_id)
            
            record = await result.single()
            assert record["count"] > 0, "User-Chat relationship should exist"
            
            result = await session.run("""
                MATCH (a:Agent {id: $agent_id})-[:OWNS_CHAT]->(c:Chat {id: $chat_id})
                RETURN count(*) as count
            """, agent_id=agent_id, chat_id=chat_id)
            
            record = await result.single()
            assert record["count"] > 0, "Agent-Chat relationship should exist"
    
    @pytest.mark.asyncio
    async def test_unique_constraint_enforcement(self):
        """Test that unique constraints are properly enforced"""
        agent_id = str(uuid.uuid4())
        erp_agent_id = "UNIQUE_TEST_001"
        
        async with get_neo4j_session() as session:
            # Create first agent
            await session.run("""
                CREATE (a:Agent {id: $id, erp_agent_id: $erp_agent_id, name: 'Agent 1'})
            """, id=agent_id, erp_agent_id=erp_agent_id)
            
            # Try to create second agent with same erp_agent_id
            with pytest.raises(Exception):
                await session.run("""
                    CREATE (a:Agent {id: $id2, erp_agent_id: $erp_agent_id, name: 'Agent 2'})
                """, id2=str(uuid.uuid4()), erp_agent_id=erp_agent_id)


# Test execution utilities
async def run_qa_tests():
    """Run all QA tests"""
    import pytest
    
    # Configure pytest
    pytest_args = [
        "tests/test_neo4j_migration.py",
        "-v",
        "--tb=short",
        "--asyncio-mode=auto"
    ]
    
    # Run tests
    exit_code = pytest.main(pytest_args)
    return exit_code


if __name__ == "__main__":
    print("Running Neo4j Migration QA Tests...")
    exit_code = asyncio.run(run_qa_tests())
    print(f"Tests completed with exit code: {exit_code}")