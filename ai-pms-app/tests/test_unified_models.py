"""
Test Suite for Unified Models Architecture
Tests all models in the unified structure to ensure proper functionality.
"""
import pytest
from datetime import datetime, date
from typing import Dict, Any

# Test all core business models
from models.core.staff import (
    Employee, Department, DepartmentType, EmploymentStatus,
    create_housekeeping_employee, create_fb_employee, create_front_office_employee
)
from models.core.guest import Guest, GuestStatus, GuestType
from models.core.room import Room, RoomStatus, RoomType

# Test API models
from models.api.dynamic import (
    DynamicRequest, OpenAIRequest, OpenAIResponse, ResumeRequest
)

# Test integration models
from models.integration.platforms import (
    Integration, IntegrationPlatform, IntegrationStatus, WebhookStatus
)

# Test workflow models
from models.workflow.dynamic_state import DynamicWorkflowState


class TestUnifiedModels:
    """Test suite for unified models architecture"""
    
    def test_employee_model_imports(self):
        """Test that all employee models can be imported"""
        # Test main unified imports
        assert Employee is not None
        assert Department is not None
        assert DepartmentType is not None
        assert EmploymentStatus is not None
        
        # Test factory functions
        assert create_housekeeping_employee is not None
        assert create_fb_employee is not None
        assert create_front_office_employee is not None
    
    def test_employee_model_creation(self):
        """Test Employee model creation and validation"""
        employee = Employee(
            employee_id="test_001",
            first_name="John",
            last_name="Doe",
            email="john.doe@hotel.com",
            phone="1234567890",
            department=DepartmentType.FRONT_OFFICE,
            job_title="Receptionist",
            hire_date=date.today()
        )
        
        assert employee.employee_id == "test_001"
        assert employee.full_name == "John Doe"
        assert employee.is_active == True
        assert employee.email == "john.doe@hotel.com"
    
    def test_department_model_creation(self):
        """Test Department model creation and validation"""
        dept = Department(
            department_id="dept_001",
            name="Front Office",
            department_type=DepartmentType.FRONT_OFFICE,
            budgeted_positions=10,
            filled_positions=8
        )
        
        assert dept.department_id == "dept_001"
        assert dept.name == "Front Office"
        assert dept.staffing_level == 80.0
        assert dept.is_understaffed == True
    
    def test_guest_model_creation(self):
        """Test Guest model creation and validation"""
        guest = Guest(
            guest_id="guest_001",
            first_name="Jane",
            last_name="Smith",
            email="jane.smith@email.com",
            guest_type=GuestType.BUSINESS,
            total_stays=5
        )
        
        assert guest.guest_id == "guest_001"
        assert guest.full_name == "Jane Smith"
        assert guest.guest_type == GuestType.BUSINESS
        assert guest.is_returning_guest == True
    
    def test_room_model_creation(self):
        """Test Room model creation and validation"""
        room = Room(
            room_number="101",
            floor_number=1,
            room_type=RoomType.DELUXE,
            max_occupancy=2,
            base_rate=150.0
        )
        
        assert room.room_number == "101"
        assert room.room_type == RoomType.DELUXE
        assert room.max_occupancy == 2
        assert room.base_rate == 150.0
    
    def test_api_dynamic_request(self):
        """Test DynamicRequest model creation"""
        request = DynamicRequest(
            request_text="Book a room for 2 guests",
            request_source="client",
            guest_language="en"
        )
        
        assert request.request_text == "Book a room for 2 guests"
        assert request.request_source == "client"
        assert request.guest_language == "en"
    
    def test_openai_request_model(self):
        """Test OpenAIRequest model creation"""
        request = OpenAIRequest(
            messages=[{"role": "user", "content": "Hello"}],
            temperature=0.1,
            max_tokens=100
        )
        
        assert len(request.messages) == 1
        assert request.temperature == 0.1
        assert request.max_tokens == 100
    
    def test_integration_model_creation(self):
        """Test Integration model creation"""
        integration = Integration(
            id="int_001",
            platform=IntegrationPlatform.SLACK,
            name="Test Slack Integration",
            config={"webhook_url": "https://hooks.slack.com"},
            status=IntegrationStatus.ACTIVE
        )
        
        assert integration.id == "int_001"
        assert integration.platform == IntegrationPlatform.SLACK
        assert integration.status == IntegrationStatus.ACTIVE
    
    def test_workflow_state_model(self):
        """Test DynamicWorkflowState model creation"""
        state = DynamicWorkflowState(
            request_text="Test request",
            request_source="client",
            guest_language="en",
            workflow_status="received",
            action_params={"test": "value"}
        )
        
        assert state["request_text"] == "Test request"
        assert state["workflow_status"] == "received"
        assert state["guest_language"] == "en"
        assert state["action_params"]["test"] == "value"
    
    def test_factory_functions(self):
        """Test factory function for creating specialized employees"""
        hk_employee = create_housekeeping_employee(
            employee_id="hk_001",
            first_name="Alice",
            last_name="Housekeeper",
            department=DepartmentType.HOUSEKEEPING,
            expertise_level=4.0
        )
        
        assert hk_employee.employee_id == "hk_001"
        assert hk_employee.department == DepartmentType.HOUSEKEEPING
        assert hk_employee.housekeeping_data.expertise_level == 4.0
    
    def test_enum_values(self):
        """Test that enum values are accessible"""
        assert DepartmentType.FRONT_OFFICE == "front_office"
        assert DepartmentType.HOUSEKEEPING == "housekeeping"
        assert DepartmentType.FOOD_BEVERAGE == "food_beverage"
        
        assert EmploymentStatus.ACTIVE == "active"
        assert EmploymentStatus.TERMINATED == "terminated"
        
        assert IntegrationPlatform.SLACK == "slack"
        assert IntegrationPlatform.WHATSAPP == "whatsapp"
        assert IntegrationPlatform.EMAIL == "email"
    
    def test_model_validation_errors(self):
        """Test model validation with invalid data"""
        # Test invalid email
        with pytest.raises(ValueError):
            Employee(
                employee_id="test_001",
                first_name="John",
                last_name="Doe",
                email="invalid-email",  # Should fail validation
                phone="1234567890",
                department=DepartmentType.FRONT_OFFICE,
                job_title="Receptionist",
                hire_date=date.today()
            )
        
        # Test invalid dates
        with pytest.raises(ValueError):
            Employee(
                employee_id="test_001",
                first_name="John",
                last_name="Doe",
                email="john.doe@hotel.com",
                phone="1234567890",
                department=DepartmentType.FRONT_OFFICE,
                job_title="Receptionist",
                hire_date=date.today(),
                termination_date=date.today()  # Should fail - termination before hire
            )


class TestModelIntegration:
    """Test integration between different model categories"""
    
    def test_employee_department_relationship(self):
        """Test employee can reference department"""
        dept = Department(
            department_id="dept_001",
            name="Front Office",
            department_type=DepartmentType.FRONT_OFFICE,
            budgeted_positions=10,
            filled_positions=8
        )
        
        employee = Employee(
            employee_id="emp_001",
            first_name="John",
            last_name="Doe",
            email="john.doe@hotel.com",
            phone="1234567890",
            department=DepartmentType.FRONT_OFFICE,
            job_title="Receptionist",
            hire_date=date.today()
        )
        
        # Test relationship
        assert employee.department == DepartmentType.FRONT_OFFICE
        assert isinstance(employee.department, str)
    
    def test_workflow_state_with_agent(self):
        """Test workflow state with agent assignment"""
        state = DynamicWorkflowState(
            request_text="Complex request",
            request_source="client",
            guest_language="en",
            assigned_agent_id="agent_001",
            assigned_agent_name="AI Assistant",
            workflow_status="executing"
        )
        
        assert state["assigned_agent_id"] == "agent_001"
        assert state["assigned_agent_name"] == "AI Assistant"
        assert state["workflow_status"] == "executing"


class TestModelSerialization:
    """Test model serialization and deserialization"""
    
    def test_employee_json_serialization(self):
        """Test Employee model JSON serialization"""
        employee = Employee(
            employee_id="test_001",
            first_name="John",
            last_name="Doe",
            email="john.doe@hotel.com",
            phone="1234567890",
            department=DepartmentType.FRONT_OFFICE,
            job_title="Receptionist",
            hire_date=date.today()
        )
        
        # Test dict conversion
        employee_dict = employee.dict()
        assert isinstance(employee_dict, dict)
        assert employee_dict["employee_id"] == "test_001"
        assert employee_dict["first_name"] == "John"
        
        # Test JSON serialization
        import json
        employee_json = employee.json()
        assert isinstance(employee_json, str)
        assert "John" in employee_json
    
    def test_model_field_access(self):
        """Test model field access and properties"""
        employee = Employee(
            employee_id="emp_001",
            first_name="John",
            last_name="Doe",
            email="john.doe@hotel.com",
            department=DepartmentType.FRONT_OFFICE,
            job_title="Receptionist",
            hire_date=date.today(),
            performance_rating=4.5
        )
        
        # Test property access
        assert employee.full_name == "John Doe"
        assert employee.is_active == True
        assert employee.display_name == "John D."
        assert employee.performance_rating == 4.5
        
        # Test field access
        assert employee.employee_id == "emp_001"
        assert employee.first_name == "John"


if __name__ == "__main__":
    # Run tests when executed directly
    test_suite = TestUnifiedModels()
    test_suite.test_employee_model_imports()
    test_suite.test_employee_model_creation()
    test_suite.test_department_model_creation()
    test_suite.test_guest_model_creation()
    test_suite.test_room_model_creation()
    print("✅ All unified model tests passed!")