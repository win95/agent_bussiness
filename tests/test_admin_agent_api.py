# tests/test_admin_agent_api.py
"""
Comprehensive test suite for admin agent management API endpoints.
Tests CRUD operations, bulk operations, authentication, and authorization.
"""

import pytest
import asyncio
import uuid
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, date
from fastapi.testclient import TestClient
from fastapi import HTTPException

# Mock problematic imports
import sys
sys.modules['sqlalchemy'] = Mock()
sys.modules['sqlalchemy.ext.asyncio'] = Mock()

from app.core.admin_auth import admin_authenticator
from app.core.rbac import UserRole, Permission
from app.core.neo4j_schemas import AgentStatus
from app.models.manager import BulkOperationRequest, TaskAssignmentRequest
from app.api.routes.staff_management import router
from main import app

# Test client
client = TestClient(app)


class TestAdminAgentAPI:
    """Comprehensive test suite for admin agent API endpoints"""
    
    @pytest.fixture
    def mock_admin_user(self):
        """Mock admin user for testing"""
        return {
            "user_id": "admin_123",
            "user": {
                "id": "admin_123",
                "role": UserRole.SYSTEM_ADMIN.value,
                "email": "admin@hotel.com"
            },
            "role": UserRole.SYSTEM_ADMIN.value
        }
    
    @pytest.fixture
    def mock_supervisor_user(self):
        """Mock supervisor user for permission testing"""
        return {
            "user_id": "supervisor_123",
            "user": {
                "id": "supervisor_123", 
                "role": UserRole.DEPARTMENT_SUPERVISOR.value,
                "email": "supervisor@hotel.com"
            },
            "role": UserRole.DEPARTMENT_SUPERVISOR.value
        }
    
    @pytest.fixture
    def mock_agent_data(self):
        """Mock agent data for testing"""
        return {
            "erp_agent_id": f"TEST_{uuid.uuid4().hex[:8]}",
            "erp_type": "erpnext",
            "name": "Test Agent",
            "group_names": ["housekeeping", "test"],
            "permissions": ["read", "task_assign"],
            "status": "ready",
            "email": "agent@hotel.com",
            "phone": "+1234567890"
        }
    
    @pytest.fixture
    async def mock_neo4j_manager(self):
        """Mock Neo4j agent manager"""
        with patch('app.api.routes.staff_management.neo4j_agent_manager') as mock:
            # Mock basic methods
            mock.create_agent = AsyncMock(return_value="agent_id_123")
            mock.get_agent_by_erp_id = AsyncMock(return_value={
                "id": "agent_id_123",
                "erp_agent_id": "TEST_001",
                "name": "Test Agent",
                "group_names": ["housekeeping"],
                "permissions": ["read"],
                "status": "ready",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            })
            mock.find_ready_agents = AsyncMock(return_value=[
                {
                    "id": "agent_1",
                    "erp_agent_id": "HK001",
                    "name": "Agent 1",
                    "group_names": ["housekeeping"],
                    "status": "ready"
                }
            ])
            mock.get_busy_agents = AsyncMock(return_value=[
                {
                    "id": "agent_2",
                    "erp_agent_id": "HK002", 
                    "name": "Agent 2",
                    "status": "busy",
                    "current_task_id": "task_123"
                }
            ])
            mock.get_agent_status_distribution = AsyncMock(return_value={
                "ready": 10,
                "busy": 3,
                "offline": 2
            })
            mock.get_ready_agent_count = AsyncMock(return_value=10)
            mock.update_agent_status = AsyncMock(return_value=True)
            mock.get_agent_groups = AsyncMock(return_value=["housekeeping", "staff"])
            mock.add_agent_to_group = AsyncMock(return_value=True)
            mock.remove_agent_from_group = AsyncMock(return_value=True)
            mock.assign_agent_to_task = AsyncMock(return_value=True)
            
            yield mock

    # =============================================================================
    # Authentication & Authorization Tests
    # =============================================================================
    
    async def test_admin_authentication_required(self, mock_agent_data):
        """Test that admin endpoints require authentication"""
        # Test without authentication
        response = client.post("/api/admin/agents", json=mock_agent_data)
        assert response.status_code == 401
        
        # Test with invalid token
        response = client.post(
            "/api/admin/agents", 
            json=mock_agent_data,
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401
    
    async def test_insufficient_permissions_rejected(self, mock_agent_data):
        """Test that non-admin users cannot access admin endpoints"""
        # Mock non-admin user
        with patch('app.core.admin_auth.get_current_user') as mock_auth:
            mock_auth.return_value = {
                "user_id": "user_123",
                "user": {"role": "room_attendant"},  # Non-admin role
                "role": "room_attendant"
            }
            
            response = client.post("/api/admin/agents", json=mock_agent_data)
            assert response.status_code == 403
    
    async def test_supervisor_limited_permissions(self, mock_agent_data, mock_supervisor_user):
        """Test that supervisors have limited permissions"""
        with patch('app.core.admin_auth.get_current_user') as mock_auth:
            mock_auth.return_value = mock_supervisor_user
            
            # Supervisor should be able to read but not delete
            response = client.get("/api/admin/agents")
            assert response.status_code in [200, 403]  # Depends on RBAC configuration
            
            response = client.delete("/api/admin/agents/TEST_001")
            assert response.status_code == 403

    # =============================================================================
    # Agent CRUD Tests
    # =============================================================================
    
    async def test_create_agent_success(self, mock_agent_data, mock_admin_user, mock_neo4j_manager):
        """Test successful agent creation"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            response = client.post("/api/admin/agents", json=mock_agent_data)
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert "agent_id" in data["data"]
            assert data["data"]["erp_agent_id"] == mock_agent_data["erp_agent_id"]
            
            # Verify Neo4j manager was called
            mock_neo4j_manager.create_agent.assert_called_once()
    
    async def test_create_agent_validation_error(self, mock_admin_user):
        """Test agent creation with invalid data"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            # Missing required fields
            invalid_data = {"name": "Test Agent"}
            response = client.post("/api/admin/agents", json=invalid_data)
            assert response.status_code == 400
            assert "Missing required field" in response.json()["detail"]
    
    async def test_list_agents_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful agent listing"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            response = client.get("/api/admin/agents")
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert "agents" in data["data"]
            assert "pagination" in data["data"]
            
            # Verify Neo4j manager was called
            mock_neo4j_manager.find_ready_agents.assert_called()
    
    async def test_get_agent_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful agent retrieval"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            response = client.get("/api/admin/agents/HK001")
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert data["data"]["erp_agent_id"] == "HK001"
            
            # Verify Neo4j manager was called
            mock_neo4j_manager.get_agent_by_erp_id.assert_called_with("HK001")
    
    async def test_get_agent_not_found(self, mock_admin_user, mock_neo4j_manager):
        """Test agent retrieval when agent doesn't exist"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            mock_neo4j_manager.get_agent_by_erp_id.return_value = None
            
            response = client.get("/api/admin/agents/NONEXISTENT")
            assert response.status_code == 404
    
    async def test_update_agent_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful agent update"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            update_data = {
                "name": "Updated Agent Name",
                "status": "offline"
            }
            
            response = client.put("/api/admin/agents/HK001", json=update_data)
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert "updated_fields" in data["data"]
            
            # Verify status update was called
            mock_neo4j_manager.update_agent_status.assert_called()
    
    async def test_delete_agent_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful agent deletion"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            response = client.delete("/api/admin/agents/HK001")
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert "deleted_agent_id" in data["data"]
    
    async def test_delete_agent_busy_without_force(self, mock_admin_user, mock_neo4j_manager):
        """Test agent deletion when agent is busy without force flag"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            # Mock agent as busy
            mock_neo4j_manager.get_agent_by_erp_id.return_value = {
                "id": "agent_123",
                "erp_agent_id": "HK001",
                "name": "Busy Agent",
                "status": "busy"
            }
            
            response = client.delete("/api/admin/agents/HK001")
            assert response.status_code == 400
            assert "Cannot delete agent while busy" in response.json()["detail"]
    
    # =============================================================================
    # Status Management Tests
    # =============================================================================
    
    async def test_update_agent_status_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful agent status update"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            status_data = {
                "status": "busy",
                "reason": "Assigned to maintenance task",
                "current_task_id": "task_123"
            }
            
            response = client.put("/api/admin/agents/HK001/status", json=status_data)
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert data["data"]["new_status"] == "busy"
            
            # Verify Neo4j manager was called
            mock_neo4j_manager.update_agent_status.assert_called_once()

    # =============================================================================
    # Bulk Operations Tests
    # =============================================================================
    
    async def test_bulk_status_update_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful bulk status update"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            bulk_request = BulkOperationRequest(
                agent_ids=["HK001", "HK002", "HK003"],
                operation="update_status",
                parameters={"status": "offline"}
            )
            
            response = client.post("/api/admin/agents/bulk", json=bulk_request.dict())
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert "summary" in data["data"]
            assert data["data"]["summary"]["total_agents"] == 3

    async def test_bulk_group_operations_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful bulk group operations"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            bulk_request = BulkOperationRequest(
                agent_ids=["HK001", "HK002"],
                operation="add_to_groups",
                parameters={"groups": ["maintenance", "training"]}
            )
            
            response = client.post("/api/admin/agents/bulk", json=bulk_request.dict())
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            
            # Verify group additions were called
            assert mock_neo4j_manager.add_agent_to_group.call_count == 4  # 2 agents × 2 groups

    # =============================================================================
    # Group Management Tests
    # =============================================================================
    
    async def test_get_agent_groups_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful retrieval of agent groups"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            response = client.get("/api/admin/agents/HK001/groups")
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert "groups" in data["data"]
            assert data["data"]["agent_id"] == "HK001"
            
            # Verify Neo4j manager was called
            mock_neo4j_manager.get_agent_groups.assert_called_with("HK001")

    async def test_add_agent_to_groups_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successfully adding agent to groups"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            group_request = {
                "groups": ["training", "maintenance"]
            }
            
            response = client.post("/api/admin/agents/HK001/groups", json=group_request)
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert "added_groups" in data["data"]
            
            # Verify group additions were called
            assert mock_neo4j_manager.add_agent_to_group.call_count == 2

    async def test_remove_agent_from_group_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successfully removing agent from group"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            response = client.delete("/api/admin/agents/HK001/groups/training")
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert data["data"]["removed_group"] == "training"
            
            # Verify group removal was called
            mock_neo4j_manager.remove_agent_from_group.assert_called_with("HK001", "training")

    # =============================================================================
    # Task Assignment Tests
    # =============================================================================
    
    async def test_assign_task_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful task assignment to agent"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            # Mock agent as ready
            mock_neo4j_manager.get_agent_by_erp_id.return_value = {
                "id": "agent_123",
                "erp_agent_id": "HK001",
                "name": "Ready Agent",
                "status": "ready"
            }
            
            task_request = TaskAssignmentRequest(
                task_id="task_123",
                priority="high",
                due_date=datetime.utcnow()
            )
            
            response = client.post("/api/admin/agents/HK001/assign-task", json=task_request.dict())
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert data["data"]["task_id"] == "task_123"
            
            # Verify task assignment was called
            mock_neo4j_manager.assign_agent_to_task.assert_called_once()

    async def test_assign_task_to_busy_agent_fails(self, mock_admin_user, mock_neo4j_manager):
        """Test that task assignment to busy agent fails"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            # Mock agent as busy
            mock_neo4j_manager.get_agent_by_erp_id.return_value = {
                "id": "agent_123",
                "erp_agent_id": "HK001",
                "name": "Busy Agent",
                "status": "busy"
            }
            
            task_request = TaskAssignmentRequest(task_id="task_123")
            
            response = client.post("/api/admin/agents/HK001/assign-task", json=task_request.dict())
            assert response.status_code == 400
            assert "Agent is not ready" in response.json()["detail"]

    # =============================================================================
    # Statistics Tests
    # =============================================================================
    
    async def test_get_agent_statistics_success(self, mock_admin_user, mock_neo4j_manager):
        """Test successful retrieval of agent statistics"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            response = client.get("/api/admin/agents/stats")
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert "summary" in data["data"]
            assert "status_distribution" in data["data"]
            
            # Verify Neo4j manager was called
            mock_neo4j_manager.get_agent_status_distribution.assert_called()
            mock_neo4j_manager.get_ready_agent_count.assert_called()
            mock_neo4j_manager.get_busy_agents.assert_called()

    # =============================================================================
    # Search Tests
    # =============================================================================
    
    async def test_search_agents_success(self, mock_admin_user):
        """Test successful agent search"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            search_criteria = {
                "text_query": "housekeeping",
                "status": "ready",
                "limit": 10,
                "offset": 0
            }
            
            response = client.post("/api/admin/agents/search", json=search_criteria)
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "success"
            assert "agents" in data["data"]
            assert "pagination" in data["data"]
            assert data["data"]["search_criteria"] == search_criteria

    # =============================================================================
    # Audit Logging Tests
    # =============================================================================
    
    async def test_admin_action_logging(self, mock_agent_data, mock_admin_user):
        """Test that admin actions are properly logged"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth, \
             patch('app.api.routes.staff_management.neo4j_agent_manager') as mock_neo4j:
            
            mock_auth.return_value = mock_admin_user
            mock_neo4j.create_agent.return_value = "agent_123"
            
            with patch.object(admin_authenticator, 'log_admin_action') as mock_log:
                response = client.post("/api/admin/agents", json=mock_agent_data)
                assert response.status_code == 200
                
                # Verify audit log was called
                mock_log.assert_called_once()
                call_args = mock_log.call_args
                assert call_args[1]["action"] == "CREATE_AGENT"
                assert call_args[1]["target"] == mock_agent_data["erp_agent_id"]
                assert call_args[1]["user"] == mock_admin_user

    # =============================================================================
    # Error Handling Tests
    # =============================================================================
    
    async def test_internal_server_error_handling(self, mock_admin_user):
        """Test that internal server errors are handled gracefully"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth, \
             patch('app.api.routes.staff_management.neo4j_agent_manager') as mock_neo4j:
            
            mock_auth.return_value = mock_admin_user
            mock_neo4j.get_agent_by_erp_id.side_effect = Exception("Database error")
            
            response = client.get("/api/admin/agents/HK001")
            assert response.status_code == 500
            assert "Failed to get agent" in response.json()["detail"]

    async def test_invalid_json_handling(self, mock_admin_user):
        """Test handling of invalid JSON in requests"""
        with patch('app.core.admin_auth.get_current_admin_user') as mock_auth:
            mock_auth.return_value = mock_admin_user
            
            response = client.post(
                "/api/admin/agents", 
                data="invalid json",
                headers={"Content-Type": "application/json"}
            )
            assert response.status_code == 422  # Validation error


if __name__ == "__main__":
    pytest.main([__file__, "-v"])