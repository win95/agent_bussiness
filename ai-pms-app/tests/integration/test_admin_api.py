# tests/integration/test_admin_api.py
"""
Integration tests for Admin API endpoints
Tests HTTP endpoints with real database connections
"""

import pytest
import asyncio
from datetime import datetime

from tests.conftest import (
    admin_auth_client, sample_agent_data, sample_bulk_agent_data,
    sample_swap_data, security_test_data
)

@pytest.mark.integration
class TestAdminAPI:
    """Integration tests for Admin API endpoints"""

    # Basic Agent Management Tests

    @pytest.mark.asyncio
    async def test_create_agent_endpoint_success(self, admin_auth_client, sample_agent_data):
        """Test successful agent creation via API"""
        response = await admin_auth_client.post(
            "/admin/agents/",
            json=sample_agent_data["basic_agent"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "agent_id" in data
        assert data["agent"]["name"] == sample_agent_data["basic_agent"]["name"]

    @pytest.mark.asyncio
    async def test_create_agent_endpoint_validation_error(self, admin_auth_client):
        """Test agent creation with validation errors"""
        invalid_data = {
            "name": "",  # Empty name should fail validation
            "department_codes": [],  # Empty departments
            "permissions": ["invalid_permission"]  # Invalid permission
        }
        
        response = await admin_auth_client.post(
            "/admin/agents/",
            json=invalid_data
        )
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False
        assert "error" in data

    @pytest.mark.asyncio
    async def test_get_agents_endpoint_success(self, admin_auth_client):
        """Test successful agent listing via API"""
        response = await admin_auth_client.get("/admin/agents/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "agents" in data
        assert isinstance(data["agents"], list)
        assert "pagination" in data

    @pytest.mark.asyncio
    async def test_get_agent_endpoint_success(self, admin_auth_client, sample_agent_data):
        """Test successful agent detail retrieval via API"""
        # First create an agent
        create_response = await admin_auth_client.post(
            "/admin/agents/",
            json=sample_agent_data["basic_agent"]
        )
        agent_id = create_response.json()["agent_id"]
        
        # Then get agent details
        response = await admin_auth_client.get(f"/admin/agents/{agent_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["agent"]["id"] == agent_id
        assert "agent_skills" in data

    @pytest.mark.asyncio
    async def test_update_agent_endpoint_success(self, admin_auth_client, sample_agent_data):
        """Test successful agent update via API"""
        # First create an agent
        create_response = await admin_auth_client.post(
            "/admin/agents/",
            json=sample_agent_data["basic_agent"]
        )
        agent_id = create_response.json()["agent_id"]
        
        # Then update the agent
        update_data = {
            "name": "Updated Agent Name",
            "metadata": {"updated_reason": "API test"}
        }
        
        response = await admin_auth_client.put(
            f"/admin/agents/{agent_id}",
            json=update_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["agent"]["name"] == "Updated Agent Name"

    @pytest.mark.asyncio
    async def test_delete_agent_endpoint_success(self, admin_auth_client, sample_agent_data):
        """Test successful agent deletion via API"""
        # First create an agent
        create_response = await admin_auth_client.post(
            "/admin/agents/",
            json=sample_agent_data["basic_agent"]
        )
        agent_id = create_response.json()["agent_id"]
        
        # Then delete the agent
        response = await admin_auth_client.delete(f"/admin/agents/{agent_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "deleted_at" in data

    # Admin Agent Creation Tests

    @pytest.mark.asyncio
    async def test_create_admin_agent_endpoint_success(self, admin_auth_client, sample_agent_data):
        """Test successful admin agent creation via API"""
        response = await admin_auth_client.post(
            "/admin/agents/admin",
            json=sample_agent_data["admin_agent"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["skills_count"] > 10  # Should assign all skills
        assert len(data["permissions"]) == 4  # All permissions

    @pytest.mark.asyncio
    async def test_create_admin_agent_endpoint_permissions_error(self, admin_auth_client):
        """Test admin agent creation without proper permissions"""
        response = await admin_auth_client.post(
            "/admin/agents/admin",
            json={}  # Empty request
        )
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False

    # Bulk Operations Tests

    @pytest.mark.asyncio
    async def test_bulk_create_agents_endpoint_success(self, admin_auth_client, sample_bulk_agent_data):
        """Test successful bulk agent creation via API"""
        response = await admin_auth_client.post(
            "/admin/agents/bulk",
            json={
                "agents": sample_bulk_agent_data.agents,
                "transaction": True,
                "continue_on_error": False
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["total_requested"] == len(sample_bulk_agent_data.agents)
        assert data["created_count"] > 0
        assert "duration_ms" in data

    @pytest.mark.asyncio
    async def test_bulk_create_agents_endpoint_partial_failure(self, admin_auth_client):
        """Test bulk agent creation with some failures"""
        invalid_agents = sample_bulk_agent_data.agents.copy()
        invalid_agents[0]["department_codes"] = []  # Invalid first agent
        
        response = await admin_auth_client.post(
            "/admin/agents/bulk",
            json={
                "agents": invalid_agents,
                "transaction": True,
                "continue_on_error": False
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["failed_count"] > 0
        assert len(data["errors"]) > 0

    # Agent Status Management Tests

    @pytest.mark.asyncio
    async def test_suspend_agent_endpoint_success(self, admin_auth_client, sample_agent_data):
        """Test successful agent suspension via API"""
        # First create an agent
        create_response = await admin_auth_client.post(
            "/admin/agents/",
            json=sample_agent_data["basic_agent"]
        )
        agent_id = create_response.json()["agent_id"]
        
        # Then suspend the agent
        response = await admin_auth_client.post(
            f"/admin/agents/{agent_id}/suspend",
            json={"reason": "Test suspension"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["agent_id"] == agent_id

    @pytest.mark.asyncio
    async def test_reactivate_agent_endpoint_success(self, admin_auth_client, sample_agent_data):
        """Test successful agent reactivation via API"""
        # First create and suspend an agent
        create_response = await admin_auth_client.post(
            "/admin/agents/",
            json=sample_agent_data["basic_agent"]
        )
        agent_id = create_response.json()["agent_id"]
        
        await admin_auth_client.post(
            f"/admin/agents/{agent_id}/suspend",
            json={"reason": "Test suspension"}
        )
        
        # Then reactivate the agent
        response = await admin_auth_client.post(
            f"/admin/agents/{agent_id}/reactivate"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["agent_id"] == agent_id

    # Skills Management Tests

    @pytest.mark.asyncio
    async def test_assign_all_skills_endpoint_success(self, admin_auth_client, sample_agent_data):
        """Test successful assignment of all skills via API"""
        # First create an agent
        create_response = await admin_auth_client.post(
            "/admin/agents/",
            json=sample_agent_data["basic_agent"]
        )
        agent_id = create_response.json()["agent_id"]
        
        # Then assign all skills
        response = await admin_auth_client.put(
            f"/admin/agents/{agent_id}/skills/all",
            json={"level": "expert"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["assigned_skills_count"] > 10
        assert data["certified"] is True

    # Agent Statistics Tests

    @pytest.mark.asyncio
    async def test_get_agent_stats_endpoint_success(self, admin_auth_client):
        """Test successful agent statistics retrieval via API"""
        response = await admin_auth_client.get("/admin/agents/stats")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "stats" in data
        assert "total_agents" in data["stats"]
        assert "agents_by_department" in data["stats"]

    # Default Admin Creation Tests

    @pytest.mark.asyncio
    async def test_create_default_admin_endpoint_success(self, admin_auth_client):
        """Test successful default admin creation via API"""
        response = await admin_auth_client.post("/admin/agents/create-default-admin")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "agent_id" in data
        assert data["agent"]["name"] == "System Administrator"

    # System Health Tests

    @pytest.mark.asyncio
    async def test_admin_health_endpoint_success(self, admin_auth_client):
        """Test admin system health check via API"""
        response = await admin_auth_client.get("/admin/agents/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "features" in data
        assert isinstance(data["features"], list)

    # Agent Swap Tests

    @pytest.mark.asyncio
    async def test_agent_swap_endpoint_success(self, admin_auth_client, sample_swap_data):
        """Test successful agent swap via API"""
        response = await admin_auth_client.post(
            "/admin/agents/swap",
            json=sample_swap_data["agent_swap"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "swap_id" in data
        assert data["status"] == "processing"

    @pytest.mark.asyncio
    async def test_capability_exchange_endpoint_success(self, admin_auth_client, sample_swap_data):
        """Test successful capability exchange via API"""
        response = await admin_auth_client.post(
            "/admin/agents/capability-exchange",
            json=sample_swap_data["capability_exchange"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "exchange_id" in data
        assert data["status"] == "processing"

    @pytest.mark.asyncio
    async def test_conversation_handoff_endpoint_success(self, admin_auth_client, sample_swap_data):
        """Test successful conversation handoff via API"""
        response = await admin_auth_client.post(
            "/admin/agents/handoff",
            json=sample_swap_data["handoff"]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "handoff_id" in data
        assert data["status"] == "processing"

    # Error Handling Tests

    @pytest.mark.asyncio
    async def test_endpoint_not_found_error(self, admin_auth_client):
        """Test 404 error for non-existent agent"""
        non_existent_id = "non-existent-agent-id"
        
        response = await admin_auth_client.get(f"/admin/agents/{non_existent_id}")
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["error"].lower()

    @pytest.mark.asyncio
    async def test_endpoint_unauthorized_error(self):
        """Test 401 error for missing API key"""
        import httpx
        
        # Create client without auth
        client = httpx.AsyncClient(base_url="http://localhost:8000")
        
        response = await client.get("/admin/agents/")
        
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_endpoint_forbidden_error(self, admin_auth_client):
        """Test 403 error for insufficient permissions"""
        # This would require a mock that simulates insufficient permissions
        # For now, test with invalid API key
        invalid_client = httpx.AsyncClient(
            base_url="http://localhost:8000",
            headers={"X-Admin-API-Key": "invalid-key"}
        )
        
        response = await invalid_client.get("/admin/agents/")
        
        assert response.status_code == 403

    # Performance Tests

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_agent_creation_performance(self, admin_auth_client, sample_agent_data):
        """Test agent creation endpoint performance"""
        import time
        
        # Measure performance
        start_time = time.time()
        
        response = await admin_auth_client.post(
            "/admin/agents/",
            json=sample_agent_data["basic_agent"]
        )
        
        end_time = time.time()
        response_time = (end_time - start_time) * 1000  # Convert to milliseconds
        
        assert response.status_code == 200
        assert response_time < 200  # Should respond within 200ms
        
        # Performance assertion
        assert response_time < 200, f"Agent creation took too long: {response_time}ms"

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_bulk_operation_performance(self, admin_auth_client, sample_bulk_agent_data):
        """Test bulk operation endpoint performance"""
        import time
        
        # Measure performance
        start_time = time.time()
        
        response = await admin_auth_client.post(
            "/admin/agents/bulk",
            json={
                "agents": sample_bulk_agent_data.agents,
                "transaction": True,
                "continue_on_error": False
            }
        )
        
        end_time = time.time()
        response_time = (end_time - start_time) * 1000
        
        assert response.status_code == 200
        assert response_time < 2000  # Should complete within 2 seconds for bulk operations
        
        # Performance assertion
        assert response_time < 2000, f"Bulk operation took too long: {response_time}ms"

    @pytest.mark.performance
    async def test_concurrent_requests_performance(self, admin_auth_client, sample_agent_data):
        """Test concurrent requests performance"""
        import time
        import asyncio
        
        # Create multiple concurrent requests
        start_time = time.time()
        
        tasks = [
            admin_auth_client.post(
                "/admin/agents/",
                json={
                    "name": f"Concurrent Agent {i}",
                    "department_codes": ["FD"]
                }
            )
            for i in range(1, 10)
        ]
        
        # Execute concurrently
        responses = await asyncio.gather(*tasks)
        
        end_time = time.time()
        response_time = (end_time - start_time) * 1000
        
        # Assert all requests succeeded
        assert len(responses) == 10
        assert all(response.status_code == 200 for response in responses)
        assert response_time < 3000  # Should complete within 3 seconds
        
        # Performance assertion
        assert response_time < 3000, f"Concurrent requests took too long: {response_time}ms"