# tests/test_agent_management.py
"""
Tests for agent management functionality.
"""

import pytest
import asyncio
import uuid
from unittest.mock import Mock, patch, AsyncMock

# Mock problematic imports
import sys
# PostgreSQL SQLAlchemy modules removed - using Neo4j exclusively
# sys.modules['sqlalchemy'] = Mock()
# sys.modules['sqlalchemy.ext.asyncio'] = Mock()

from app.agents.neo4j_agent_manager import Neo4jAgentManager
from app.core.neo4j_schemas import AgentStatus


class TestAgentManagement:
    """Test agent management functionality"""
    
    @pytest.fixture
    async def mock_manager(self):
        """Create a mock agent manager for testing"""
        with patch('app.agents.neo4j_agent_manager.neo4j_manager') as mock_neo4j:
            mock_neo4j.get_session.return_value = Mock()
            manager = Neo4jAgentManager()
            return manager
    
    @pytest.mark.asyncio
    async def test_create_agent_success(self, mock_manager):
        """Test successful agent creation"""
        # Mock successful database operations
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        
        # Mock session run to return success
        mock_session.run.return_value = AsyncMock()
        mock_session.run.return_value.single = AsyncMock(return_value={"id": "test-id"})
        
        result = await mock_manager.create_agent(
            erp_agent_id="TEST_001",
            erp_type="erpnext",
            name="Test Agent",
            group_names=["front_desk"],
            permissions=["read"],
            status=AgentStatus.READY
        )
        
        assert result == "test-id", "Should return agent ID"
        mock_session.run.assert_called()
    
    @pytest.mark.asyncio
    async def test_create_agent_failure(self, mock_manager):
        """Test agent creation failure"""
        # Mock database failure
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        mock_session.run.side_effect = Exception("Database error")
        
        with pytest.raises(Exception):
            await mock_manager.create_agent(
                erp_agent_id="TEST_001",
                erp_type="erpnext",
                name="Test Agent",
                group_names=["front_desk"],
                permissions=["read"]
            )
    
    @pytest.mark.asyncio
    async def test_find_ready_agents(self, mock_manager):
        """Test finding ready agents"""
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        
        # Mock query results
        mock_result = AsyncMock()
        mock_result.__aiter__ = AsyncMock(return_value=iter([
            {"id": "agent1", "name": "Agent 1", "status": "ready"},
            {"id": "agent2", "name": "Agent 2", "status": "ready"}
        ]))
        mock_session.run.return_value = mock_result
        
        agents = await mock_manager.find_ready_agents("front_desk", limit=10)
        
        assert len(agents) == 2, "Should find 2 agents"
        assert agents[0]["name"] == "Agent 1", "Should preserve agent data"
        assert agents[0]["status"] == "ready", "Should filter by ready status"
    
    @pytest.mark.asyncio
    async def test_update_agent_status(self, mock_manager):
        """Test agent status update"""
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        
        # Mock successful update
        mock_session.run.return_value = AsyncMock()
        mock_session.run.return_value.single = AsyncMock(return_value={"id": "agent-id"})
        
        result = await mock_manager.update_agent_status(
            erp_agent_id="TEST_001",
            status=AgentStatus.BUSY,
            current_task_id="task-123"
        )
        
        assert result is True, "Should return True for successful update"
        mock_session.run.assert_called()
    
    @pytest.mark.asyncio
    async def test_get_agent_status(self, mock_manager):
        """Test getting agent status"""
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        
        # Mock status query result
        mock_session.run.return_value = AsyncMock()
        mock_session.run.return_value.single = AsyncMock(return_value={"status": "busy"})
        
        status = await mock_manager.get_agent_status("TEST_001")
        
        assert status == "busy", "Should return agent status"
    
    @pytest.mark.asyncio
    async def test_add_agent_to_group(self, mock_manager):
        """Test adding agent to group"""
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        
        # Mock successful group addition
        mock_session.run.return_value = AsyncMock()
        mock_session.run.return_value.single = AsyncMock(return_value={"id": "agent-id"})
        
        result = await mock_manager.add_agent_to_group("TEST_001", "new_group")
        
        assert result is True, "Should return True for successful addition"
    
    @pytest.mark.asyncio
    async def test_remove_agent_from_group(self, mock_manager):
        """Test removing agent from group"""
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        
        # Mock successful removal
        mock_session.run.return_value = AsyncMock()
        mock_session.run.return_value.single = AsyncMock(return_value={"deleted_count": 1})
        
        result = await mock_manager.remove_agent_from_group("TEST_001", "old_group")
        
        assert result is True, "Should return True for successful removal"
    
    @pytest.mark.asyncio
    async def test_get_agent_groups(self, mock_manager):
        """Test getting agent groups"""
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        
        # Mock group query results
        mock_result = AsyncMock()
        mock_result.__aiter__ = AsyncMock(return_value=iter([
            {"group_name": "front_desk"},
            {"group_name": "housekeeping"}
        ]))
        mock_session.run.return_value = mock_result
        
        groups = await mock_manager.get_agent_groups("TEST_001")
        
        assert len(groups) == 2, "Should return 2 groups"
        assert "front_desk" in groups, "Should include front_desk group"
        assert "housekeeping" in groups, "Should include housekeeping group"
    
    @pytest.mark.asyncio
    async def test_get_agents_in_group(self, mock_manager):
        """Test getting agents in group"""
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        
        # Mock agents query results
        mock_result = AsyncMock()
        mock_result.__aiter__ = AsyncMock(return_value=iter([
            {"id": "agent1", "name": "Agent 1", "status": "ready"},
            {"id": "agent2", "name": "Agent 2", "status": "ready"}
        ]))
        mock_session.run.return_value = mock_result
        
        agents = await mock_manager.get_agents_in_group("front_desk")
        
        assert len(agents) == 2, "Should find 2 agents"
        assert agents[0]["name"] == "Agent 1", "Should preserve agent data"
    
    @pytest.mark.asyncio
    async def test_get_agent_by_erp_id(self, mock_manager):
        """Test getting agent by ERP ID"""
        mock_session = AsyncMock()
        mock_manager.neo4j_manager.get_session.return_value = mock_session
        
        # Mock agent query result
        mock_session.run.return_value = AsyncMock()
        mock_session.run.return_value.single = AsyncMock(return_value={
            "id": "agent-id",
            "erp_agent_id": "TEST_001",
            "name": "Test Agent",
            "status": "ready",
            "groups": ["front_desk", "reception"]
        })
        
        agent = await mock_manager.get_agent_by_erp_id("TEST_001")
        
        assert agent is not None, "Should find agent"
        assert agent["erp_agent_id"] == "TEST_001", "Should match ERP ID"
        assert agent["name"] == "Test Agent", "Should preserve agent data"
        assert "front_desk" in agent["groups"], "Should include group memberships"