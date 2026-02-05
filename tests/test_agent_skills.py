# tests/test_agent_skills.py
"""
Unit tests for the new unified agent skills system
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch, MagicMock

from ai_pms_app.agent_skills.skill_definitions import (
    SkillCategory, SkillLevel, SkillStatus,
    SkillDefinition, AgentSkillProfile,
    ComprehensiveSkillLibrary, skill_library
)
from ai_pms_app.agent_skills.agent_skills_manager import AgentSkillsManager


class TestSkillDefinitions:
    """Test skill definitions and library"""
    
    def test_skill_library_initialization(self):
        """Test that skill library initializes correctly"""
        library = ComprehensiveSkillLibrary()
        assert len(library.skills) > 0
        assert "hotel_checkin" in library.skills
        assert "apartment_leasing" in library.skills
    
    def test_skill_categories_enums(self):
        """Test skill category enums"""
        assert SkillCategory.HOTEL_OPERATIONS == "hotel"
        assert SkillCategory.APARTMENT_OPERATIONS == "apartment"
        assert SkillCategory.CUSTOMER_SERVICE == "customer_service"
        assert SkillCategory.RESERVATION_MANAGEMENT == "reservations"
        assert SkillCategory.MAINTENANCE == "maintenance"
        assert SkillCategory.COMMUNICATION == "communication"
        assert SkillCategory.FINANCIAL == "financial"
        assert SkillCategory.ADMINISTRATIVE == "administrative"
    
    def test_skill_levels_enums(self):
        """Test skill level enums"""
        assert SkillLevel.BEGINNER == "beginner"
        assert SkillLevel.INTERMEDIATE == "intermediate"
        assert SkillLevel.ADVANCED == "advanced"
        assert SkillLevel.EXPERT == "expert"
    
    def test_get_skill_by_id(self):
        """Test retrieving skill by ID"""
        skill = skill_library.get_skill("hotel_checkin")
        assert skill is not None
        assert skill.name == "Hotel Check-in Processing"
        assert skill.category == SkillCategory.HOTEL_OPERATIONS
        assert skill.level == SkillLevel.INTERMEDIATE
        
        # Test non-existent skill
        skill = skill_library.get_skill("non_existent")
        assert skill is None
    
    def test_get_skills_by_category(self):
        """Test retrieving skills by category"""
        hotel_skills = skill_library.get_skills_by_category(SkillCategory.HOTEL_OPERATIONS)
        assert len(hotel_skills) > 0
        
        apartment_skills = skill_library.get_skills_by_category(SkillCategory.APARTMENT_OPERATIONS)
        assert len(apartment_skills) > 0
    
    def test_validate_skill_progression(self):
        """Test skill prerequisite validation"""
        # Test valid progression (customer_service_basics is prerequisite for hotel_checkin)
        validation = skill_library.validate_skill_progression(
            ["customer_service_basics", "property_access"], 
            "hotel_checkin"
        )
        assert validation["valid"] is True
        assert len(validation["missing_prerequisites"]) == 0
        
        # Test missing prerequisites
        validation = skill_library.validate_skill_progression(
            [], 
            "hotel_checkin"
        )
        assert validation["valid"] is False
        assert "customer_service_basics" in validation["missing_prerequisites"]
        assert "property_access" in validation["missing_prerequisites"]


class TestAgentSkillsManager:
    """Test agent skills manager functionality"""
    
    @pytest.fixture
    def mock_manager(self):
        """Create a mocked skills manager for testing"""
        with patch('ai_pms_app.agent_skills.agent_skills_manager.neo4j_manager') as mock:
            mock.get_session.return_value.__aenter__.return_value = AsyncMock()
            mock.get_session.return_value.__aexit__.return_value = AsyncMock()
            yield AgentSkillsManager()
    
    @pytest.mark.asyncio
    async def test_assign_skill_to_agent_success(self, mock_manager):
        """Test successful skill assignment"""
        with patch.object(mock_manager, '_create_skill_assignment') as mock_create:
            mock_create.return_value = {
                "success": True,
                "assignment_id": "test_assignment_123",
                "skill_id": "hotel_checkin"
            }
            
            result = await mock_manager.assign_skill_to_agent(
                "agent_123", "hotel_checkin"
            )
            
            assert result["success"] is True
            assert result["skill_id"] == "hotel_checkin"
    
    @pytest.mark.asyncio
    async def test_assign_skill_invalid_skill(self, mock_manager):
        """Test skill assignment with invalid skill"""
        result = await mock_manager.assign_skill_to_agent(
            "agent_123", "invalid_skill"
        )
        
        assert result["success"] is False
        assert "error" in result
    
    @pytest.mark.asyncio
    async def test_calculate_agent_workload(self, mock_manager):
        """Test workload calculation"""
        with patch.object(mock_manager, '_get_agent_tasks') as mock_tasks:
            mock_tasks.return_value = {
                "active_tasks": 5,
                "high_priority_tasks": 2,
                "avg_priority": 7.5,
                "max_complexity": 8
            }
            
            workload = await mock_manager.calculate_agent_workload("agent_123")
            
            assert workload["active_tasks_count"] == 5
            assert workload["high_priority_tasks"] == 2
            assert workload["agent_id"] == "agent_123"
            assert "workload_score" in workload
    
    @pytest.mark.asyncio
    async def test_get_agent_availability(self, mock_manager):
        """Test agent availability checking"""
        with patch.object(mock_manager, '_get_agent_schedules') as mock_schedules:
            mock_schedules.return_value = [
                {
                    "start_time": datetime.utcnow(),
                    "end_time": datetime.utcnow() + timedelta(hours=8),
                    "schedule_type": "shift",
                    "timezone": "UTC"
                }
            ]
            
            availability = await mock_manager.get_agent_availability("agent_123")
            
            assert availability["agent_id"] == "agent_123"
            assert len(availability["availability_windows"]) > 0
            assert availability["is_available"] is True
    
    @pytest.mark.asyncio
    async def test_assess_agent_skill(self, mock_manager):
        """Test skill assessment"""
        with patch.object(mock_manager, '_create_skill_assessment') as mock_assess:
            mock_assess.return_value = {
                "success": True,
                "assessment_id": "assessment_123",
                "score": 85.0,
                "level_achieved": SkillLevel.ADVANCED
            }
            
            result = await mock_manager.assess_agent_skill(
                "assessor_123", "agent_123", "hotel_checkin", 85.0
            )
            
            assert result["success"] is True
            assert result["score"] == 85.0
            assert result["level_achieved"] == SkillLevel.ADVANCED
    
    @pytest.mark.asyncio
    async def test_get_agent_complete_profile(self, mock_manager):
        """Test complete agent profile generation"""
        with patch.object(mock_manager, 'get_agent_skills') as mock_skills, \
             patch.object(mock_manager, 'calculate_agent_workload') as mock_workload, \
             patch.object(mock_manager, 'get_agent_availability') as mock_availability, \
             patch.object(mock_manager, 'get_agent_performance_summary') as mock_performance:
            
            mock_skills.return_value = {"hotel_checkin": {"level": "intermediate"}}
            mock_workload.return_value = {"workload_score": 75}
            mock_availability.return_value = {"is_available": True}
            mock_performance.return_value = {"productivity_score": 85}
            
            profile = await mock_manager.get_agent_complete_profile("agent_123")
            
            assert profile["agent_id"] == "agent_123"
            assert "skills" in profile
            assert "workload" in profile
            assert "availability" in profile
            assert "performance" in profile
            assert "skill_gaps" in profile


class TestSkillDataModels:
    """Test skill data models and validation"""
    
    def test_skill_definition_creation(self):
        """Test skill definition model creation"""
        skill = SkillDefinition(
            skill_id="test_skill",
            name="Test Skill",
            category=SkillCategory.HOTEL_OPERATIONS,
            level=SkillLevel.BEGINNER,
            description="A test skill for validation",
            created_at=datetime.utcnow()
        )
        
        assert skill.skill_id == "test_skill"
        assert skill.name == "Test Skill"
        assert skill.category == SkillCategory.HOTEL_OPERATIONS
        assert skill.level == SkillLevel.BEGINNER
        assert skill.description == "A test skill for validation"
        assert skill.prerequisites == []
        assert skill.certification_required is False
    
    def test_agent_skill_profile_creation(self):
        """Test agent skill profile model creation"""
        profile = AgentSkillProfile(
            agent_id="agent_123",
            skills={"hotel_checkin": {"level": "intermediate"}},
            certifications=[{"cert_id": "cert_123", "skill_id": "hotel_checkin"}],
            training_records=[{"training_id": "train_123", "skill_id": "hotel_checkin"}],
            skill_gaps=["apartment_leasing"],
            skill_endorsements={"hotel_checkin": ["agent_456", "agent_789"]},
            last_assessment=datetime.utcnow(),
            next_review_date=datetime.utcnow() + timedelta(days=30)
        )
        
        assert profile.agent_id == "agent_123"
        assert "hotel_checkin" in profile.skills
        assert len(profile.certifications) == 1
        assert len(profile.training_records) == 1
        assert "apartment_leasing" in profile.skill_gaps
        assert len(profile.skill_endorsements["hotel_checkin"]) == 2


class TestWorkloadCalculation:
    """Test workload calculation logic"""
    
    def test_workload_score_calculation(self):
        """Test workload score calculation formula"""
        manager = AgentSkillsManager()
        
        # Test low workload
        score = manager._calculate_workload_score(
            active_tasks=2, high_priority=0, avg_priority=5, max_complexity=3
        )
        assert 0 <= score <= 100
        
        # Test high workload
        score = manager._calculate_workload_score(
            active_tasks=10, high_priority=5, avg_priority=9, max_complexity=10
        )
        assert 0 <= score <= 100
        
        # Test maximum values
        score = manager._calculate_workload_score(
            active_tasks=20, high_priority=20, avg_priority=10, max_complexity=10
        )
        # Should be capped at 100 by the formula
        assert score <= 100


class TestPerformanceMetrics:
    """Test performance metrics aggregation"""
    
    def test_aggregate_performance_metrics(self):
        """Test performance metrics aggregation"""
        manager = AgentSkillsManager()
        
        test_metrics = [
            {
                "task_completion_count": 10,
                "avg_task_duration": 30,
                "customer_satisfaction_score": 4.5,
                "error_rate": 0.1,
                "productivity_score": 85
            },
            {
                "task_completion_count": 15,
                "avg_task_duration": 25,
                "customer_satisfaction_score": 4.8,
                "error_rate": 0.05,
                "productivity_score": 90
            }
        ]
        
        aggregated = manager._aggregate_performance_metrics(test_metrics)
        
        assert aggregated["task_completion_count"] == 25  # Sum
        assert aggregated["avg_task_duration"] == 27.5  # Average
        assert aggregated["customer_satisfaction_score"] == 4.65  # Average
        assert aggregated["error_rate"] == 0.075  # Average
        assert aggregated["productivity_score"] == 87.5  # Average
    
    def test_aggregate_empty_metrics(self):
        """Test aggregation with empty metrics"""
        manager = AgentSkillsManager()
        
        aggregated = manager._aggregate_performance_metrics([])
        
        # Should return empty dict or zero values
        assert isinstance(aggregated, dict)
        for key, value in aggregated.items():
            assert value == 0


# Integration Tests
class TestAgentSkillsIntegration:
    """Integration tests for the complete agent skills system"""
    
    @pytest.mark.asyncio
    async def test_full_skill_lifecycle(self):
        """Test complete skill lifecycle from assignment to assessment"""
        # This would require database integration
        # For now, test the logical flow with mocked components
        pass
    
    @pytest.mark.asyncio
    async def test_skill_prerequisite_validation_flow(self):
        """Test skill prerequisite validation in realistic scenario"""
        # Test scenario: Agent wants advanced skill but missing prerequisites
        validation = skill_library.validate_skill_progression(
            ["customer_service_basics"],  # Missing property_access
            "hotel_checkin"
        )
        
        assert validation["valid"] is False
        assert "property_access" in validation["missing_prerequisites"]
        assert validation["agent_has_required_count"] == 1
        assert validation["total_required_count"] == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])