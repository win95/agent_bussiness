# tests/conftest.py
"""
Comprehensive Pytest configuration and fixtures for Hotel AI testing.
Provides FastAPI test client, Neo4j mocking, LangGraph workflow mocking,
and sample template loading for dynamic API testing.
"""

import pytest
import asyncio
import os
import sys
import uuid
from datetime import datetime, date
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any, List

# Add app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ai-pms-app'))

# Mock external dependencies for testing
os.environ['NEO4J_URI'] = 'bolt://localhost:7687'
os.environ['NEO4J_USERNAME'] = 'neo4j'
os.environ['NEO4J_PASSWORD'] = 'test_password'
os.environ['GRAPHITI_DATABASE'] = 'neo4j'
os.environ['DEBUG'] = 'true'
os.environ['LANGCHAIN_TRACING_V2'] = 'false'

# Mock problematic imports before any app imports
sys.modules['langgraph'] = Mock()
sys.modules['langgraph.graph'] = Mock()
sys.modules['langchain_core'] = Mock()
sys.modules['langchain_ollama'] = Mock()
sys.modules['langchain_openai'] = Mock()
sys.modules['langsmith'] = Mock()


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# =============================================================================
# FASTAPI TEST CLIENT FIXTURES
# =============================================================================

@pytest.fixture
def test_client():
    """
    Create FastAPI test client with mocked dependencies.
    Provides isolated testing of API endpoints without external dependencies.
    """
    # Import here to avoid circular imports
    try:
        from fastapi.testclient import TestClient
    except ImportError:
        pytest.skip("FastAPI TestClient not available")
    
    # Mock all external dependencies before app import
    with patch.multiple('main',
        neo4j_checkpointer=AsyncMock(),
        tool_registry=Mock(),
        TemplateLoader=Mock(),
        event_bus=AsyncMock(),
        redis_manager=AsyncMock(),
        integration_routes=Mock(),
        neo4j_agent_manager=AsyncMock()
    ):
        with patch('main.init_neo4j_constraints', return_value=None):
            try:
                from main import app
                
                # Mock startup events
                app.state.startup_completed = True
                
                with TestClient(app) as client:
                    yield client
            except ImportError:
                pytest.skip("FastAPI app not available")


# =============================================================================
# NEO4J MOCKING FIXTURES
# =============================================================================

@pytest.fixture
def mock_neo4j_session():
    """
    Comprehensive Neo4j session mocking for testing.
    Provides realistic query result simulation and transaction handling.
    """
    mock_session = AsyncMock()
    
    # Mock query results for common operations
    def mock_query_side_effect(query, **kwargs):
        if "MATCH (a:Agent)" in query:
            mock_result = Mock()
            mock_result.single.return_value = {
                'id': 'agent_001',
                'name': 'Test Agent',
                'status': 'ready',
                'capabilities': ['create_reservation', 'assign_room']
            }
            return mock_result
        elif "MATCH (w:Workflow)" in query:
            mock_result = Mock()
            mock_result.single.return_value = {
                'thread_id': 'test_thread_123',
                'status': 'completed',
                'created_at': datetime.now()
            }
            return mock_result
        else:
            mock_result = Mock()
            mock_result.single.return_value = None
            return mock_result
    
    mock_session.run.side_effect = mock_query_side_effect
    
    # Mock transaction handling
    mock_transaction = AsyncMock()
    mock_session.begin_transaction.return_value = mock_transaction
    mock_session.__aenter__.return_value = mock_session
    mock_session.__aexit__.return_value = None
    
    # Mock constraint creation
    mock_session.run.return_value = Mock()
    
    return mock_session


@pytest.fixture
def mock_neo4j_driver():
    """Mock Neo4j driver with session management"""
    mock_driver = AsyncMock()
    mock_session = AsyncMock()
    mock_driver.session.return_value = mock_session
    
    # Mock session operations
    mock_session.run.return_value = Mock()
    mock_session.close.return_value = None
    mock_session.__aenter__.return_value = mock_session
    mock_session.__aexit__.return_value = None
    
    return mock_driver


# =============================================================================
# LANGGRAPH WORKFLOW MOCKING FIXTURES
# =============================================================================

@pytest.fixture
def mock_dynamic_app():
    """
    Mock LangGraph dynamic_app compilation and execution.
    Provides realistic workflow state transitions and node execution.
    """
    mock_app = AsyncMock()
    
    # Default state for testing
    default_state = {
        'thread_id': 'test_thread_123',
        'workflow_status': 'completed',
        'assigned_agent_name': 'Test Agent',
        'assigned_agent_id': 'agent_001',
        'result_message': 'Test workflow completed successfully',
        'messages': [
            'Request received from client: Test request',
            'Initial analysis completed',
            'Task executed successfully',
            'Flow analysis completed'
        ],
        'request_text': 'Test request for booking',
        'request_source': 'client',
        'guest_language': 'vi',
        'validation_status': 'valid',
        'flow_decision': 'stop',
        'updated_at': datetime.now().isoformat()
    }
    
    # Mock state retrieval
    mock_state = Mock()
    mock_state.value = default_state
    mock_app.get_state = Mock(return_value=mock_state)
    
    # Mock async streaming - simulate node execution
    async def mock_astream(state, config):
        # Simulate workflow node execution
        execution_steps = [
            {'initial_analyze': {'status': 'completed'}},
            {'validate': {'validation_status': 'valid'}},
            {'execute_task': {'task_result': 'success'}},
            {'analyze_flow': {'flow_decision': 'stop'}}
        ]
        for step in execution_steps:
            yield step
    
    mock_app.astream.side_effect = mock_astream
    
    # Mock state updates
    mock_app.update_state.return_value = None
    
    return mock_app


@pytest.fixture
def mock_workflow_graph():
    """Mock LangGraph StateGraph compilation"""
    mock_graph = Mock()
    mock_compiled_app = AsyncMock()
    
    # Mock graph compilation
    mock_graph.compile.return_value = mock_compiled_app
    
    # Mock node addition
    mock_graph.add_node.return_value = None
    mock_graph.add_edge.return_value = None
    mock_graph.add_conditional_edges.return_value = None
    
    return mock_graph, mock_compiled_app


# =============================================================================
# SAMPLE WORKFLOW TEMPLATES FIXTURES
# =============================================================================

@pytest.fixture
def sample_templates():
    """
    Load and provide sample workflow templates for testing.
    Includes tasks, prompts, and message templates in Vietnamese and English.
    """
    return {
        'workflow_tasks': {
            'tasks': [
                {
                    'task_id': 'create_reservation',
                    'name': {
                        'vi': 'Tạo đặt phòng mới',
                        'en': 'Create New Reservation'
                    },
                    'description': {
                        'vi': 'Tạo đặt phòng mới trong hệ thống ERP từ yêu cầu của khách.',
                        'en': 'Create a new reservation in the ERP system from guest request.'
                    },
                    'required_group': 'front_desk',
                    'required_permissions': ['create_reservation'],
                    'auto_assign_agent': True,
                    'action': 'create_reservation',
                    'chain_next': ['assign_room']
                },
                {
                    'task_id': 'assign_room',
                    'name': {
                        'vi': 'Phân công phòng cụ thể',
                        'en': 'Assign Specific Room'
                    },
                    'description': {
                        'vi': 'Tìm và phân công phòng trống cho đặt phòng hiện có.',
                        'en': 'Find and assign an available room to an existing reservation.'
                    },
                    'required_group': 'front_desk',
                    'required_permissions': ['assign_room'],
                    'auto_assign_agent': True,
                    'action': 'assign_room',
                    'chain_next': ['send_confirmation']
                },
                {
                    'task_id': 'general_inquiry',
                    'name': {
                        'vi': 'Hỏi đáp chung',
                        'en': 'General Inquiry'
                    },
                    'description': {
                        'vi': 'Trả lời câu hỏi chung về khách sạn, dịch vụ hoặc tiện ích.',
                        'en': 'Answer general questions about the hotel, services, or amenities.'
                    },
                    'required_group': 'any',
                    'required_permissions': [],
                    'auto_assign_agent': False,
                    'action': 'send_general_response',
                    'chain_next': []
                }
            ]
        },
        'prompts': {
            'request_analysis': {
                'system': 'You are a hotel AI assistant. Analyze the request and determine the appropriate actions.',
                'user': 'Analyze this hotel request: {request_text}\nGuest language: {guest_language}'
            },
            'task_execution': {
                'system': 'Execute the assigned hotel task with proper validation and error handling.',
                'user': 'Task: {task_name}\nParameters: {action_params}'
            }
        },
        'messages': {
            'vi': {
                'booking_confirmation': 'Đặt phòng của bạn đã được xác nhận.',
                'checkin_success': 'Quý khách đã nhận phòng thành công.',
                'general_greeting': 'Chào mừng đến với khách sạn của chúng tôi!',
                'error_occurred': 'Đã xảy ra lỗi, vui lòng thử lại.'
            },
            'en': {
                'booking_confirmation': 'Your booking has been confirmed.',
                'checkin_success': 'You have successfully checked in.',
                'general_greeting': 'Welcome to our hotel!',
                'error_occurred': 'An error occurred, please try again.'
            }
        }
    }


@pytest.fixture
def mock_template_loader(sample_templates):
    """Mock TemplateLoader with sample templates"""
    mock_loader = Mock()
    mock_loader.load_all.return_value = None
    mock_loader.get_tasks.return_value = sample_templates['workflow_tasks']
    mock_loader.get_prompts.return_value = sample_templates['prompts']
    mock_loader.get_messages.return_value = sample_templates['messages']
    return mock_loader


# =============================================================================
# AGENT AND TOOL MOCKING FIXTURES
# =============================================================================

@pytest.fixture
def mock_agents():
    """Sample agents for testing"""
    return [
        {
            'id': 'agent_001',
            'name': 'Front Desk Agent',
            'status': 'ready',
            'group': 'front_desk',
            'capabilities': ['create_reservation', 'assign_room', 'checkin_reservation'],
            'erp_agent_id': 'ERP_FD_001'
        },
        {
            'id': 'agent_002', 
            'name': 'Guest Services Agent',
            'status': 'ready',
            'group': 'guest_services',
            'capabilities': ['general_inquiry', 'send_notification'],
            'erp_agent_id': 'ERP_GS_002'
        }
    ]


@pytest.fixture
def mock_agent_manager(mock_agents):
    """Mock agent manager for testing"""
    mock_manager = AsyncMock()
    
    # Mock agent assignment
    async def mock_assign_agent(task_name, group=None, capabilities=None):
        for agent in mock_agents:
            if agent['status'] == 'ready':
                if not group or agent['group'] == group:
                    return agent
        return None
    
    mock_manager.assign_agent_for_task.side_effect = mock_assign_agent
    
    # Mock agent status updates
    mock_manager.set_agent_status.return_value = True
    
    # Mock agent finding
    mock_manager.find_ready_agents.return_value = [a for a in mock_agents if a['status'] == 'ready']
    
    return mock_manager


@pytest.fixture
def mock_tool_registry():
    """Mock tool registry for testing"""
    mock_registry = AsyncMock()
    
    # Mock business tools
    mock_reservation_tool = AsyncMock()
    mock_reservation_tool.search_available_rooms.return_value = {
        'success': True,
        'available_rooms': [
            {
                'room_id': 'room_001',
                'room_type': 'deluxe',
                'price_per_night': 150.00,
                'available': True
            }
        ]
    }
    
    mock_reservation_tool.create_complete_booking.return_value = {
        'success': True,
        'booking_id': 'booking_123',
        'confirmation_number': 'CONF123456',
        'total_amount': 300.00
    }
    
    # Mock tool retrieval
    async def mock_get_tool(tool_name):
        tools = {
            'reservation_tool': mock_reservation_tool,
            'room_tool': AsyncMock(),
            'client_tool': AsyncMock(),
            'notification_tool': AsyncMock()
        }
        return tools.get(tool_name)
    
    mock_registry.get.side_effect = mock_get_tool
    
    return mock_registry


# =============================================================================
# LEGACY FIXTURES (maintained for backward compatibility)
# =============================================================================

@pytest.fixture
async def neo4j_session():
    """Legacy fixture providing a Neo4j session for testing"""
    try:
        from app.core.neo4j_db import neo4j_manager
        session = neo4j_manager.get_session()
        yield session
        await session.close()
    except Exception:
        # Skip Neo4j tests if not available
        pytest.skip("Neo4j not available for testing")


@pytest.fixture
def mock_agent_manager_legacy():
    """Legacy mock agent manager for testing"""
    try:
        from app.agents.neo4j_agent_manager import Neo4jAgentManager
        return Mock(spec=Neo4jAgentManager)
    except ImportError:
        return Mock()


@pytest.fixture
def mock_checkpointer():
    """Legacy mock checkpointer for testing"""
    try:
        from app.workflows.neo4j_checkpointer import Neo4jCheckpointSaver
        return Mock(spec=Neo4jCheckpointSaver)
    except ImportError:
        return Mock()


# =============================================================================
# UTILITY FIXTURES
# =============================================================================

@pytest.fixture
def sample_thread_id():
    """Generate consistent thread ID for testing"""
    return "test_thread_" + str(uuid.uuid4())[:8]


@pytest.fixture
def sample_booking_data():
    """Sample booking data for testing"""
    return {
        'guest_name': 'John Doe',
        'guest_email': 'john.doe@example.com',
        'checkin_date': '2026-02-01',
        'checkout_date': '2026-02-03',
        'number_of_guests': 2,
        'room_type': 'deluxe',
        'total_amount': 300.00
    }