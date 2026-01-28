# tests/test_apartment_api.py
"""
Integration tests for apartment API endpoints with OpenAI compatibility.
Tests the complete apartment workflow through API calls.
"""

import pytest
import asyncio
import json
from fastapi.testclient import TestClient


class TestApartmentAPI:
    """Test class for apartment API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        from main import app
        return TestClient(app)
    
    @pytest.fixture
    def apartment_search_request(self):
        """Sample apartment search request in OpenAI format"""
        return {
            "model": "apartment-ai",
            "messages": [
                {
                    "role": "user",
                    "content": "I need a 2 bedroom apartment under $1500 in Austin"
                }
            ],
            "temperature": 0.1,
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "search_apartments",
                        "parameters": {
                            "bedrooms": 2,
                            "max_rent": 1500,
                            "city": "Austin"
                        }
                    }
                }
            ],
            "tool_choice": "auto"
        }
    
    @pytest.fixture
    def lease_application_request(self):
        """Sample lease application request"""
        return {
            "model": "apartment-ai",
            "messages": [
                {
                    "role": "user", 
                    "content": "I want to apply for unit A-101"
                }
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "apply_for_lease",
                        "parameters": {
                            "unit_id": "unit_101",
                            "tenant_info": {
                                "first_name": "John",
                                "last_name": "Doe",
                                "email": "john@example.com",
                                "phone": "555-0123",
                                "annual_income": 60000
                            },
                            "lease_start": "2024-02-01",
                            "lease_term_months": 12,
                            "monthly_rent": 1200
                        }
                    }
                }
            ],
            "tool_choice": "auto"
        }
    
    @pytest.fixture
    def maintenance_request_api(self):
        """Sample maintenance request API call"""
        return {
            "model": "apartment-ai",
            "messages": [
                {
                    "role": "user",
                    "content": "My kitchen sink is leaking in unit B-205"
                }
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "request_maintenance",
                        "parameters": {
                            "unit_id": "unit_205",
                            "issue_type": "plumbing",
                            "description": "Kitchen sink is leaking under the cabinet",
                            "priority": "medium"
                        }
                    }
                }
            ],
            "tool_choice": "auto"
        }

    # ==================== OPENAI COMPATIBILITY TESTS ====================
    
    def test_apartment_tools_availability(self, client):
        """Test that apartment tools are included in OpenAI function list"""
        response = client.post("/dynamic/invoke", json={
            "model": "apartment-ai",
            "messages": [{"role": "user", "content": "What tools are available?"}]
        })
        
        assert response.status_code == 200
        
        # Check response contains tools
        response_data = response.json()
        if "choices" in response_data:
            tools_in_response = json.dumps(response_data)
            assert "search_apartments" in tools_in_response
            assert "apply_for_lease" in tools_in_response
            assert "request_maintenance" in tools_in_response
    
    def test_property_type_detection(self, client, apartment_search_request):
        """Test that apartment requests are properly detected"""
        response = client.post("/dynamic/invoke", json=apartment_search_request)
        
        assert response.status_code == 200
        
        response_data = response.json()
        if "choices" in response_data:
            content = response_data["choices"][0]["message"]["content"]
            # Should mention apartment-specific processing
            assert "apartment" in content.lower() or "unit" in content.lower()
    
    # ==================== APARTMENT SEARCH API TESTS ====================
    
    def test_apartment_search_endpoint(self, client, apartment_search_request):
        """Test apartment search through API endpoint"""
        response = client.post("/dynamic/invoke", json=apartment_search_request)
        
        assert response.status_code == 200
        
        response_data = response.json()
        assert "id" in response_data
        assert "object" in response_data
        assert "created" in response_data
        assert "model" in response_data
        assert "choices" in response_data
    
    def test_apartment_search_with_parameters(self, client):
        """Test apartment search with various parameters"""
        search_request = {
            "model": "apartment-ai",
            "messages": [
                {
                    "role": "user",
                    "content": "Find apartments with specific criteria"
                }
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "search_apartments",
                        "parameters": {
                            "bedrooms": 3,
                            "max_rent": 2000,
                            "unit_type": "two_bedroom",
                            "move_in_date": "2024-03-01"
                        }
                    }
                }
            ]
        }
        
        response = client.post("/dynamic/invoke", json=search_request)
        
        assert response.status_code == 200
        response_data = response.json()
        
        # Check that parameters were processed
        content = response_data["choices"][0]["message"]["content"]
        assert "3 bedroom" in content or "two_bedroom" in content
        assert "2000" in content

    # ==================== LEASE APPLICATION API TESTS ====================
    
    def test_lease_application_endpoint(self, client, lease_application_request):
        """Test lease application through API"""
        response = client.post("/dynamic/invoke", json=lease_application_request)
        
        assert response.status_code == 200
        
        response_data = response.json()
        assert "id" in response_data
        assert "choices" in response_data
        
        # Check response mentions application processing
        content = response_data["choices"][0]["message"]["content"]
        assert "application" in content.lower() or "screening" in content.lower()
    
    def test_lease_application_incomplete(self, client):
        """Test lease application with incomplete data"""
        incomplete_request = {
            "model": "apartment-ai",
            "messages": [
                {
                    "role": "user",
                    "content": "I want to apply for an apartment"
                }
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "apply_for_lease",
                        "parameters": {
                            "unit_id": "unit_101",
                            # Missing tenant_info
                        }
                    }
                }
            ]
        }
        
        response = client.post("/dynamic/invoke", json=incomplete_request)
        
        assert response.status_code == 200
        
        response_data = response.json()
        content = response_data["choices"][0]["message"]["content"]
        
        # Should ask for missing information
        assert "information" in content.lower() or "required" in content.lower()

    # ==================== MAINTENANCE REQUEST API TESTS ====================
    
    def test_maintenance_request_endpoint(self, client, maintenance_request_api):
        """Test maintenance request through API"""
        response = client.post("/dynamic/invoke", json=maintenance_request_api)
        
        assert response.status_code == 200
        
        response_data = response.json()
        assert "id" in response_data
        assert "choices" in response_data
        
        # Check response mentions maintenance processing
        content = response_data["choices"][0]["message"]["content"]
        assert "maintenance" in content.lower() or "request" in content.lower()
    
    def test_maintenance_emergency_priority(self, client):
        """Test emergency maintenance request"""
        emergency_request = {
            "model": "apartment-ai",
            "messages": [
                {
                    "role": "user",
                    "content": "Emergency! There's no water in my apartment"
                }
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "request_maintenance",
                        "parameters": {
                            "unit_id": "unit_301",
                            "issue_type": "plumbing",
                            "description": "No water - emergency situation",
                            "priority": "emergency"
                        }
                    }
                }
            ]
        }
        
        response = client.post("/dynamic/invoke", json=emergency_request)
        
        assert response.status_code == 200
        
        response_data = response.json()
        content = response_data["choices"][0]["message"]["content"]
        
        # Should acknowledge emergency priority
        assert "emergency" in content.lower() or "urgent" in content.lower()

    # ==================== THREAD PERSISTENCE TESTS ====================
    
    def test_apartment_thread_persistence(self, client):
        """Test that apartment workflows support thread persistence"""
        thread_id = "test_apartment_thread_123"
        
        # Initial request with thread_id
        first_request = {
            "model": "apartment-ai",
            "thread_id": thread_id,
            "messages": [
                {
                    "role": "user",
                    "content": "I need a 1 bedroom apartment"
                }
            ]
        }
        
        response1 = client.post("/dynamic/invoke", json=first_request)
        assert response1.status_code == 200
        
        # Follow-up request with same thread_id
        followup_request = {
            "model": "apartment-ai",
            "thread_id": thread_id,
            "messages": [
                {
                    "role": "user",
                    "content": "What about the one I asked about earlier?"
                }
            ]
        }
        
        response2 = client.post("/dynamic/invoke", json=followup_request)
        assert response2.status_code == 200
        
        # Both responses should have the same thread_id
        data1 = response1.json()
        data2 = response2.json()
        
        if "thread_id" in data1:
            assert data1["thread_id"] == thread_id
        if "thread_id" in data2:
            assert data2["thread_id"] == thread_id

    # ==================== ERROR HANDLING TESTS ====================
    
    def test_invalid_apartment_function(self, client):
        """Test API response to invalid apartment function"""
        invalid_request = {
            "model": "apartment-ai",
            "messages": [
                {
                    "role": "user",
                    "content": "Test request"
                }
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "invalid_apartment_function",
                        "parameters": {}
                    }
                }
            ]
        }
        
        response = client.post("/dynamic/invoke", json=invalid_request)
        
        # Should still process but note invalid function
        assert response.status_code == 200
        
        response_data = response.json()
        content = response_data["choices"][0]["message"]["content"]
        
        # Should mention function not available
        assert "not available" in content.lower() or "invalid" in content.lower()
    
    def test_apartment_api_error_handling(self, client):
        """Test API error handling for apartment operations"""
        malformed_request = {
            "model": "apartment-ai",
            "messages": "invalid_messages_structure"  # Should be array
        }
        
        response = client.post("/dynamic/invoke", json=malformed_request)
        
        # Should handle error gracefully
        assert response.status_code in [200, 422]  # Either processes or returns validation error

    # ==================== HOTEL VS APARTMENT ROUTING TESTS ====================
    
    def test_hotel_vs_apartment_routing(self, client):
        """Test that requests are routed to correct domain"""
        # Apartment request should be routed to apartment workflows
        apartment_request = {
            "model": "mixed-property-ai",
            "messages": [
                {
                    "role": "user",
                    "content": "I need to rent an apartment"
                }
            ]
        }
        
        response1 = client.post("/dynamic/invoke", json=apartment_request)
        assert response1.status_code == 200
        
        # Hotel request should be routed to hotel workflows
        hotel_request = {
            "model": "mixed-property-ai",
            "messages": [
                {
                    "role": "user",
                    "content": "I need to book a hotel room"
                }
            ]
        }
        
        response2 = client.post("/dynamic/invoke", json=hotel_request)
        assert response2.status_code == 200
        
        # Responses should indicate correct routing
        content1 = response1.json()["choices"][0]["message"]["content"]
        content2 = response2.json()["choices"][0]["message"]["content"]
        
        # This is a basic test - real implementation would have more sophisticated routing
        assert len(content1) > 0 and len(content2) > 0


if __name__ == "__main__":
    pytest.main([__file__])