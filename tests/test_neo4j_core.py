# tests/test_neo4j_core.py
"""
Tests for Neo4j core functionality.
"""

import pytest
import asyncio
import uuid
from datetime import datetime
from unittest.mock import Mock, patch

# Mock problematic imports
import sys
sys.modules['langgraph'] = Mock()
sys.modules['langchain_core'] = Mock()

from app.core.neo4j_db import neo4j_manager, get_neo4j_session
from app.core.neo4j_schemas import NodeFactory, AgentStatus


class TestNeo4jCore:
    """Test core Neo4j functionality"""
    
    @pytest.mark.asyncio
    async def test_neo4j_manager_initialization(self):
        """Test that Neo4j manager initializes correctly"""
        # Test singleton pattern
        manager1 = neo4j_manager
        manager2 = neo4j_manager
        assert manager1 is manager2, "Should be singleton"
    
    @pytest.mark.asyncio
    async def test_session_creation(self):
        """Test session creation without requiring actual Neo4j"""
        # Mock the driver to avoid requiring Neo4j
        with patch.object(neo4j_manager, '_driver', None):
            with patch('neo4j.AsyncGraphDatabase.driver') as mock_driver:
                mock_session = Mock()
                mock_driver.return_value.session.return_value = mock_session
                
                session = neo4j_manager.get_session()
                assert session is not None, "Session should be created"
    
    @pytest.mark.asyncio
    async def test_agent_node_factory(self):
        """Test agent node creation"""
        agent_data = NodeFactory.create_agent_node(
            id=str(uuid.uuid4()),
            erp_agent_id="TEST_001",
            erp_type="erpnext",
            name="Test Agent",
            group_names=["test_group"],
            permissions=["read"],
            status=AgentStatus.READY
        )
        
        assert agent_data["labels"] == ["Agent"], "Should have Agent label"
        assert agent_data["properties"]["erp_agent_id"] == "TEST_001", "Should preserve ERP ID"
        assert agent_data["properties"]["status"] == AgentStatus.READY.value, "Should serialize status"
    
    @pytest.mark.asyncio
    async def test_user_node_factory(self):
        """Test user node creation"""
        user_data = NodeFactory.create_user_node(
            id=str(uuid.uuid4()),
            user_id="USER_001",
            username="testuser",
            role="user",
            is_active=True
        )
        
        assert user_data["labels"] == ["User"], "Should have User label"
        assert user_data["properties"]["user_id"] == "USER_001", "Should preserve user ID"
        assert user_data["properties"]["is_active"] is True, "Should preserve boolean fields"
    
    @pytest.mark.asyncio
    async def test_chat_node_factory(self):
        """Test chat node creation"""
        chat_data = NodeFactory.create_chat_node(
            id=str(uuid.uuid4()),
            user_id="USER_001",
            question="What time is checkout?",
            answer="11:00 AM",
            session_id="session123"
        )
        
        assert chat_data["labels"] == ["Chat"], "Should have Chat label"
        assert chat_data["properties"]["question"] == "What time is checkout?", "Should preserve question"
        assert chat_data["properties"]["answer"] == "11:00 AM", "Should preserve answer"
    
    @pytest.mark.asyncio
    async def test_json_field_parsing(self):
        """Test JSON field parsing utilities"""
        from app.core.neo4j_schemas import parse_json_field
        
        # Test valid JSON
        json_str = '["group1", "group2"]'
        result = parse_json_field(json_str)
        assert result == ["group1", "group2"], "Should parse JSON correctly"
        
        # Test None
        result = parse_json_field(None)
        assert result is None, "Should handle None"
        
        # Test empty string
        result = parse_json_field("")
        assert result is None, "Should handle empty string"
    
    @pytest.mark.asyncio
    async def test_datetime_field_parsing(self):
        """Test datetime field parsing utilities"""
        from app.core.neo4j_schemas import format_datetime_field
        
        # Test valid datetime
        dt_str = "2026-01-16T12:00:00"
        result = format_datetime_field(dt_str)
        assert result is not None, "Should parse valid datetime"
        
        # Test None
        result = format_datetime_field(None)
        assert result is None, "Should handle None"