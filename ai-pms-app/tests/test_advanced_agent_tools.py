"""
Test Suite for Advanced Agent Tools

Comprehensive tests for the new agent management tools including:
- Agent Schedule Tool
- Agent Workload Tool  
- Agent Skills Tool
- Agent Performance Tool
- Agent Communication Tool
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any

from business_tools.agent_schedule_tool import (
    AgentScheduleTool,
    ShiftTemplate,
    TimeOffRequest,
    ShiftSchedule
)
from business_tools.agent_workload_tool import (
    AgentWorkloadTool,
    WorkloadMetrics,
    TaskDistribution
)
from business_tools.agent_skills_tool import (
    AgentSkillsTool,
    SkillDefinition,
    AgentSkillLevel
)
from business_tools.agent_performance_tool import (
    AgentPerformanceAnalyticsTool,
    PerformanceMetrics,
    PerformanceReport
)
from business_tools.agent_communication_tool import (
    AgentCommunicationTool,
    AgentMessage,
    CommunicationGroup,
    MessageType,
    MessagePriority
)


class TestAgentScheduleTool:
    """Test cases for Agent Schedule Tool"""
    
    @pytest.fixture
    def schedule_tool(self):
        """Create schedule tool instance"""
        return AgentScheduleTool()
    
    @pytest.fixture
    def sample_shift_template(self):
        """Create a sample shift template"""
        return ShiftTemplate(
            template_id="shift_morning",
            name="Morning Shift",
            description="Standard morning shift",
            start_time="08:00",
            end_time="16:00",
            days_of_week=["monday", "tuesday", "wednesday", "thursday", "friday"],
            required_skills=[],
            max_concurrent_agents=5,
            is_active=True,
            created_by="admin"
        )
    
    def test_create_shift_template(self, schedule_tool, sample_shift_template):
        """Test creating a shift template"""
        async def run_test():
            result = await schedule_tool.create_shift_template(sample_shift_template)
            assert result.template_id == "shift_morning"
            assert result.name == "Morning Shift"
            assert result.is_active is True
        
        asyncio.run(run_test())
    
    def test_generate_schedule(self, schedule_tool):
        """Test generating a schedule from templates"""
        async def run_test():
            schedule = await schedule_tool.generate_schedule(
                start_date=datetime.utcnow().date(),
                end_date=(datetime.utcnow() + timedelta(days=7)).date(),
                agent_ids=["agent1", "agent2"]
            )
            assert len(schedule.shifts) >= 0
            assert schedule.schedule_id is not None
        
        asyncio.run(run_test())
    
    def test_request_time_off(self, schedule_tool):
        """Test requesting time off"""
        async def run_test():
            request = await schedule_tool.request_time_off(
                agent_id="agent1",
                start_date=datetime.utcnow() + timedelta(days=5),
                end_date=datetime.utcnow() + timedelta(days=7),
                reason="vacation",
                request_type="full_day"
            )
            assert request.agent_id == "agent1"
            assert request.status == "pending"
        
        asyncio.run(run_test())


class TestAgentWorkloadTool:
    """Test cases for Agent Workload Tool"""
    
    @pytest.fixture
    def workload_tool(self):
        """Create workload tool instance"""
        return AgentWorkloadTool()
    
    def test_calculate_workload_metrics(self, workload_tool):
        """Test calculating workload metrics for an agent"""
        async def run_test():
            metrics = await workload_tool.calculate_workload_metrics(
                agent_id="agent1",
                period_hours=24
            )
            assert metrics.agent_id == "agent1"
            assert isinstance(metrics.total_tasks, int)
            assert metrics.avg_task_duration >= 0
        
        asyncio.run(run_test())
    
    def test_balance_workload(self, workload_tool):
        """Test workload balancing across agents"""
        async def run_test():
            distribution = await workload_tool.balance_workload(
                agent_ids=["agent1", "agent2", "agent3"],
                target_utilization=0.8
            )
            assert len(distribution.recommended_assignments) >= 0
            assert distribution.target_utilization == 0.8
        
        asyncio.run(run_test())
    
    def test_detect_overload(self, workload_tool):
        """Test detecting overloaded agents"""
        async def run_test():
            overloaded = await workload_tool.detect_overloaded_agents(
                threshold=0.9,
                time_window_hours=8
            )
            assert isinstance(overloaded, list)
        
        asyncio.run(run_test())


class TestAgentSkillsTool:
    """Test cases for Agent Skills Tool"""
    
    @pytest.fixture
    def skills_tool(self):
        """Create skills tool instance"""
        return AgentSkillsTool()
    
    @pytest.fixture
    def sample_skill(self):
        """Create a sample skill definition"""
        return SkillDefinition(
            skill_id="customer_service",
            name="Customer Service",
            description="Handling customer inquiries and support",
            category="service",
            skill_levels=["beginner", "intermediate", "advanced", "expert"],
            required_certifications=["customer_service_cert"],
            created_by="admin"
        )
    
    def test_create_skill(self, skills_tool, sample_skill):
        """Test creating a new skill"""
        async def run_test():
            skill = await skills_tool.create_skill(sample_skill)
            assert skill.skill_id == "customer_service"
            assert skill.name == "Customer Service"
            assert len(skill.skill_levels) == 4
        
        asyncio.run(run_test())
    
    def test_assign_skill(self, skills_tool):
        """Test assigning a skill to an agent"""
        async def run_test():
            assignment = await skills_tool.assign_skill_to_agent(
                agent_id="agent1",
                skill_id="customer_service",
                level="intermediate",
                assigned_by="manager"
            )
            assert assignment.agent_id == "agent1"
            assert assignment.skill_id == "customer_service"
            assert assignment.level == "intermediate"
        
        asyncio.run(run_test())
    
    def test_assess_skill_level(self, skills_tool):
        """Test assessing an agent's skill level"""
        async def run_test():
            assessment = await skills_tool.assess_skill_level(
                agent_id="agent1",
                skill_id="customer_service",
                assessment_type="practical_exam",
                assessor_id="trainer"
            )
            assert assessment.agent_id == "agent1"
            assert assessment.skill_id == "customer_service"
        
        asyncio.run(run_test())
    
    def test_find_agents_by_skill(self, skills_tool):
        """Test finding agents by skill requirements"""
        async def run_test():
            agents = await skills_tool.find_agents_by_skill(
                skill_id="customer_service",
                min_level="intermediate",
                availability_only=True
            )
            assert isinstance(agents, list)
        
        asyncio.run(run_test())


class TestAgentPerformanceTool:
    """Test cases for Agent Performance Tool"""
    
    @pytest.fixture
    def performance_tool(self):
        """Create performance tool instance"""
        return AgentPerformanceAnalyticsTool()
    
    def test_generate_agent_metrics(self, performance_tool):
        """Test generating performance metrics for an agent"""
        async def run_test():
            metrics = await performance_tool.generate_agent_metrics(
                agent_id="agent1",
                period="weekly"
            )
            assert metrics.agent_id == "agent1"
            assert metrics.period.value == "weekly"
            assert len(metrics.metrics) > 0
        
        asyncio.run(run_test())
    
    def test_generate_performance_report(self, performance_tool):
        """Test generating a comprehensive performance report"""
        async def run_test():
            report = await performance_tool.generate_performance_report(
                agent_id="agent1",
                period="weekly",
                include_recommendations=True
            )
            assert report.agent_id == "agent1"
            assert len(report.insights) > 0
            assert len(report.recommendations) > 0
        
        asyncio.run(run_test())
    
    def test_track_goal_progress(self, performance_tool):
        """Test tracking progress towards performance goals"""
        async def run_test():
            progress = await performance_tool.track_goal_progress(
                agent_id="agent1",
                goal_type="task_completion_rate",
                target_value=95.0
            )
            assert progress["agent_id"] == "agent1"
            assert progress["target_value"] == 95.0
            assert "progress_percentage" in progress
        
        asyncio.run(run_test())
    
    def test_compare_agent_performance(self, performance_tool):
        """Test comparing performance across multiple agents"""
        async def run_test():
            comparison = await performance_tool.compare_agent_performance(
                agent_ids=["agent1", "agent2"],
                period="weekly"
            )
            assert "comparison" in comparison
            assert len(comparison["comparison"]) == 2
        
        asyncio.run(run_test())


class TestAgentCommunicationTool:
    """Test cases for Agent Communication Tool"""
    
    @pytest.fixture
    def communication_tool(self):
        """Create communication tool instance"""
        return AgentCommunicationTool()
    
    def test_send_direct_message(self, communication_tool):
        """Test sending a direct message between agents"""
        async def run_test():
            message = await communication_tool.send_message(
                sender_id="agent1",
                message_type=MessageType.DIRECT,
                content="Hello, can you help with this task?",
                recipient_id="agent2",
                priority=MessagePriority.NORMAL
            )
            assert message.sender_id == "agent1"
            assert message.recipient_id == "agent2"
            assert message.message_type == MessageType.DIRECT
        
        asyncio.run(run_test())
    
    def test_send_group_message(self, communication_tool):
        """Test sending a message to a group"""
        async def run_test():
            message = await communication_tool.send_message(
                sender_id="manager",
                message_type=MessageType.GROUP,
                content="Team meeting at 3 PM",
                group_id="team_group",
                priority=MessagePriority.HIGH
            )
            assert message.sender_id == "manager"
            assert message.group_id == "team_group"
            assert message.message_type == MessageType.GROUP
        
        asyncio.run(run_test())
    
    def test_create_communication_group(self, communication_tool):
        """Test creating a communication group"""
        async def run_test():
            group = await communication_tool.create_communication_group(
                group_name="Front Desk Team",
                creator_id="manager",
                member_ids=["agent1", "agent2", "agent3"],
                description="Front desk operations team"
            )
            assert group.group_name == "Front Desk Team"
            assert group.created_by == "manager"
            assert len(group.member_ids) == 4  # 3 members + creator
        
        asyncio.run(run_test())
    
    def test_get_agent_messages(self, communication_tool):
        """Test retrieving messages for an agent"""
        async def run_test():
            messages = await communication_tool.get_agent_messages(
                agent_id="agent1",
                limit=10
            )
            assert isinstance(messages, list)
            assert len(messages) <= 10
        
        asyncio.run(run_test())
    
    def test_mark_message_read(self, communication_tool):
        """Test marking a message as read"""
        async def run_test():
            success = await communication_tool.mark_message_read(
                message_id="msg_123",
                agent_id="agent1"
            )
            assert isinstance(success, bool)
        
        asyncio.run(run_test())


class TestToolIntegration:
    """Test integration between agent tools"""
    
    def test_workflow_integration(self):
        """Test how tools work together in a workflow"""
        async def run_test():
            # Initialize tools
            schedule_tool = AgentScheduleTool()
            workload_tool = AgentWorkloadTool()
            skills_tool = AgentSkillsTool()
            performance_tool = AgentPerformanceAnalyticsTool()
            
            # Test integrated workflow
            # 1. Check agent availability (schedule)
            # 2. Check current workload
            # 3. Check required skills
            # 4. Get performance metrics
            
            agent_id = "agent1"
            
            # Get schedule info
            schedule = await schedule_tool.get_agent_schedule(
                agent_id=agent_id,
                start_date=datetime.utcnow().date(),
                end_date=(datetime.utcnow() + timedelta(days=1)).date()
            )
            
            # Get workload metrics
            workload = await workload_tool.calculate_workload_metrics(
                agent_id=agent_id,
                period_hours=24
            )
            
            # Get agent skills
            skills = await skills_tool.get_agent_skills(agent_id=agent_id)
            
            # Get performance metrics
            performance = await performance_tool.generate_agent_metrics(
                agent_id=agent_id,
                period="daily"
            )
            
            # Verify integration works
            assert schedule is not None
            assert workload is not None
            assert skills is not None
            assert performance is not None
            
            # All tools should work with the same agent_id
            assert schedule.agent_id == agent_id
            assert workload.agent_id == agent_id
            assert all(skill.agent_id == agent_id for skill in skills)
            assert performance.agent_id == agent_id
        
        asyncio.run(run_test())


# Pytest configuration and fixtures
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(autouse=True)
def setup_neo4j():
    """Setup Neo4j test environment"""
    # This would set up test database connections
    # For now, we'll mock the database operations
    yield
    # Cleanup after tests


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])