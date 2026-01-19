# tests/conftest.py
"""
Pytest configuration and fixtures for Hotel AI testing.
"""

import pytest
import asyncio
import os
import sys
from unittest.mock import Mock, AsyncMock

# Add app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'hotel-ai-app'))

# Mock external dependencies for testing
os.environ['NEO4J_URI'] = 'bolt://localhost:7687'
os.environ['NEO4J_USERNAME'] = 'neo4j'
os.environ['NEO4J_PASSWORD'] = 'your_strong_password'
os.environ['GRAPHITI_DATABASE'] = 'neo4j'

# Mock problematic imports
sys.modules['langgraph'] = Mock()
sys.modules['langgraph.graph'] = Mock()
sys.modules['langchain_core'] = Mock()

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
async def neo4j_session():
    """Fixture providing a Neo4j session for testing"""
    try:
        from app.core.neo4j_db import neo4j_manager
        session = neo4j_manager.get_session()
        yield session
        await session.close()
    except Exception:
        # Skip Neo4j tests if not available
        pytest.skip("Neo4j not available for testing")

@pytest.fixture
def mock_agent_manager():
    """Mock agent manager for testing"""
    from app.agents.neo4j_agent_manager import Neo4jAgentManager
    return Mock(spec=Neo4jAgentManager)

@pytest.fixture
def mock_checkpointer():
    """Mock checkpointer for testing"""
    from app.workflows.neo4j_checkpointer import Neo4jCheckpointSaver
    return Mock(spec=Neo4jCheckpointSaver)