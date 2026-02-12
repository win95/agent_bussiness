"""
Simple Integration Test for Chat API
Tests the chat endpoints that we know are working
"""

import pytest
import asyncio
from httpx import AsyncClient

@pytest.mark.asyncio
@pytest.mark.integration
class TestSimpleChatAPI:
    """Test class for simple chat API endpoints"""
    
    async def test_chat_health_endpoint(self):
        """Test chat health endpoint"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            response = await client.get("/api/chat/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert "components" in data
    
    async def test_chat_message_endpoint(self):
        """Test chat message endpoint"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            # Test message with maintenance request
            message_data = {
                "message": "I need help with a broken air conditioner in room 302",
                "user_id": "test_user_123"
            }
            
            response = await client.post(
                "/api/chat/message",
                json=message_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "response" in data
            assert "department_detected" in data
            assert "timestamp" in data
            
            # Test department detection
            assert data["department_detected"] in ["MT", "HK"]  # Could detect as Maintenance (MT) or Housekeeping (HK)
    
    async def test_departments_endpoint(self):
        """Test departments endpoint"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            response = await client.get("/api/chat/departments")
            
            assert response.status_code == 200
            data = response.json()
            assert "departments" in data
            assert "count" in data
            assert data["count"] == 11  # 11 departments available
    
    async def test_agents_available_endpoint(self):
        """Test agents available endpoint"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            response = await client.get("/api/chat/agents/available/FD")
            
            assert response.status_code == 200
            data = response.json()
            assert "department" in data
            assert "department_name" in data
            assert "available_agents" in data
            assert data["department"] == "FD"
            assert data["department_name"] == "Front Desk"
            assert len(data["available_agents"]) == 2
    
    async def test_main_health_endpoint(self):
        """Test main health endpoint"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            response = await client.get("/health")
            
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert data["status"] == "healthy"

@pytest.mark.asyncio
@pytest.mark.integration
class TestMainSystemHealth:
    """Test main system health and components"""
    
    async def test_system_startup(self):
        """Test that system can start without critical errors"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            # Test root endpoint
            response = await client.get("/")
            
            assert response.status_code == 200
            data = response.json()
            assert "endpoints" in data
            assert "chat" in data["endpoints"]