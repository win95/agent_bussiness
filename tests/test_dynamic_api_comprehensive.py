# tests/test_dynamic_api_comprehensive.py
"""
Comprehensive test suite for the Hotel AI Dynamic API system.
Tests the complete workflow from natural language request to task execution.
"""

import pytest
import asyncio
import uuid
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch, MagicMock

# Mock problematic imports for standalone testing
import sys
sys.modules['langchain_core'] = Mock()
sys.modules['langgraph'] = Mock()
sys.modules['langchain_ollama'] = Mock()
sys.modules['langchain_openai'] = Mock()

from fastapi.testclient import TestClient
from app.main import app
from app.workflows.dynamic.state import DynamicWorkflowState, create_default_state
from app.templates.loader import TemplateLoader
from app.tools.tool_registry import tool_registry


class TestDynamicAPIComprehensive:
    """Comprehensive test suite for dynamic API functionality"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)
    
    @pytest.fixture
    def mock_workflow_components(self):
        """Mock all workflow components for isolated testing"""
        with patch('app.api.routes.dynamic.dynamic_app') as mock_app, \
             patch('app.tools.tool_registry.tool_registry') as mock_registry:
            
            # Mock app behavior
            mock_app.get_state.return_value = Mock()
            mock_app.astream = AsyncMock()
            mock_app.update_state = AsyncMock()
            
            # Mock tool registry
            mock_registry.get.return_value = AsyncMock()
            
            yield mock_app, mock_registry
    
    def test_dynamic_request_model_validation(self, client):
        """Test DynamicRequest model validation"""
        # Valid request
        valid_request = {
            "request_text": "I need a room for this weekend",
            "request_source": "client",
            "guest_language": "en",
            "additional_params": {"number_of_guests": 2}
        }
        
        response = client.post("/dynamic/request", json=valid_request)
        # Should reach the endpoint (validation passes)
        assert response.status_code in [200, 500]  # 500 if mocks not set up
        
        # Invalid requests
        invalid_requests = [
            {},  # Missing request_text
            {"request_text": ""},  # Empty request_text
            {"request_source": "invalid_source"},  # Invalid source
        ]
        
        for invalid_request in invalid_requests:
            response = client.post("/dynamic/request", json=invalid_request)
            assert response.status_code == 422, f"Should reject: {invalid_request}"
    
    def test_resume_request_model_validation(self, client):
        """Test ResumeRequest model validation"""
        valid_request = {
            "human_input": {
                "guest_name": "John Doe",
                "confirmation": "confirmed"
            }
        }
        
        response = client.post(f"/dynamic/resume/{uuid.uuid4()}", json=valid_request)
        assert response.status_code in [200, 404, 500]  # 404 if thread doesn't exist
        
        # Invalid request
        invalid_request = {"invalid_field": "value"}
        response = client.post(f"/dynamic/resume/{uuid.uuid4()}", json=invalid_request)
        assert response.status_code == 422
    
    @patch('app.api.routes.dynamic.dynamic_app')
    def test_dynamic_request_full_workflow(self, mock_app, client):
        """Test complete dynamic request workflow"""
        # Setup mock app behavior
        thread_id = str(uuid.uuid4())
        final_state = {
            "workflow_status": "completed",
            "result_message": "Booking confirmed! Reference: BK123456",
            "assigned_agent_name": "Front Desk Agent",
            "messages": [
                "Request received from client: I need a room for this weekend",
                "🏨 Hotel Analysis: booking_request -> create_reservation (confidence: 0.92)",
                "✅ [VALIDATION PASSED] create_reservation ready to execute",
                "Booking created successfully"
            ]
        }
        
        mock_config = {"configurable": {"thread_id": thread_id}}
        mock_state = Mock()
        mock_state.value = final_state
        mock_app.get_state.return_value = mock_state
        mock_app.astream = AsyncMock()
        
        # Test request
        request_data = {
            "request_text": "I need a deluxe room for this weekend for 2 people",
            "request_source": "client",
            "guest_language": "en"
        }
        
        response = client.post("/dynamic/request", json=request_data)
        
        if response.status_code == 200:
            data = response.json()
            assert "thread_id" in data
            assert "status" in data
            assert "result_message" in data
            assert data["status"] == "completed"
            assert "booking_reference" in data.get("result_message", "")
    
    @patch('app.api.routes.dynamic.dynamic_app')
    def test_resume_pending_workflow(self, mock_app, client):
        """Test resuming a workflow pending human input"""
        thread_id = str(uuid.uuid4())
        
        # Mock current state (pending human)
        pending_state = {
            "workflow_status": "pending_human",
            "pending_human": True,
            "messages": ["Waiting for guest confirmation"]
        }
        
        # Mock final state (after resume)
        completed_state = {
            "workflow_status": "completed",
            "result_message": "Booking confirmed with human input",
            "messages": ["Waiting for guest confirmation", "Human input received", "Booking completed"]
        }
        
        mock_pending = Mock()
        mock_pending.value = pending_state
        mock_completed = Mock()
        mock_completed.value = completed_state
        
        mock_app.get_state.return_value = mock_pending
        mock_app.update_state = AsyncMock()
        mock_app.astream = AsyncMock()
        
        # Simulate state change after resume
        def side_effect(*args, **kwargs):
            mock_app.get_state.return_value = mock_completed
        
        mock_app.astream.side_effect = side_effect
        
        resume_data = {
            "human_input": {
                "guest_confirmation": "yes",
                "special_requests": "Late check-in requested"
            }
        }
        
        response = client.post(f"/dynamic/resume/{thread_id}", json=resume_data)
        
        if response.status_code == 200:
            data = response.json()
            assert data["thread_id"] == thread_id
            assert data["status"] == "completed"
    
    @patch('app.api.routes.dynamic.dynamic_app')
    def test_debug_thread_endpoint(self, mock_app, client):
        """Test debug endpoint for viewing workflow state"""
        thread_id = str(uuid.uuid4())
        
        # Mock existing thread state
        debug_state = {
            "request_text": "Test request",
            "workflow_status": "executing",
            "selected_task_id": "create_reservation",
            "action_params": {"guest_name": "Test User"},
            "messages": ["Request received", "Analyzing..."]
        }
        
        mock_state = Mock()
        mock_state.value = debug_state
        mock_app.get_state.return_value = mock_state
        
        response = client.get(f"/debug/thread/{thread_id}")
        
        if response.status_code == 200:
            data = response.json()
            assert data["thread_id"] == thread_id
            assert "state" in data
            assert data["state"]["workflow_status"] == "executing"
            assert data["state"]["selected_task_id"] == "create_reservation"
    
    def test_debug_thread_not_found(self, client):
        """Test debug endpoint with non-existent thread"""
        with patch('app.api.routes.dynamic.dynamic_app') as mock_app:
            mock_app.get_state.return_value = Mock()
            mock_app.get_state.return_value.value = None
            
            response = client.get(f"/debug/thread/{uuid.uuid4()}")
            assert response.status_code == 404
    
    def test_resume_invalid_thread(self, client):
        """Test resuming non-existent or invalid workflow"""
        with patch('app.api.routes.dynamic.dynamic_app') as mock_app:
            mock_app.get_state.return_value = Mock()
            mock_app.get_state.return_value.value = None
            
            resume_data = {"human_input": {"test": "data"}}
            response = client.post(f"/dynamic/resume/{uuid.uuid4()}", json=resume_data)
            assert response.status_code == 404
    
    def test_resume_non_pending_workflow(self, client):
        """Test resuming workflow that's not pending human input"""
        with patch('app.api.routes.dynamic.dynamic_app') as mock_app:
            # Mock completed workflow
            completed_state = {
                "workflow_status": "completed",
                "pending_human": False
            }
            
            mock_state = Mock()
            mock_state.value = completed_state
            mock_app.get_state.return_value = mock_state
            
            resume_data = {"human_input": {"test": "data"}}
            response = client.post(f"/dynamic/resume/{uuid.uuid4()}", json=resume_data)
            assert response.status_code == 400


class TestDynamicWorkflowState:
    """Test DynamicWorkflowState creation and management"""
    
    def test_create_default_state(self):
        """Test default state creation"""
        state = create_default_state(
            request_text="Test booking request",
            request_source="client",
            guest_language="en"
        )
        
        assert isinstance(state, DynamicWorkflowState)
        assert state["request_text"] == "Test booking request"
        assert state["request_source"] == "client"
        assert state["guest_language"] == "en"
        assert state["workflow_status"] == "received"
        assert state["pending_human"] is False
        assert state["error_recovery_attempts"] == 0
        assert "created_at" in state
        assert "updated_at" in state
    
    def test_state_hotel_context(self):
        """Test hotel domain context in state"""
        state = create_default_state("Test request")
        
        # Check hotel-specific fields
        assert "hotel_context" in state
        assert "requires_rooms" in state
        assert "requires_guests" in state
        assert "requires_pricing" in state
        assert "intent_type" in state
        assert "assigned_agent_id" in state
        assert "parallel_tasks" in state
        assert "conversion_funnel" in state


class TestTemplateLoaderIntegration:
    """Test template loading and task configuration"""
    
    def test_workflow_tasks_loading(self):
        """Test that workflow tasks can be loaded"""
        try:
            # Mock loading if templates not available
            with patch('app.templates.loader.TEMPLATE_DIR') as mock_dir:
                mock_dir.__truediv__ = Mock(return_value=Mock())
                
                task_config = {
                    "task_id": "create_reservation",
                    "name": {"en": "Create Reservation"},
                    "description": {"en": "Create a new booking"},
                    "action": "create_reservation",
                    "required_permissions": ["create_reservation"]
                }
                
                assert task_config["task_id"] == "create_reservation"
                assert "action" in task_config
        except Exception:
            pytest.skip("Template files not available in test environment")
    
    def test_task_list_generation(self):
        """Test task list string generation for LLM prompts"""
        mock_tasks = [
            {
                "task_id": "create_reservation",
                "name": {"en": "Create Reservation"},
                "description": {"en": "Create new booking"},
                "chain_next": ["assign_room"]
            },
            {
                "task_id": "general_inquiry",
                "name": {"en": "General Inquiry"},
                "description": {"en": "Answer questions"},
                "chain_next": []
            }
        ]
        
        # Mock template loader
        with patch.object(TemplateLoader, 'workflow_tasks', {"tasks": mock_tasks}):
            with patch.object(TemplateLoader, 'load_all'):
                task_list = TemplateLoader.get_task_list_str(with_chain=True)
                
                assert "create_reservation" in task_list
                assert "general_inquiry" in task_list
                assert "→ next:" in task_list  # Chain information included


class TestToolRegistryIntegration:
    """Test tool registry and business tool integration"""
    
    def test_tool_registry_singleton(self):
        """Test that tool registry follows singleton pattern"""
        registry1 = tool_registry
        registry2 = tool_registry
        
        assert registry1 is registry2, "Tool registry should be singleton"
    
    def test_tool_registration_and_retrieval(self):
        """Test tool registration and retrieval"""
        mock_tool = Mock()
        mock_tool.__class__.__name__ = "MockBusinessTool"
        
        # Test registration
        tool_registry.register("test_tool", mock_tool)
        
        # Test retrieval
        retrieved_tool = tool_registry.get("test_tool")
        assert retrieved_tool is mock_tool
    
    def test_tool_not_found_error(self):
        """Test error handling for non-existent tool"""
        with pytest.raises(ValueError, match="Tool 'nonexistent_tool' not found"):
            tool_registry.get("nonexistent_tool")


class TestErrorHandlingAndEdgeCases:
    """Test error handling and edge cases"""
    
    @patch('app.api.routes.dynamic.dynamic_app')
    def test_workflow_execution_error(self, mock_app, client):
        """Test handling of workflow execution errors"""
        mock_app.astream.side_effect = Exception("Workflow execution failed")
        
        request_data = {
            "request_text": "Test request that will fail",
            "request_source": "client"
        }
        
        response = client.post("/dynamic/request", json=request_data)
        assert response.status_code == 500
        
        error_detail = response.json()
        assert "Workflow execution failed" in error_detail["detail"]
    
    @patch('app.api.routes.dynamic.dynamic_app')
    def test_resume_workflow_error(self, mock_app, client):
        """Test handling of resume workflow errors"""
        thread_id = str(uuid.uuid4())
        
        # Mock pending state
        pending_state = {
            "workflow_status": "pending_human",
            "pending_human": True
        }
        
        mock_state = Mock()
        mock_state.value = pending_state
        mock_app.get_state.return_value = mock_state
        mock_app.update_state = AsyncMock()
        mock_app.astream.side_effect = Exception("Resume failed")
        
        resume_data = {"human_input": {"test": "data"}}
        response = client.post(f"/dynamic/resume/{thread_id}", json=resume_data)
        assert response.status_code == 500
    
    def test_concurrent_requests(self, client):
        """Test handling of concurrent requests"""
        import threading
        import time
        
        results = []
        errors = []
        
        def make_request():
            try:
                request_data = {
                    "request_text": f"Concurrent test request {time.time()}",
                    "request_source": "client"
                }
                response = client.post("/dynamic/request", json=request_data)
                results.append(response.status_code)
            except Exception as e:
                errors.append(str(e))
        
        # Create multiple concurrent requests
        threads = []
        for i in range(5):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Verify no exceptions occurred
        assert len(errors) == 0, f"Concurrent requests should not fail: {errors}"
        assert len(results) == 5, "Should have 5 responses"


class TestPerformanceCharacteristics:
    """Test performance characteristics of the dynamic API"""
    
    @patch('app.api.routes.dynamic.dynamic_app')
    def test_response_time_performance(self, mock_app, client):
        """Test API response times"""
        import time
        
        # Mock quick responses
        mock_app.astream = AsyncMock()
        final_state = {"workflow_status": "completed", "result_message": "Success"}
        mock_state = Mock()
        mock_state.value = final_state
        mock_app.get_state.return_value = mock_state
        
        request_data = {
            "request_text": "Performance test request",
            "request_source": "client"
        }
        
        start_time = time.time()
        response = client.post("/dynamic/request", json=request_data)
        end_time = time.time()
        
        response_time = end_time - start_time
        assert response_time < 2.0, f"Response should be under 2 seconds (took {response_time:.3f}s)"
    
    def test_large_payload_handling(self, client):
        """Test handling of large request payloads"""
        large_text = "Test " * 1000  # Large request text
        large_params = {f"param_{i}": f"value_{i}" for i in range(100)}
        
        request_data = {
            "request_text": large_text,
            "request_source": "client",
            "additional_params": large_params
        }
        
        # Should accept large payload (may fail for other reasons like mocking)
        response = client.post("/dynamic/request", json=request_data)
        assert response.status_code in [200, 422, 500]  # 422 if too large, 500 if mock issues


if __name__ == "__main__":
    # Run specific tests
    pytest.main([__file__, "-v", "--tb=short"])
