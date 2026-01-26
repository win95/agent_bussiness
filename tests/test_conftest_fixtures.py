# tests/test_conftest_fixtures.py
"""
Test suite to validate the enhanced conftest.py fixtures work correctly.
"""

import pytest


class TestConftestFixtures:
    """Test all the new fixtures in conftest.py"""

    def test_sample_thread_id_fixture(self, sample_thread_id):
        """Test sample_thread_id fixture generates correct format"""
        assert sample_thread_id.startswith("test_thread_")
        assert len(sample_thread_id) == 20  # "test_thread_" + 8 chars + underscore

    def test_sample_booking_data_fixture(self, sample_booking_data):
        """Test sample_booking_data fixture contains required fields"""
        required_fields = [
            'guest_name', 'guest_email', 'checkin_date', 
            'checkout_date', 'number_of_guests', 'room_type', 'total_amount'
        ]
        
        for field in required_fields:
            assert field in sample_booking_data
        
        assert sample_booking_data['guest_name'] == 'John Doe'
        assert sample_booking_data['number_of_guests'] == 2
        assert sample_booking_data['total_amount'] == 300.00

    def test_sample_templates_fixture(self, sample_templates):
        """Test sample_templates fixture contains valid structure"""
        assert 'workflow_tasks' in sample_templates
        assert 'prompts' in sample_templates
        assert 'messages' in sample_templates
        
        # Check workflow tasks
        tasks = sample_templates['workflow_tasks']['tasks']
        assert len(tasks) > 0
        
        task_ids = [task['task_id'] for task in tasks]
        assert 'create_reservation' in task_ids
        assert 'general_inquiry' in task_ids
        
        # Check messages have both languages
        messages = sample_templates['messages']
        assert 'vi' in messages
        assert 'en' in messages

    def test_mock_neo4j_session_fixture(self, mock_neo4j_session):
        """Test mock_neo4j_session fixture provides proper mocking"""
        assert mock_neo4j_session is not None
        assert hasattr(mock_neo4j_session, 'run')
        assert hasattr(mock_neo4j_session, 'begin_transaction')

    def test_mock_dynamic_app_fixture(self, mock_dynamic_app):
        """Test mock_dynamic_app fixture provides proper workflow mocking"""
        assert mock_dynamic_app is not None
        assert hasattr(mock_dynamic_app, 'get_state')
        assert hasattr(mock_dynamic_app, 'astream')
        assert hasattr(mock_dynamic_app, 'update_state')
        
        # Test get_state returns proper structure
        mock_state = mock_dynamic_app.get_state({'configurable': {'thread_id': 'test'}})
        assert hasattr(mock_state, 'value')
        
        state_value = mock_state.value
        assert 'thread_id' in state_value
        assert 'workflow_status' in state_value
        assert 'messages' in state_value

    def test_mock_agents_fixture(self, mock_agents):
        """Test mock_agents fixture provides realistic agent data"""
        assert len(mock_agents) == 2
        
        front_desk_agent = next(agent for agent in mock_agents if agent['group'] == 'front_desk')
        assert front_desk_agent['name'] == 'Front Desk Agent'
        assert 'create_reservation' in front_desk_agent['capabilities']
        
        guest_services_agent = next(agent for agent in mock_agents if agent['group'] == 'guest_services')
        assert guest_services_agent['name'] == 'Guest Services Agent'
        assert 'general_inquiry' in guest_services_agent['capabilities']

    def test_mock_agent_manager_fixture(self, mock_agent_manager):
        """Test mock_agent_manager fixture provides proper agent management"""
        assert mock_agent_manager is not None
        assert hasattr(mock_agent_manager, 'assign_agent_for_task')
        assert hasattr(mock_agent_manager, 'set_agent_status')
        assert hasattr(mock_agent_manager, 'find_ready_agents')

    def test_mock_tool_registry_fixture(self, mock_tool_registry):
        """Test mock_tool_registry fixture provides proper tool mocking"""
        assert mock_tool_registry is not None
        assert hasattr(mock_tool_registry, 'get')

    def test_mock_template_loader_fixture(self, mock_template_loader):
        """Test mock_template_loader fixture provides proper template loading"""
        assert mock_template_loader is not None
        assert hasattr(mock_template_loader, 'load_all')
        assert hasattr(mock_template_loader, 'get_tasks')
        assert hasattr(mock_template_loader, 'get_prompts')
        assert hasattr(mock_template_loader, 'get_messages')

    def test_mock_workflow_graph_fixture(self, mock_workflow_graph):
        """Test mock_workflow_graph fixture provides proper graph mocking"""
        mock_graph, mock_compiled_app = mock_workflow_graph
        
        assert mock_graph is not None
        assert mock_compiled_app is not None
        
        # Test graph methods
        assert hasattr(mock_graph, 'compile')
        assert hasattr(mock_graph, 'add_node')
        assert hasattr(mock_graph, 'add_edge')
        assert hasattr(mock_graph, 'add_conditional_edges')

    def test_mock_neo4j_driver_fixture(self, mock_neo4j_driver):
        """Test mock_neo4j_driver fixture provides proper driver mocking"""
        assert mock_neo4j_driver is not None
        assert hasattr(mock_neo4j_driver, 'session')
        
        # Test session creation
        session = mock_neo4j_driver.session()
        assert session is not None


class TestAsyncFixtures:
    """Test async functionality of fixtures"""

    @pytest.mark.asyncio
    async def test_mock_agent_manager_async_functionality(self, mock_agent_manager):
        """Test mock_agent_manager async functionality"""
        # Test agent assignment
        agent = await mock_agent_manager.assign_agent_for_task('create_reservation')
        assert agent is not None
        assert agent['status'] == 'ready'

    @pytest.mark.asyncio
    async def test_mock_tool_registry_async_functionality(self, mock_tool_registry):
        """Test mock_tool_registry async functionality"""
        # Test tool retrieval
        reservation_tool = await mock_tool_registry.get('reservation_tool')
        assert reservation_tool is not None
        assert hasattr(reservation_tool, 'search_available_rooms')
        assert hasattr(reservation_tool, 'create_complete_booking')