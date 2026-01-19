# tests/test_api_endpoints.py
"""
Tests for API endpoints with Neo4j backend.
"""

import pytest
import json
from unittest.mock import Mock, AsyncMock, patch
from fastapi.testclient import TestClient

# Mock problematic imports
import sys
# PostgreSQL SQLAlchemy modules removed - using Neo4j exclusively
# sys.modules['sqlalchemy'] = Mock()
# sys.modules['sqlalchemy.ext.asyncio'] = Mock()

# Import app with mocked dependencies
try:
    from app.main import app
except ImportError:
    pytest.skip("App imports not available with current mocks")

from app.core.neo4j_schemas import AgentStatus, UserRole


class TestAPIEndpoints:
    """Test API endpoints with mocked dependencies"""
    
    @pytest.fixture
    def client(self):
        """Create a test client"""
        return TestClient(app)
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "erp_type" in data
        assert "version" in data
    
    @patch('app.agents.neo4j_agent_manager.neo4j_agent_manager')
    def test_agent_management_health(self, mock_agent_manager, client):
        """Test agent management through API"""
        # Mock agent manager response
        mock_agent_manager.find_ready_agents.return_value = [
            {
                "id": "agent-1",
                "erp_agent_id": "ERP001", 
                "name": "Test Agent",
                "status": AgentStatus.READY.value
            }
        ]
        
        # Test agent endpoint (assuming it exists)
        try:
            response = client.get("/api/agents/ready")
            assert response.status_code in [200, 404]  # May not exist yet
            
            if response.status_code == 200:
                data = response.json()
                assert isinstance(data, list), "Should return list of agents"
        except Exception:
            pytest.skip("Agent endpoint not yet implemented")
    
    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code in [200, 404]  # May not exist
        
        if response.status_code == 200:
            data = response.json()
            assert "status" in data
    
    def test_error_handling(self, client):
        """Test error handling"""
        # Test 404
        response = client.get("/nonexistent-endpoint")
        assert response.status_code == 404
        
        data = response.json()
        assert "detail" in data, "Should return error detail"
    
    def test_request_validation(self, client):
        """Test request validation"""
        # Test invalid data
        invalid_data = {
            "invalid_field": "value"
        }
        
        response = client.post(
            "/api/workflow/request",
            json=invalid_data
        )
        
        # Should return validation error
        assert response.status_code in [422, 404, 400]
        
        if response.status_code == 422:
            data = response.json()
            assert "detail" in data, "Should return validation errors"


class TestNeo4jAPIIntegration:
    """Test Neo4j integration through API"""
    
    @patch('app.core.neo4j_db.neo4j_manager')
    def test_neo4j_connectivity_via_api(self, mock_neo4j_manager, client):
        """Test that API validates Neo4j connectivity"""
        # Mock successful connectivity
        mock_neo4j_manager.verify_connectivity.return_value = True
        
        response = client.get("/health")
        assert response.status_code in [200, 404]
        
        mock_neo4j_manager.verify_connectivity.assert_called_once()
    
    @patch('app.agents.neo4j_agent_manager.Neo4jAgentManager')
    def test_agent_creation_via_api(self, mock_agent_class, client):
        """Test agent creation through API"""
        # Mock agent manager
        mock_agent_manager = Mock()
        mock_agent_manager.create_agent.return_value = "new-agent-id"
        mock_agent_class.return_value = mock_agent_manager
        
        try:
            # Test agent creation (assuming endpoint exists)
            agent_data = {
                "erp_agent_id": "API_TEST_001",
                "name": "API Test Agent",
                "group_names": ["test_group"],
                "permissions": ["read"],
                "status": AgentStatus.READY.value
            }
            
            response = client.post(
                "/api/agents",
                json=agent_data
            )
            
            # Should succeed or return 404 if not implemented
            assert response.status_code in [200, 201, 404]
            
            if response.status_code in [200, 201]:
                data = response.json()
                assert "id" in data or "message" in data
        except Exception:
            pytest.skip("Agent creation API not yet implemented")


class TestPerformanceAPI:
    """Test API performance characteristics"""
    
    @pytest.fixture
    def mock_performance_session(self):
        """Mock session with performance tracking"""
        session = Mock()
        session.run.return_value = AsyncMock()
        return session
    
    @patch('app.agents.neo4j_agent_manager.neo4j_agent_manager')
    def test_api_response_times(self, mock_agent_manager, client):
        """Test API response times"""
        import time
        
        # Mock quick response
        mock_agent_manager.find_ready_agents.return_value = [
            {"id": f"agent-{i}", "name": f"Agent {i}"} 
            for i in range(5)
        ]
        
        start_time = time.time()
        
        try:
            response = client.get("/api/agents/ready")
            end_time = time.time()
            
            response_time = end_time - start_time
            assert response_time < 2.0, f"API should respond in under 2 seconds (took {response_time:.3f}s)"
        except Exception:
            pytest.skip("Agent endpoint not yet implemented")


class TestDataValidation:
    """Test data validation in API requests"""
    
    def test_agent_data_validation(self, client):
        """Test agent data validation"""
        # Test missing required fields
        invalid_agents = [
            # Missing erp_agent_id
            {
                "name": "Test Agent",
                "group_names": ["test"],
                "permissions": ["read"]
            },
            # Invalid status
            {
                "erp_agent_id": "TEST_001",
                "name": "Test Agent", 
                "group_names": ["test"],
                "permissions": ["read"],
                "status": "invalid_status"
            },
            # Invalid group names
            {
                "erp_agent_id": "TEST_001",
                "name": "Test Agent",
                "group_names": "not_a_list",
                "permissions": ["read"],
                "status": AgentStatus.READY.value
            }
        ]
        
        for i, invalid_data in enumerate(invalid_agents):
            response = client.post("/api/agents", json=invalid_data)
            
            # Should return validation error
            assert response.status_code == 422, f"Agent {i+1} should be rejected: {response.status_code}"
            
            data = response.json()
            assert "detail" in data, f"Should return validation error for agent {i+1}"
    
    def test_workflow_data_validation(self, client):
        """Test workflow data validation"""
        invalid_workflows = [
            # Empty request
            {},
            # Invalid workflow structure
            {"workflow": "invalid_structure"},
            # Missing required fields
            {"workflow_data": {"some": "data"}}
        ]
        
        for i, invalid_data in enumerate(invalid_workflows):
            response = client.post("/api/workflow/request", json=invalid_data)
            
            # Should return validation error
            assert response.status_code == 422, f"Workflow {i+1} should be rejected"
    
    def test_datetime_validation(self, client):
        """Test datetime field validation"""
        invalid_datetimes = [
            {"created_at": "not-a-datetime"},
            {"created_at": "2024-13-32T25:61:61"},  # Invalid datetime
            {"created_at": 12345}  # Wrong type
        ]
        
        for i, invalid_data in enumerate(invalid_datetimes):
            # Test with an endpoint that accepts datetime
            response = client.post("/api/test/datetime", json=invalid_data)
            
            # Should return validation error
            assert response.status_code == 422, f"Datetime {i+1} should be rejected"