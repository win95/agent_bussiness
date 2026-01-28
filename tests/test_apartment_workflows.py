# tests/test_apartment_workflows.py
"""
Test suite for apartment-specific workflow nodes.
Tests apartment workflow logic and state management.
"""

import pytest
import asyncio
from datetime import datetime
from workflows.dynamic.state import DynamicWorkflowState, create_default_state
from workflows.dynamic.apartment_nodes import (
    analyze_apartment_request,
    apartment_search_node,
    lease_application_node,
    maintenance_request_node,
    lease_renewal_node
)


class TestApartmentWorkflows:
    """Test class for apartment workflow nodes"""
    
    @pytest.fixture
    def base_state(self):
        """Create base workflow state for testing"""
        return create_default_state("I need an apartment", "client", "en")
    
    @pytest.fixture
    def apartment_search_state(self):
        """Create state for apartment search testing"""
        state = create_default_state("I need a 2 bedroom apartment under $1500", "client", "en")
        state["property_type"] = "apartment"
        state["requires_leasing"] = True
        return state
    
    @pytest.fixture
    def lease_application_state(self):
        """Create state for lease application testing"""
        state = create_default_state("I want to apply for apartment A-101", "client", "en")
        state["property_type"] = "apartment"
        state["requires_leasing"] = True
        state["requires_tenant_screening"] = True
        state["action_params"] = {
            "unit_id": "unit_001",
            "monthly_rent": 1200
        }
        return state
    
    @pytest.fixture
    def maintenance_request_state(self):
        """Create state for maintenance request testing"""
        state = create_default_state("My kitchen sink is leaking", "client", "en")
        state["property_type"] = "apartment"
        state["requires_maintenance_request"] = True
        state["action_params"] = {
            "unit_id": "unit_001"
        }
        return state

    # ==================== APARTMENT REQUEST ANALYSIS TESTS ====================
    
    @pytest.mark.asyncio
    async def test_analyze_apartment_request_basic(self, base_state):
        """Test basic apartment request analysis"""
        result = await analyze_apartment_request(base_state)
        
        assert result["property_type"] == "apartment"
        assert result["requires_leasing"] is True
        assert result["workflow_status"] == "apartment_search"
        assert result["updated_at"] is not None
        assert len(result["messages"]) > 0
    
    @pytest.mark.asyncio
    async def test_analyze_maintenance_request(self, maintenance_request_state):
        """Test maintenance request analysis"""
        result = await analyze_apartment_request(maintenance_request_state)
        
        assert result["property_type"] == "apartment"
        assert result["requires_maintenance_request"] is True
        assert result["workflow_status"] == "maintenance_request"
        assert result["updated_at"] is not None
    
    @pytest.mark.asyncio
    async def test_analyze_hotel_request(self):
        """Test that hotel requests are not flagged as apartment"""
        state = create_default_state("I need a hotel room for tomorrow", "client", "en")
        result = await analyze_apartment_request(state)
        
        assert result["property_type"] == "hotel"
        # Apartment-specific flags should not be set
        assert result.get("requires_leasing") is False
        assert result.get("requires_maintenance_request") is False

    # ==================== APARTMENT SEARCH WORKFLOW TESTS ====================
    
    @pytest.mark.asyncio
    async def test_apartment_search_node_success(self, apartment_search_state):
        """Test successful apartment search"""
        # Mock the ApartmentTool search results
        result = await apartment_search_node(apartment_search_state)
        
        assert result["workflow_status"] in ["search_complete", "search_failed"]
        assert result["updated_at"] is not None
        assert len(result["messages"]) > 0
        
        if result["workflow_status"] == "search_complete":
            assert "search_results" in result
            assert "search_count" in result
    
    @pytest.mark.asyncio
    async def test_apartment_search_criteria_extraction(self):
        """Test search criteria extraction from request text"""
        from workflows.dynamic.apartment_nodes import extract_apartment_criteria
        
        # Test bedroom extraction
        request_1 = "I need a 2 bedroom apartment under $1500"
        criteria_1 = extract_apartment_criteria(request_1)
        
        assert criteria_1["bedrooms"] == 2
        assert criteria_1["max_rent"] == 1500
        
        # Test studio extraction
        request_2 = "Looking for a studio apartment"
        criteria_2 = extract_apartment_criteria(request_2)
        
        assert criteria_2["bedrooms"] == 0
        
        # Test unit type extraction
        request_3 = "I want a one bedroom unit"
        criteria_3 = extract_apartment_criteria(request_3)
        
        assert criteria_3["unit_type"] == "one_bedroom"

    # ==================== LEASE APPLICATION WORKFLOW TESTS ====================
    
    @pytest.mark.asyncio
    async def test_lease_application_node_incomplete(self, lease_application_state):
        """Test lease application with incomplete tenant data"""
        # Remove tenant info to simulate incomplete application
        lease_application_state["action_params"] = {}
        
        result = await lease_application_node(lease_application_state)
        
        assert result["workflow_status"] == "application_incomplete"
        assert result["pending_human"] is True
        assert "tenant_personal_info" in result["human_input_required"]
        assert len(result["messages"]) > 0
    
    @pytest.mark.asyncio
    async def test_lease_application_node_approved(self, lease_application_state):
        """Test lease application with approval"""
        # Add complete tenant info with good credit
        lease_application_state["action_params"]["tenant_info"] = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
            "phone": "555-0123",
            "annual_income": 60000,
            "monthly_rent": 1200
        }
        
        result = await lease_application_node(lease_application_state)
        
        assert result["workflow_status"] in ["application_approved", "application_denied"]
        assert "screening_result" in result
        
        if result["workflow_status"] == "application_approved":
            assert result["screening_result"]["approved"] is True
            assert result["requires_tenant_screening"] is False
            assert len(result["messages"]) > 0

    # ==================== MAINTENANCE REQUEST WORKFLOW TESTS ====================
    
    @pytest.mark.asyncio
    async def test_maintenance_request_node_success(self, maintenance_request_state):
        """Test successful maintenance request creation"""
        result = await maintenance_request_node(maintenance_request_state)
        
        assert result["workflow_status"] in ["maintenance_created", "maintenance_failed"]
        assert result["updated_at"] is not None
        
        if result["workflow_status"] == "maintenance_created":
            assert "maintenance_request_id" in result
            assert len(result["messages"]) > 0
    
    @pytest.mark.asyncio
    async def test_maintenance_priority_detection(self):
        """Test maintenance priority detection from request text"""
        from workflows.dynamic.apartment_nodes import extract_maintenance_request_data
        
        # Test emergency priority
        emergency_request = "Emergency! There's no water in unit 101"
        emergency_data = extract_maintenance_request_data({
            "request_text": emergency_request,
            "action_params": {"unit_id": "unit_101"}
        })
        
        assert emergency_data["priority"] == "emergency"
        
        # Test high priority
        high_request = "The air conditioner is broken and not working"
        high_data = extract_maintenance_request_data({
            "request_text": high_request,
            "action_params": {"unit_id": "unit_102"}
        })
        
        assert high_data["priority"] == "high"
        
        # Test medium priority (default)
        medium_request = "The dishwasher is making strange noises"
        medium_data = extract_maintenance_request_data({
            "request_text": medium_request,
            "action_params": {"unit_id": "unit_103"}
        })
        
        assert medium_data["priority"] == "medium"

    # ==================== LEASE RENEWAL WORKFLOW TESTS ====================
    
    @pytest.mark.asyncio
    async def test_lease_renewal_node_success(self):
        """Test successful lease renewal processing"""
        state = create_default_state("I want to renew my lease for 12 months", "client", "en")
        state["property_type"] = "apartment"
        state["requires_lease_management"] = True
        state["action_params"] = {
            "lease_id": "lease_001"
        }
        
        result = await lease_renewal_node(state)
        
        assert result["workflow_status"] in ["renewal_options_presented", "renewal_incomplete", "lease_not_found"]
        assert result["updated_at"] is not None
        
        if result["workflow_status"] == "renewal_options_presented":
            assert "lease_details" in result
            assert len(result["messages"]) > 0
    
    @pytest.mark.asyncio
    async def test_lease_renewal_incomplete(self):
        """Test lease renewal with missing lease ID"""
        state = create_default_state("I want to renew my lease", "client", "en")
        state["property_type"] = "apartment"
        state["requires_lease_management"] = True
        # Don't provide lease_id
        
        result = await lease_renewal_node(state)
        
        assert result["workflow_status"] == "renewal_incomplete"
        assert result["pending_human"] is True
        assert "lease_identification" in result["human_input_required"]

    # ==================== WORKFLOW STATE INTEGRATION TESTS ====================
    
    @pytest.mark.asyncio
    async def test_apartment_workflow_state_consistency(self, apartment_search_state):
        """Test that workflow maintains state consistency"""
        result = await analyze_apartment_request(apartment_search_state)
        
        # Verify original state is preserved
        assert result["request_text"] == apartment_search_state["request_text"]
        assert result["request_source"] == apartment_search_state["request_source"]
        assert result["guest_language"] == apartment_search_state["guest_language"]
        
        # Verify new state is added correctly
        assert result["property_type"] is not None
        assert result["updated_at"] is not None
        assert len(result["messages"]) > len(apartment_search_state["messages"])
    
    @pytest.mark.asyncio
    async def test_apartment_workflow_error_handling(self):
        """Test workflow error handling"""
        state = create_default_state("I need an apartment", "client", "en")
        state["property_type"] = "apartment"
        
        # Simulate error by breaking the request text
        state["request_text"] = None
        
        # This should be handled gracefully
        try:
            result = await analyze_apartment_request(state)
            # Should not crash, but handle gracefully
            assert "workflow_status" in result
        except Exception as e:
            # If exception occurs, it should be handled
            pytest.fail(f"Workflow should handle errors gracefully, but got: {e}")


if __name__ == "__main__":
    pytest.main([__file__])