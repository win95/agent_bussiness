# tests/unit/test_admin_controller.py
"""
Unit tests for Admin Agent Controller
Tests core business logic without external dependencies
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta

from agents.admin_agent_controller import admin_agent_controller
from models.domain.admin_agent import (
    AdminAgentCreate, BulkAgentRequest, AgentOperationResult,
    AdminAccessLevel, AgentAgentType
)
from models.domain.agent import AgentPermission, AgentStatus
from agent_skills.skill_definitions import SkillLevel

@pytest.mark.unit
class TestAdminAgentController:
    """Test suite for AdminAgentController"""

    @pytest.fixture
    def mock_dependencies(self):
        """Mock all external dependencies"""
        mock_repo = AsyncMock()
        mock_skills_manager = AsyncMock()
        mock_event_bus = AsyncMock()
        mock_neo4j_manager = AsyncMock()
        
        return {
            "agent_repository": mock_repo,
            "skills_manager": mock_skills_manager,
            "event_bus": mock_event_bus,
            "neo4j_manager": mock_neo4j_manager
        }

    @pytest.fixture
    def sample_admin_data(self):
        """Sample admin agent data for testing"""
        return {
            "name": "Test Admin",
            "email": "admin@test.com",
            "department_codes": ["admin", "management"],
            "metadata": {
                "access_level": "full_access",
                "emergency_override": True
            }
        }

    @pytest.fixture
    def sample_regular_agent_data(self):
        """Sample regular agent data for testing"""
        return {
            "name": "Test Agent",
            "department_codes": ["FD"],
            "permissions": [AgentPermission.READ, AgentPermission.WRITE],
            "staff_details": {
                "employee_id": "EMP001",
                "role": "agent",
                "email": "agent@test.com"
            }
        }

    @pytest.fixture
    def sample_bulk_agent_data(self):
        """Sample bulk agent creation data"""
        return BulkAgentRequest(
            agents=[
                {
                    "name": f"Agent {i}",
                    "department_codes": ["FD"],
                    "permissions": [AgentPermission.READ, AgentPermission.WRITE]
                }
                for i in range(1, 4)
            ],
            transaction=True,
            continue_on_error=False
        )

    # Admin Agent Creation Tests

    @pytest.mark.asyncio
    async def test_create_admin_agent_success(self, mock_dependencies, sample_admin_data):
        """Test successful admin agent creation"""
        # Setup mocks
        mock_dependencies["agent_repository"].create_agent.return_value = AsyncMock(
            id="admin-123",
            name=sample_admin_data["name"],
            group_names=sample_admin_data["department_codes"],
            permissions=[AgentPermission.READ, AgentPermission.WRITE, AgentPermission.DELETE, AgentPermission.ADMIN],
            metadata=sample_admin_data["metadata"],
            status=AgentStatus.READY
        )
        
        mock_dependencies["skills_manager"].assign_skill_to_agent.return_value = {
            "success": True,
            "assignment_id": "skill-123"
        }
        
        # Execute test
        result = await admin_agent_controller.create_admin_agent(**sample_admin_data)
        
        # Assertions
        assert result["success"] is True
        assert result["agent_id"] == "admin-123"
        assert result["skills_count"] > 0
        assert len(result["permissions"]) == 4  # All permissions
        
        # Verify method calls
        mock_dependencies["agent_repository"].create_agent.assert_called_once()
        mock_dependencies["skills_manager"]._assign_all_admin_skills.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_admin_agent_failure(self, mock_dependencies):
        """Test admin agent creation failure"""
        # Setup mock to raise exception
        mock_dependencies["agent_repository"].create_agent.side_effect = Exception("Database error")
        
        # Execute test
        result = await admin_agent_controller.create_admin_agent(
            name="Test Admin",
            department_codes=["admin"]
        )
        
        # Assertions
        assert result["success"] is False
        assert "error" in result

    # Regular Agent Creation Tests

    @pytest.mark.asyncio
    async def test_create_regular_agent_success(self, mock_dependencies, sample_regular_agent_data):
        """Test successful regular agent creation"""
        # Setup mocks
        mock_dependencies["agent_repository"].create_agent.return_value = AsyncMock(
            id="agent-123",
            name=sample_regular_agent_data["name"],
            group_names=sample_regular_agent_data["department_codes"],
            permissions=sample_regular_agent_data["permissions"],
            metadata={},
            status=AgentStatus.READY
        )
        
        # Execute test
        result = await admin_agent_controller.create_agent(**sample_regular_agent_data)
        
        # Assertions
        assert result["success"] is True
        assert result["agent_id"] == "agent-123"
        assert len(result["permissions"]) == 2

    # Agent Update Tests

    @pytest.mark.asyncio
    async def test_update_agent_success(self, mock_dependencies):
        """Test successful agent update"""
        agent_id = "agent-123"
        updates = {
            "name": "Updated Agent Name",
            "status": AgentStatus.BUSY,
            "metadata": {"updated_by": "admin"}
        }
        
        # Setup mocks
        mock_dependencies["agent_repository"].find_by_id.return_value = AsyncMock(
            id=agent_id,
            name="Original Name"
        )
        mock_dependencies["agent_repository"].update_agent.return_value = AsyncMock(
            id=agent_id,
            name=updates["name"],
            status=updates["status"]
        )
        
        # Execute test
        result = await admin_agent_controller.update_agent(agent_id, **updates)
        
        # Assertions
        assert result["success"] is True
        assert result["agent_id"] == agent_id
        assert len(result["updated_fields"]) == 3

    @pytest.mark.asyncio
    async def test_update_agent_not_found(self, mock_dependencies):
        """Test update of non-existent agent"""
        # Setup mock to return None
        mock_dependencies["agent_repository"].find_by_id.return_value = None
        
        # Execute test
        result = await admin_agent_controller.update_agent(
            "non-existent-agent",
            name="Updated Name"
        )
        
        # Assertions
        assert result["success"] is False
        assert "not found" in result["error"].lower()

    # Bulk Operations Tests

    @pytest.mark.asyncio
    async def test_bulk_create_agents_success(self, mock_dependencies, sample_bulk_agent_data):
        """Test successful bulk agent creation"""
        # Setup mocks
        mock_dependencies["agent_repository"].create_agent.side_effect = [
            AsyncMock(id=f"agent-{i}", name=f"Agent {i}")
            for i in range(1, 4)
        ]
        
        # Execute test
        result = await admin_agent_controller.bulk_create_agents(
            sample_bulk_agent_data.agents
        )
        
        # Assertions
        assert result["success"] is True
        assert result["total_requested"] == 3
        assert result["created_count"] == 3
        assert len(result["errors"]) == 0

    @pytest.mark.asyncio
    async def test_bulk_create_agents_partial_failure(self, mock_dependencies):
        """Test bulk agent creation with some failures"""
        # Setup mocks
        created_agents = 0
        def create_agent_side_effect(*args, **kwargs):
            nonlocal created_agents
            created_agents += 1
            if created_agents <= 2:
                return AsyncMock(id=f"agent-{created_agents}")
            else:
                raise Exception("Creation failed")
        
        mock_dependencies["agent_repository"].create_agent.side_effect = create_agent_side_effect
        
        # Execute test
        result = await admin_agent_controller.bulk_create_agents(
            [
                {"name": "Agent 1", "department_codes": ["FD"]},
                {"name": "Agent 2", "department_codes": ["FD"]},
                {"name": "Agent 3", "department_codes": ["FD"]}
            ]
        )
        
        # Assertions
        assert result["success"] is True
        assert result["created_count"] == 2
        assert result["failed_count"] == 1
        assert len(result["errors"]) == 1

    # Skills Management Tests

    @pytest.mark.asyncio
    async def test_assign_all_skills_to_agent_success(self, mock_dependencies):
        """Test successful assignment of all skills to agent"""
        agent_id = "agent-123"
        
        # Setup mocks
        mock_dependencies["skills_manager"].assign_skill_to_agent.return_value = {
            "success": True,
            "assignment_id": "skill-123"
        }
        
        # Mock skill library
        mock_dependencies["skills_manager"].skill_library.skills = {
            "skill1": AsyncMock(),
            "skill2": AsyncMock(),
            "skill3": AsyncMock()
        }
        
        # Execute test
        result = await admin_agent_controller.assign_all_skills_to_agent(agent_id)
        
        # Assertions
        assert result["success"] is True
        assert result["assigned_skills_count"] == 3
        assert result["certified"] is True
        assert result["skill_level"] == SkillLevel.EXPERT

    @pytest.mark.asyncio
    async def test_assign_all_skills_agent_not_found(self, mock_dependencies):
        """Test assignment of all skills to non-existent agent"""
        # Setup mock to return False
        mock_dependencies["skills_manager"].assign_skill_to_agent.return_value = {
            "success": False,
            "error": "Agent not found"
        }
        
        # Execute test
        result = await admin_agent_controller.assign_all_skills_to_agent("non-existent")
        
        # Assertions
        assert result["success"] is False
        assert "error" in result

    # Agent Query Tests

    @pytest.mark.asyncio
    async def test_get_all_agents_success(self, mock_dependencies):
        """Test successful retrieval of all agents"""
        # Setup mocks
        mock_agents = [
            AsyncMock(id="agent-1", name="Agent 1", status="ready"),
            AsyncMock(id="agent-2", name="Agent 2", status="busy"),
            AsyncMock(id="agent-3", name="Agent 3", status="offline")
        ]
        
        mock_dependencies["agent_repository"].find_many.return_value = mock_agents
        mock_dependencies["agent_repository"].count.return_value = 3
        
        # Execute test
        result = await admin_agent_controller.get_all_agents()
        
        # Assertions
        assert result["success"] is True
        assert len(result["agents"]) == 3
        assert result["total_count"] == 3

    @pytest.mark.asyncio
    async def test_get_all_agents_with_filters(self, mock_dependencies):
        """Test agent retrieval with filters"""
        # Setup mocks
        ready_agents = [
            AsyncMock(id="agent-1", name="Agent 1", status="ready")
        ]
        
        mock_dependencies["agent_repository"].find_many.return_value = ready_agents
        mock_dependencies["agent_repository"].count.return_value = 1
        
        # Execute test with status filter
        result = await admin_agent_controller.get_all_agents(
            status=AgentStatus.READY
        )
        
        # Assertions
        assert result["success"] is True
        assert len(result["agents"]) == 1
        assert result["filters"]["status"] == "ready"

    @pytest.mark.asyncio
    async def test_get_agent_details_success(self, mock_dependencies):
        """Test successful retrieval of agent details"""
        agent_id = "agent-123"
        
        # Setup mocks
        mock_agent = AsyncMock(
            id=agent_id,
            name="Test Agent",
            status="ready"
        )
        
        mock_dependencies["agent_repository"].find_by_id.return_value = mock_agent
        mock_dependencies["skills_manager"].get_agent_skills.return_value = {
            "skill1": {"level": "expert"},
            "skill2": {"level": "advanced"}
        }
        mock_dependencies["skills_manager"].calculate_agent_workload.return_value = {
            "agent_id": agent_id,
            "active_tasks_count": 2,
            "workload_score": 45.0
        }
        
        # Execute test
        result = await admin_agent_controller.get_agent_details(agent_id)
        
        # Assertions
        assert result["success"] is True
        assert result["agent"]["id"] == agent_id
        assert "agent_skills" in result
        assert "workload" in result

    # Agent Status Management Tests

    @pytest.mark.asyncio
    async def test_suspend_agent_success(self, mock_dependencies):
        """Test successful agent suspension"""
        agent_id = "agent-123"
        reason = "Performance review"
        
        # Setup mocks
        mock_dependencies["agent_repository"].update_agent.return_value = AsyncMock(
            id=agent_id,
            status=AgentStatus.OFFLINE
        )
        
        # Execute test
        result = await admin_agent_controller.suspend_agent(agent_id, reason)
        
        # Assertions
        assert result["success"] is True
        assert result["agent_id"] == agent_id

    @pytest.mark.asyncio
    async def test_reactivate_agent_success(self, mock_dependencies):
        """Test successful agent reactivation"""
        agent_id = "agent-123"
        
        # Setup mocks
        mock_dependencies["agent_repository"].update_agent.return_value = AsyncMock(
            id=agent_id,
            status=AgentStatus.READY
        )
        
        # Execute test
        result = await admin_agent_controller.reactivate_agent(agent_id)
        
        # Assertions
        assert result["success"] is True
        assert result["agent_id"] == agent_id

    # Permission Management Tests

    @pytest.mark.asyncio
    async def test_set_agent_permissions_success(self, mock_dependencies):
        """Test successful setting of agent permissions"""
        agent_id = "agent-123"
        permissions = [AgentPermission.READ, AgentPermission.WRITE, AgentPermission.ADMIN]
        
        # Setup mocks
        mock_dependencies["agent_repository"].update_agent.return_value = AsyncMock(
            id=agent_id,
            permissions=[p.value for p in permissions]
        )
        
        # Execute test
        result = await admin_agent_controller.set_agent_permissions(agent_id, permissions)
        
        # Assertions
        assert result["success"] is True
        assert result["agent_id"] == agent_id

    # Error Handling Tests

    @pytest.mark.asyncio
    async def test_invalid_agent_id_handling(self, mock_dependencies):
        """Test handling of invalid agent IDs"""
        # Setup mock to raise exception for invalid ID
        mock_dependencies["agent_repository"].find_by_id.side_effect = ValueError("Invalid agent ID")
        
        # Execute test
        result = await admin_agent_controller.get_agent_details("invalid-uuid")
        
        # Assertions
        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_permission_validation(self, mock_dependencies):
        """Test permission validation"""
        agent_id = "agent-123"
        invalid_permissions = ["invalid_permission"]
        
        # Setup mock to raise validation error
        mock_dependencies["agent_repository"].update_agent.side_effect = ValueError("Invalid permission")
        
        # Execute test
        result = await admin_agent_controller.set_agent_permissions(agent_id, invalid_permissions)
        
        # Assertions
        assert result["success"] is False
        assert "error" in result

    # Performance Tests

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_bulk_operation_performance(self, mock_dependencies):
        """Test performance of bulk operations"""
        import time
        
        # Setup mocks for performance testing
        def create_agent_side_effect(*args, **kwargs):
            # Simulate processing time
            time.sleep(0.01)  # 10ms delay
            return AsyncMock(id=f"agent-{time.time()}")
        
        mock_dependencies["agent_repository"].create_agent.side_effect = create_agent_side_effect
        
        # Execute and time performance
        start_time = time.time()
        result = await admin_agent_controller.bulk_create_agents([
            {"name": f"Agent {i}", "department_codes": ["FD"]}
            for i in range(1, 100)  # Test with 100 agents
        ])
        end_time = time.time()
        duration = end_time - start_time
        
        # Assertions
        assert result["success"] is True
        assert result["created_count"] == 99  # One should fail
        assert duration < 5.0  # Should complete within 5 seconds
        
        # Performance assertion
        assert duration < 5.0, f"Bulk operation took too long: {duration}s"

    @pytest.mark.asyncio
    async def test_concurrent_operations(self, mock_dependencies):
        """Test concurrent operations handling"""
        # Setup mocks
        def create_agent_side_effect(*args, **kwargs):
            # Simulate concurrent access
            time.sleep(0.005)
            return AsyncMock(id=f"agent-{time.time()}")
        
        mock_dependencies["agent_repository"].create_agent.side_effect = create_agent_side_effect
        
        # Execute multiple concurrent operations
        tasks = [
            admin_agent_controller.create_agent(
                name=f"Concurrent Agent {i}",
                department_codes=["FD"]
            )
            for i in range(1, 10)
        ]
        
        # Execute concurrently
        results = await asyncio.gather(*tasks)
        
        # Assertions
        assert len(results) == 10
        assert all(result["success"] for result in results)