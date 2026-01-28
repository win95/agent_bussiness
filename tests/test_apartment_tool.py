# tests/test_apartment_tool.py
"""
Comprehensive test suite for ApartmentTool functionality.
Tests all apartment management operations without ERP dependencies.
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from business_tools.apartment_tool import ApartmentTool
from core.neo4j_schemas import PropertyType, UnitType, LeaseStatus, MaintenancePriority


class TestApartmentTool:
    """Test class for ApartmentTool functionality"""
    
    @pytest.fixture
    async def apartment_tool(self):
        """Create ApartmentTool instance for testing"""
        return ApartmentTool()
    
    @pytest.fixture
    def sample_property_data(self):
        """Sample property data for testing"""
        return {
            "name": "Sunset Apartments",
            "property_type": "apartment",
            "address": "123 Main St",
            "city": "Austin",
            "state": "TX",
            "postal_code": "78701",
            "total_units": 50,
            "amenities": ["pool", "gym", "parking"],
            "year_built": 2020,
            "management_company": "Sunset Management",
            "contact_phone": "555-0123",
            "contact_email": "info@sunsetapartments.com"
        }
    
    @pytest.fixture
    def sample_unit_data(self):
        """Sample unit data for testing"""
        return {
            "property_id": "prop_001",
            "unit_number": "A-101",
            "unit_type": "one_bedroom",
            "bedrooms": 1,
            "bathrooms": 1,
            "square_footage": 750,
            "base_rent": 1200.00,
            "is_furnished": False,
            "floor_level": 1,
            "max_occupants": 2,
            "amenities": ["balcony", "in_unit_washer"],
            "description": "Cozy one-bedroom with balcony"
        }
    
    @pytest.fixture
    def sample_tenant_data(self):
        """Sample tenant data for testing"""
        return {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@email.com",
            "phone": "555-0123",
            "date_of_birth": "1990-01-15",
            "emergency_contact_name": "Jane Doe",
            "emergency_contact_phone": "555-0124",
            "annual_income": 60000,
            "employer": "Tech Company",
            "credit_score": 720
        }
    
    @pytest.fixture
    def sample_lease_data(self):
        """Sample lease data for testing"""
        start_date = datetime.now() + timedelta(days=30)
        end_date = start_date + timedelta(days=365)
        
        return {
            "unit_id": "unit_001",
            "tenant_id": "tenant_001",
            "lease_start": start_date,
            "lease_end": end_date,
            "monthly_rent": 1200.00,
            "security_deposit": 1800.00,
            "lease_type": "standard",
            "renewal_option": True
        }
    
    @pytest.fixture
    def sample_maintenance_data(self):
        """Sample maintenance request data for testing"""
        return {
            "unit_id": "unit_001",
            "tenant_id": "tenant_001",
            "issue_type": "plumbing",
            "description": "Kitchen sink is leaking and needs repair",
            "priority": "medium",
            "status": "open"
        }

    # ==================== PROPERTY MANAGEMENT TESTS ====================
    
    @pytest.mark.asyncio
    async def test_create_property(self, apartment_tool, sample_property_data):
        """Test property creation"""
        result = await apartment_tool.create_property(sample_property_data)
        
        assert result["success"] is True
        assert "property_id" in result
        assert result["message"] == "Property created successfully"
    
    @pytest.mark.asyncio
    async def test_search_properties_empty(self, apartment_tool):
        """Test property search with no criteria"""
        result = await apartment_tool.search_properties()
        
        assert result["success"] is True
        assert "properties" in result
        assert "count" in result
    
    @pytest.mark.asyncio
    async def test_search_properties_with_filters(self, apartment_tool):
        """Test property search with filters"""
        search_criteria = {
            "property_type": "apartment",
            "city": "Austin",
            "min_units": 20
        }
        
        result = await apartment_tool.search_properties(search_criteria)
        
        assert result["success"] is True
        assert result["search_criteria"] == search_criteria

    # ==================== UNIT MANAGEMENT TESTS ====================
    
    @pytest.mark.asyncio
    async def test_create_unit(self, apartment_tool, sample_unit_data):
        """Test unit creation"""
        result = await apartment_tool.create_unit(sample_unit_data)
        
        assert result["success"] is True
        assert "unit_id" in result
        assert result["message"] == "Unit created successfully"
    
    @pytest.mark.asyncio
    async def test_search_available_units(self, apartment_tool):
        """Test available units search"""
        search_criteria = {
            "bedrooms": 2,
            "max_rent": 1500,
            "unit_type": "two_bedroom"
        }
        
        result = await apartment_tool.search_available_units(search_criteria)
        
        assert result["success"] is True
        assert "units" in result
        assert "count" in result
        assert result["search_criteria"] == search_criteria
    
    @pytest.mark.asyncio
    async def test_update_unit_availability(self, apartment_tool):
        """Test unit availability update"""
        result = await apartment_tool.update_unit_availability("unit_001", False)
        
        assert result["success"] is True
        assert result["unit_id"] == "unit_001"
        assert result["is_available"] is False

    # ==================== TENANT MANAGEMENT TESTS ====================
    
    @pytest.mark.asyncio
    async def test_create_tenant(self, apartment_tool, sample_tenant_data):
        """Test tenant creation"""
        result = await apartment_tool.create_tenant(sample_tenant_data)
        
        assert result["success"] is True
        assert "tenant_id" in result
        assert result["message"] == "Tenant created successfully"
    
    @pytest.mark.asyncio
    async def test_tenant_screening_approved(self, apartment_tool, sample_tenant_data):
        """Test tenant screening with approved applicant"""
        # Add high credit score for approval
        sample_tenant_data["credit_score"] = 750
        sample_tenant_data["annual_income"] = 80000
        sample_tenant_data["monthly_rent"] = 1500
        
        result = await apartment_tool.screen_tenant(sample_tenant_data)
        
        assert result["success"] is True
        assert result["approved"] is True
        assert result["screening_score"] >= 70
        assert result["recommendation"] == "APPROVED"
    
    @pytest.mark.asyncio
    async def test_tenant_screening_denied(self, apartment_tool, sample_tenant_data):
        """Test tenant screening with denied applicant"""
        # Add low credit score for denial
        sample_tenant_data["credit_score"] = 550
        sample_tenant_data["annual_income"] = 30000
        sample_tenant_data["monthly_rent"] = 1500
        
        result = await apartment_tool.screen_tenant(sample_tenant_data)
        
        assert result["success"] is True
        assert result["approved"] is False
        assert result["recommendation"] == "DENIED"
        assert result["risk_level"] == "HIGH"

    # ==================== LEASE MANAGEMENT TESTS ====================
    
    @pytest.mark.asyncio
    async def test_create_lease(self, apartment_tool, sample_lease_data):
        """Test lease creation"""
        result = await apartment_tool.create_lease(sample_lease_data)
        
        assert result["success"] is True
        assert "lease_id" in result
        assert result["message"] == "Lease created successfully"
    
    @pytest.mark.asyncio
    async def test_process_lease_application(self, apartment_tool, sample_unit_data, sample_tenant_data):
        """Test complete lease application workflow"""
        application_data = {
            "unit_id": "unit_001",
            "tenant_info": sample_tenant_data,
            "lease_start": "2024-02-01",
            "lease_end": "2025-01-31",
            "monthly_rent": 1200.00,
            "security_deposit": 1800.00
        }
        
        result = await apartment_tool.process_lease_application(application_data)
        
        assert result["success"] is True
        assert "tenant_id" in result
        # Should create lease if screening passes
        if sample_tenant_data.get("credit_score", 700) >= 700:
            assert "lease_id" in result
    
    @pytest.mark.asyncio
    async def test_get_lease_details(self, apartment_tool):
        """Test lease details retrieval"""
        result = await apartment_tool.get_lease_details("lease_001")
        
        assert result["success"] is True
        assert "lease" in result
        assert "unit" in result
        assert "tenant" in result

    # ==================== MAINTENANCE MANAGEMENT TESTS ====================
    
    @pytest.mark.asyncio
    async def test_create_maintenance_request(self, apartment_tool, sample_maintenance_data):
        """Test maintenance request creation"""
        result = await apartment_tool.create_maintenance_request(sample_maintenance_data)
        
        assert result["success"] is True
        assert "maintenance_id" in result
        assert result["message"] == "Maintenance request created successfully"
    
    @pytest.mark.asyncio
    async def test_assign_maintenance_request(self, apartment_tool):
        """Test maintenance request assignment"""
        result = await apartment_tool.assign_maintenance_request("mr_001", "agent_001")
        
        assert result["success"] is True
        assert result["maintenance_id"] == "mr_001"
        assert result["assigned_agent_id"] == "agent_001"

    # ==================== ANALYTICS TESTS ====================
    
    @pytest.mark.asyncio
    async def test_get_property_occupancy_rate(self, apartment_tool):
        """Test property occupancy rate calculation"""
        result = await apartment_tool.get_property_occupancy_rate("prop_001")
        
        assert result["success"] is True
        assert "property_id" in result
        assert "total_units" in result
        assert "occupied_units" in result
        assert "occupancy_rate" in result
        assert isinstance(result["occupancy_rate"], (int, float))
    
    @pytest.mark.asyncio
    async def test_get_average_rent_by_unit_type(self, apartment_tool):
        """Test average rent calculation by unit type"""
        result = await apartment_tool.get_average_rent_by_unit_type("prop_001")
        
        assert result["success"] is True
        assert "rent_by_unit_type" in result
        assert isinstance(result["rent_by_unit_type"], list)
        
        # Check structure of rent data
        if result["rent_by_unit_type"]:
            rent_item = result["rent_by_unit_type"][0]
            assert "unit_type" in rent_item
            assert "average_rent" in rent_item
            assert "unit_count" in rent_item

    # ==================== ERROR HANDLING TESTS ====================
    
    @pytest.mark.asyncio
    async def test_create_property_missing_required_field(self, apartment_tool):
        """Test property creation with missing required field"""
        incomplete_data = {
            "name": "Test Property",
            # Missing required fields
        }
        
        result = await apartment_tool.create_property(incomplete_data)
        
        assert result["success"] is False
        assert "error" in result
        assert result["message"] == "Failed to create property"
    
    @pytest.mark.asyncio
    async def test_create_unit_invalid_property(self, apartment_tool):
        """Test unit creation with invalid property ID"""
        invalid_data = {
            "property_id": "invalid_prop_id",
            "unit_number": "B-201",
            "unit_type": "two_bedroom",
            "bedrooms": 2,
            "bathrooms": 2,
            "square_footage": 900,
            "base_rent": 1500.00
        }
        
        result = await apartment_tool.create_unit(invalid_data)
        
        # Should handle gracefully even if property doesn't exist
        assert "success" in result
        if not result["success"]:
            assert "error" in result
    
    @pytest.mark.asyncio
    async def test_tenant_screening_missing_data(self, apartment_tool):
        """Test tenant screening with incomplete data"""
        incomplete_data = {
            "first_name": "John",
            # Missing other required fields
        }
        
        result = await apartment_tool.screen_tenant(incomplete_data)
        
        assert result["success"] is True
        assert "screening_score" in result
        # Should handle missing data gracefully
        assert result["screening_score"] >= 0


if __name__ == "__main__":
    pytest.main([__file__])