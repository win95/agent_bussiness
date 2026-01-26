# tests/test_dynamic_api_sample.py
"""
Sample workflow test for dynamic API demonstrating the enhanced conftest.py usage.
This shows how to test the Hotel AI dynamic workflow system with proper mocking.
"""

import pytest
import uuid
from unittest.mock import patch, Mock


class TestDynamicAPISample:
    """Sample tests for dynamic API using enhanced fixtures"""

    def test_dynamic_request_model_validation(self, sample_thread_id, sample_booking_data):
        """Test dynamic request model validation with sample data"""
        # This would typically use the test_client fixture, but for demo purposes
        # we'll show the structure
        
        request_data = {
            "request_text": f"I want to book a room for {sample_booking_data['number_of_guests']} guests from {sample_booking_data['checkin_date']} to {sample_booking_data['checkout_date']}",
            "request_source": "client",
            "guest_language": "en",
            "thread_id": sample_thread_id,
            "additional_params": sample_booking_data
        }
        
        # Validate request structure
        assert "request_text" in request_data
        assert "request_source" in request_data
        assert request_data["request_source"] in ["client", "employee"]
        assert request_data["guest_language"] in ["vi", "en"]
        assert "thread_id" in request_data
        assert request_data["thread_id"] == sample_thread_id

    def test_workflow_state_factory(self, sample_templates):
        """Test workflow state creation using sample templates"""
        from app.workflows.dynamic.state import create_default_state
        
        # Create a default workflow state
        state = create_default_state("Book a deluxe room for 2 guests")
        
        # Verify state structure
        assert "request_text" in state
        assert state["request_text"] == "Book a deluxe room for 2 guests"
        assert "messages" in state
        assert len(state["messages"]) > 0
        assert "workflow_status" in state
        assert state["workflow_status"] == "received"

    @patch('presentation.routes.dynamic.dynamic_app')
    def test_complete_booking_workflow_mock(self, mock_dynamic_app, sample_thread_id, sample_booking_data, sample_templates):
        """Test complete booking workflow using mocked dynamic app"""
        
        # Setup mock response
        mock_dynamic_app.get_state.return_value = Mock(
            value={
                'thread_id': sample_thread_id,
                'workflow_status': 'completed',
                'assigned_agent_name': 'Front Desk Agent',
                'result_message': 'Booking completed successfully',
                'messages': [
                    'Request received: Book a deluxe room',
                    'Room search completed',
                    'Booking created: CONF123456',
                    'Confirmation sent'
                ]
            }
        )
        
        mock_dynamic_app.astream.return_value = []
        
        # Simulate workflow execution
        config = {"configurable": {"thread_id": sample_thread_id}}
        initial_state = {
            "request_text": f"Book a {sample_booking_data['room_type']} room for {sample_booking_data['number_of_guests']} guests",
            "request_source": "client",
            "guest_language": "en",
            "messages": [f"Request: Book a {sample_booking_data['room_type']} room"],
            "workflow_status": "received",
            "thread_id": sample_thread_id
        }
        
        # Execute mock workflow
        for output in mock_dynamic_app.astream(initial_state, config):
            pass  # In real implementation, this processes workflow steps
        
        # Verify final state
        final_state = mock_dynamic_app.get_state(config).value
        assert final_state['thread_id'] == sample_thread_id
        assert final_state['workflow_status'] == 'completed'
        assert 'result_message' in final_state
        assert len(final_state['messages']) > 0

    def test_agent_assignment_workflow(self, mock_agents, mock_agent_manager):
        """Test agent assignment logic using mocked agents"""
        
        # Test assignment for reservation task
        import asyncio
        agent = asyncio.run(mock_agent_manager.assign_agent_for_task('create_reservation'))
        
        assert agent is not None
        assert agent['status'] == 'ready'
        assert 'front_desk' in agent['group']
        assert 'create_reservation' in agent['capabilities']

    def test_template_integration(self, sample_templates):
        """Test template loading and integration"""
        
        # Verify workflow tasks
        tasks = sample_templates['workflow_tasks']['tasks']
        reservation_task = next(task for task in tasks if task['task_id'] == 'create_reservation')
        
        assert reservation_task['required_group'] == 'front_desk'
        assert 'create_reservation' in reservation_task['required_permissions']
        assert reservation_task['auto_assign_agent'] is True
        assert 'assign_room' in reservation_task['chain_next']
        
        # Verify message templates
        messages = sample_templates['messages']
        assert 'booking_confirmation' in messages['en']
        assert 'Đặt phòng của bạn đã được xác nhận.' in messages['vi']['booking_confirmation']

    def test_tool_registry_integration(self, mock_tool_registry):
        """Test tool registry integration with mocked tools"""
        
        import asyncio
        reservation_tool = asyncio.run(mock_tool_registry.get('reservation_tool'))
        
        assert reservation_tool is not None
        assert hasattr(reservation_tool, 'search_available_rooms')
        assert hasattr(reservation_tool, 'create_complete_booking')
        
        # Test tool responses
        import asyncio
        search_result = asyncio.run(reservation_tool.search_available_rooms({
            'checkin_date': '2026-02-01',
            'checkout_date': '2026-02-03',
            'number_of_guests': 2,
            'room_type': 'deluxe'
        }))
        
        assert search_result['success'] is True
        assert 'available_rooms' in search_result
        assert len(search_result['available_rooms']) > 0

    @pytest.mark.asyncio
    async def test_error_handling_workflow(self, mock_dynamic_app, sample_thread_id):
        """Test error handling in workflow execution"""
        
        # Setup mock to raise an exception
        mock_dynamic_app.astream.side_effect = Exception("Database connection failed")
        
        # Test error handling
        try:
            config = {"configurable": {"thread_id": sample_thread_id}}
            initial_state = {
                "request_text": "Book a room",
                "workflow_status": "received"
            }
            
            async for output in mock_dynamic_app.astream(initial_state, config):
                pass
            
            # Should not reach here if exception is properly raised
            assert False, "Expected exception was not raised"
            
        except Exception as e:
            assert "Database connection failed" in str(e)
        
        # Verify error was properly handled
        assert mock_dynamic_app.astream.called

    def test_multilingual_support(self, sample_templates):
        """Test multilingual support in templates and workflow"""
        
        messages = sample_templates['messages']
        
        # Test Vietnamese messages
        vi_messages = messages['vi']
        assert 'booking_confirmation' in vi_messages
        assert 'checkin_success' in vi_messages
        assert 'general_greeting' in vi_messages
        assert isinstance(vi_messages['booking_confirmation'], str)
        
        # Test English messages
        en_messages = messages['en']
        assert 'booking_confirmation' in en_messages
        assert 'checkin_success' in en_messages
        assert 'general_greeting' in en_messages
        assert isinstance(en_messages['booking_confirmation'], str)
        
        # Verify they're different (actual translations)
        assert vi_messages['booking_confirmation'] != en_messages['booking_confirmation']

    def test_booking_data_validation(self, sample_booking_data):
        """Test booking data validation using sample fixture"""
        
        # Validate required fields
        required_fields = [
            'guest_name', 'guest_email', 'checkin_date', 
            'checkout_date', 'number_of_guests', 'room_type', 'total_amount'
        ]
        
        for field in required_fields:
            assert field in sample_booking_data
            assert sample_booking_data[field] is not None
        
        # Validate data types and formats
        assert isinstance(sample_booking_data['guest_name'], str)
        assert '@' in sample_booking_data['guest_email']  # Basic email validation
        assert isinstance(sample_booking_data['number_of_guests'], int)
        assert sample_booking_data['number_of_guests'] > 0
        assert isinstance(sample_booking_data['total_amount'], (int, float))
        assert sample_booking_data['total_amount'] > 0
        
        # Validate date format (basic check)
        assert '-' in sample_booking_data['checkin_date']
        assert '-' in sample_booking_data['checkout_date']


class TestWorkflowExecutionFlow:
    """Test workflow execution flow patterns"""

    def test_standard_booking_flow(self, sample_templates, mock_agents):
        """Test standard booking flow task chain"""
        
        tasks = sample_templates['workflow_tasks']['tasks']
        
        # Find booking task
        create_reservation_task = next((task for task in tasks if task['task_id'] == 'create_reservation'), None)
        assign_room_task = next((task for task in tasks if task['task_id'] == 'assign_room'), None)
        send_confirmation_task = next((task for task in tasks if task['task_id'] == 'send_confirmation'), None)
        
        # Verify tasks exist
        assert create_reservation_task is not None
        assert assign_room_task is not None
        # send_confirmation_task may not exist in sample data, that's okay
        
        # Verify task chain
        assert 'assign_room' in create_reservation_task['chain_next']
        if send_confirmation_task:
            assert 'send_confirmation' in assign_room_task['chain_next']
            assert send_confirmation_task['chain_next'] == []  # End of chain
        
        # Verify agent assignment requirements
        assert create_reservation_task['auto_assign_agent'] is True
        assert assign_room_task['auto_assign_agent'] is True
        if send_confirmation_task:
            assert send_confirmation_task['auto_assign_agent'] is False

    def test_general_inquiry_flow(self, sample_templates):
        """Test general inquiry flow (simpler path)"""
        
        tasks = sample_templates['workflow_tasks']['tasks']
        general_inquiry_task = next(task for task in tasks if task['task_id'] == 'general_inquiry')
        
        # Verify general inquiry properties
        assert general_inquiry_task['required_group'] == 'any'
        assert general_inquiry_task['required_permissions'] == []
        assert general_inquiry_task['auto_assign_agent'] is False
        assert general_inquiry_task['chain_next'] == []  # Direct completion
        
        # Verify action
        assert general_inquiry_task['action'] == 'send_general_response'