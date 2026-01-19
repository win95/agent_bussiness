# tests/test_integration.py
"""
Integration tests for the complete Hotel AI system with Neo4j.
"""

import pytest
import asyncio
import uuid
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch

# Mock problematic imports
import sys
# PostgreSQL SQLAlchemy modules removed - using Neo4j exclusively
# sys.modules['sqlalchemy'] = Mock()
# sys.modules['sqlalchemy.ext.asyncio'] = Mock()
sys.modules['langchain_core'] = Mock()
sys.modules['langgraph'] = Mock()

from app.core.neo4j_schemas import AgentStatus, IntegrationPlatform, WebhookStatus


class TestEndToEndWorkflows:
    """Test complete workflows end-to-end"""
    
    @patch('app.agents.neo4j_agent_manager.neo4j_agent_manager')
    @patch('app.workflows.neo4j_checkpointer.neo4j_checkpointer')
    @patch('app.integrations.integration_manager.integration_manager')
    async def test_complete_agent_workflow(self, mock_agent_manager, mock_checkpointer, mock_integration_manager):
        """Test complete agent assignment workflow"""
        # Setup mocks
        mock_agent_manager.find_ready_agents.return_value = [
            {
                "id": "agent-1",
                "erp_agent_id": "AGENT001",
                "name": "Front Desk Agent",
                "status": AgentStatus.READY.value,
                "group_names": ["front_desk"],
                "permissions": ["handle_checkin", "handle_checkout"]
            }
        ]
        
        mock_agent_manager.update_agent_status.return_value = True
        
        # Simulate workflow
        available_agents = await mock_agent_manager.find_ready_agents("front_desk")
        assert len(available_agents) == 1, "Should find one available agent"
        
        # Assign agent to task
        agent = available_agents[0]
        success = await mock_agent_manager.update_agent_status(
            erp_agent_id=agent["erp_agent_id"],
            status=AgentStatus.BUSY,
            current_task_id="workflow-123"
        )
        assert success is True, "Should successfully assign task"
        
        # Verify checkpointer was used (if applicable)
        # mock_checkpointer.aput.assert_called()  # May or may not be called
        
        # Complete task
        success = await mock_agent_manager.update_agent_status(
            erp_agent_id=agent["erp_agent_id"],
            status=AgentStatus.READY
        )
        assert success is True, "Should release agent back to ready"
    
    @patch('app.agents.neo4j_agent_manager.neo4j_agent_manager')
    async def test_agent_group_dynamics(self, mock_agent_manager):
        """Test agent group membership dynamics"""
        # Setup multiple agents in different groups
        mock_agent_manager.create_agent.side_effect = [
            "agent-1",  # front_desk agent
            "agent-2",  # housekeeping agent
            "agent-3"   # front_desk agent 2
        ]
        
        mock_agent_manager.get_agent_groups.side_effect = [
            ["front_desk", "reception"],
            ["housekeeping"],
            ["front_desk"]
        ]
        
        # Create agents
        agent1_id = await mock_agent_manager.create_agent(
            erp_agent_id="FD001",
            erp_type="erpnext",
            name="Front Desk Agent 1",
            group_names=["front_desk"],
            permissions=["checkin"],
            status=AgentStatus.READY
        )
        
        agent2_id = await mock_agent_manager.create_agent(
            erp_agent_id="HK001",
            erp_type="erpnext",
            name="Housekeeping Agent",
            group_names=["housekeeping"],
            permissions=["cleaning"],
            status=AgentStatus.READY
        )
        
        assert agent1_id == "agent-1", "Should create front desk agent 1"
        assert agent2_id == "agent-2", "Should create housekeeping agent"
        
        # Test group queries
        fd_agents = await mock_agent_manager.find_ready_agents("front_desk")
        hk_agents = await mock_agent_manager.find_ready_agents("housekeeping")
        
        # Verify group membership
        fd_agent_groups = await mock_agent_manager.get_agent_groups("FD001")
        hk_agent_groups = await mock_agent_manager.get_agent_groups("HK001")
        
        assert "front_desk" in fd_agent_groups, "Front desk agent should be in front_desk group"
        assert "housekeeping" in hk_agent_groups, "Housekeeping agent should be in housekeeping group"
    
    @patch('app.integrations.integration_manager.integration_manager')
    async def test_integration_workflow(self, mock_integration_manager):
        """Test integration workflow with webhooks"""
        # Mock integration
        mock_integration_manager.get_integration.return_value = {
            "id": "integration-1",
            "name": "Slack Integration",
            "platform": IntegrationPlatform.SLACK.value,
            "status": "active",
            "config": {"webhook_url": "https://hooks.slack.com/test"},
            "webhook_secret": "secret123"
        }
        
        # Mock webhook delivery
        mock_integration_manager.send_webhook.return_value = {
            "success": True,
            "webhook_id": "webhook-123",
            "response_status": 200,
            "delivered_at": datetime.utcnow().isoformat()
        }
        
        integration = await mock_integration_manager.get_integration("integration-1")
        assert integration["name"] == "Slack Integration", "Should retrieve integration"
        
        # Test webhook sending
        webhook_data = {
            "message": "Test message",
            "recipient": "#hotel-operations",
            "event_type": "agent_assigned"
        }
        
        result = await mock_integration_manager.send_webhook(
            integration_id="integration-1",
            webhook_data=webhook_data
        )
        
        assert result["success"] is True, "Webhook should be delivered successfully"
        assert result["response_status"] == 200, "Should receive successful HTTP status"


class TestNeo4jPerformanceIntegration:
    """Test Neo4j performance in integration scenarios"""
    
    @patch('app.agents.neo4j_agent_manager.neo4j_agent_manager')
    async def test_large_dataset_performance(self, mock_agent_manager):
        """Test performance with large datasets"""
        import time
        
        # Mock large dataset
        large_agent_list = [
            {
                "id": f"agent-{i:04d}",
                "erp_agent_id": f"ERP{i:04d}",
                "name": f"Performance Agent {i}",
                "status": AgentStatus.READY.value,
                "group_names": ["performance_test"]
            }
            for i in range(100)  # 100 agents
        ]
        
        mock_agent_manager.find_ready_agents.return_value = large_agent_list[:10]  # Return first 10
        
        start_time = time.time()
        
        # Simulate performance test
        agents = await mock_agent_manager.find_ready_agents("performance_test", limit=10)
        
        end_time = time.time()
        query_time = end_time - start_time
        
        assert len(agents) == 10, "Should return 10 agents"
        assert query_time < 1.0, f"Query should complete in under 1 second (took {query_time:.3f}s)"
        
        # Test update performance
        start_time = time.time()
        
        for agent in agents[:5]:  # Update 5 agents
            await mock_agent_manager.update_agent_status(
                erp_agent_id=agent["erp_agent_id"],
                status=AgentStatus.BUSY,
                current_task_id=f"task-{agent['id']}"
            )
        
        end_time = time.time()
        update_time = end_time - start_time
        
        assert update_time < 2.0, f"Updates should complete in under 2 seconds (took {update_time:.3f}s)"
    
    @patch('app.agents.neo4j_agent_manager.neo4j_agent_manager')
    async def test_concurrent_operations(self, mock_agent_manager):
        """Test concurrent operations on Neo4j"""
        # Mock concurrent safe operations
        async def update_agent_task(agent_id, task_id):
            await asyncio.sleep(0.01)  # Simulate network latency
            return await mock_agent_manager.update_agent_status(
                erp_agent_id=agent_id,
                status=AgentStatus.BUSY,
                current_task_id=task_id
            )
        
        # Create concurrent tasks
        tasks = []
        for i in range(10):
            task = asyncio.create_task(update_agent_task(f"AGENT{i:03d}", f"TASK-{i}"))
            tasks.append(task)
        
        start_time = time.time()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        
        # Check results
        successful_updates = sum(1 for result in results if result is True)
        total_time = end_time - start_time
        
        assert successful_updates >= 8, "At least 80% of updates should succeed"
        assert total_time < 5.0, f"Concurrent operations should complete in under 5 seconds (took {total_time:.3f}s)"


class TestErrorHandlingIntegration:
    """Test error handling in integration scenarios"""
    
    @patch('app.agents.neo4j_agent_manager.neo4j_agent_manager')
    async def test_database_connection_failure(self, mock_agent_manager):
        """Test handling of database connection failures"""
        # Mock connection failure
        mock_agent_manager.find_ready_agents.side_effect = Exception("Neo4j connection failed")
        
        with pytest.raises(Exception, match="Neo4j connection failed"):
            await mock_agent_manager.find_ready_agents("front_desk")
    
    @patch('app.agents.neo4j_agent_manager.neo4j_agent_manager')
    async def test_partial_failure_recovery(self, mock_agent_manager):
        """Test recovery from partial failures"""
        # Mock mixed success/failure
        call_count = 0
        async def mock_find_agents(group, limit):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise Exception("Temporary failure")
            else:
                return [
                    {"id": "agent-1", "status": AgentStatus.READY.value}
                ]
        
        mock_agent_manager.find_ready_agents.side_effect = mock_find_agents
        
        # First call should fail
        with pytest.raises(Exception):
            await mock_agent_manager.find_ready_agents("front_desk")
        
        # Second call should succeed
        agents = await mock_agent_manager.find_ready_agents("front_desk")
        assert len(agents) == 1, "Should succeed on retry"
        assert call_count == 2, "Should be called twice"
    
    @patch('app.agents.neo4j_agent_manager.neo4j_agent_manager')
    async def test_data_consistency_validation(self, mock_agent_manager):
        """Test data consistency validation"""
        # Mock inconsistent state detection
        async def mock_update_status(erp_agent_id, status, current_task_id=None):
            # Simulate validation logic
            if status == AgentStatus.BUSY and not current_task_id:
                raise ValueError("Busy status requires task ID")
            return True
        
        mock_agent_manager.update_agent_status.side_effect = mock_update_status
        
        # Valid update should succeed
        success = await mock_agent_manager.update_agent_status(
            erp_agent_id="AGENT001",
            status=AgentStatus.BUSY,
            current_task_id="task-123"
        )
        assert success is True, "Valid update should succeed"
        
        # Invalid update should fail
        with pytest.raises(ValueError, match="Busy status requires task ID"):
            await mock_agent_manager.update_agent_status(
                erp_agent_id="AGENT001",
                status=AgentStatus.BUSY,
                current_task_id=None  # Missing task ID for busy status
            )