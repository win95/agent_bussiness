# tests/test_openai_compatible_api.py
"""
Tests for OpenAI-compatible API endpoints in /dynamic/invoke and /dynamic/chat/completions.
"""

import pytest
import json
from unittest.mock import Mock, AsyncMock, patch
from fastapi.testclient import TestClient


class TestOpenAICompatibleAPI:
    """Test OpenAI-compatible API endpoints"""
    
    def test_openai_invoke_simple_request(self, test_client):
        """Test simple OpenAI-compatible request"""
        request_data = {
            "model": "hotel-ai",
            "messages": [
                {"role": "system", "content": "You are a helpful hotel assistant."},
                {"role": "user", "content": "I need to book a room for 2 guests from Feb 1-3"}
            ],
            "temperature": 0.1,
            "max_tokens": 500
        }
        
        response = test_client.post(
            "/dynamic/invoke",
            json=request_data,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify OpenAI-compatible response structure
        assert "id" in data
        assert "object" in data
        assert "created" in data
        assert "model" in data
        assert "choices" in data
        assert len(data["choices"]) > 0
        
        choice = data["choices"][0]
        assert "message" in choice
        assert "role" in choice["message"]
        assert "content" in choice["message"]
        assert "finish_reason" in choice
        
        # Verify hotel-specific extensions
        assert "hotel_metadata" in data or "thread_id" in data
    
    def test_openai_chat_completions_alias(self, test_client):
        """Test /dynamic/chat/completions endpoint works as alias"""
        request_data = {
            "messages": [
                {"role": "user", "content": "What rooms are available for next weekend?"}
            ]
        }
        
        response = test_client.post(
            "/dynamic/chat/completions",
            json=request_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["object"] == "chat.completion"
    
    def test_openai_invoke_with_thread_id(self, test_client):
        """Test OpenAI request with existing thread_id"""
        request_data = {
            "messages": [
                {"role": "user", "content": "Can you modify my existing booking?"}
            ],
            "thread_id": "test-thread-123"
        }
        
        response = test_client.post(
            "/dynamic/invoke",
            json=request_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["thread_id"] == "test-thread-123"
    
    def test_openai_invoke_vietnamese_language(self, test_client):
        """Test language detection for Vietnamese"""
        request_data = {
            "messages": [
                {"role": "user", "content": "Tôi muốn đặt phòng cho 2 người"}
            ]
        }
        
        response = test_client.post(
            "/dynamic/invoke",
            json=request_data
        )
        
        assert response.status_code == 200
        # Should process Vietnamese content correctly
    
    def test_openai_invoke_with_tools(self, test_client):
        """Test OpenAI request with function calling tools"""
        request_data = {
            "messages": [
                {"role": "user", "content": "I want to create a reservation"}
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "create_reservation",
                        "description": "Create a new hotel reservation"
                    }
                }
            ],
            "tool_choice": "auto"
        }
        
        response = test_client.post(
            "/dynamic/invoke",
            json=request_data
        )
        
        assert response.status_code == 200
        data = response.json()
        # Tools should be processed and stored in additional_params
    
    def test_openai_invoke_error_handling(self, test_client, mock_dynamic_app):
        """Test error handling in OpenAI-compatible endpoint"""
        # Mock the workflow to raise an exception
        mock_dynamic_app.astream.side_effect = Exception("Test error")
        
        request_data = {
            "messages": [
                {"role": "user", "content": "Test request that will fail"}
            ]
        }
        
        response = test_client.post(
            "/dynamic/invoke",
            json=request_data
        )
        
        assert response.status_code == 200  # Should still return 200 with error message
        data = response.json()
        assert "error" in data["choices"][0]["message"]["content"].lower()
    
    def test_get_available_tools(self, test_client):
        """Test getting available hotel tools in OpenAI format"""
        response = test_client.get("/dynamic/tools")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "tools" in data
        assert len(data["tools"]) > 0
        
        # Verify tool structure
        for tool in data["tools"]:
            assert "type" in tool
            assert "function" in tool
            assert "name" in tool["function"]
            assert "description" in tool["function"]
            assert "parameters" in tool["function"]
    
    def test_openai_streaming_request(self, test_client):
        """Test streaming OpenAI-compatible request"""
        request_data = {
            "messages": [
                {"role": "user", "content": "Tell me about the hotel amenities"}
            ],
            "stream": True
        }
        
        response = test_client.post(
            "/dynamic/invoke/stream",
            json=request_data
        )
        
        assert response.status_code == 200
        assert "text/plain" in response.headers.get("content-type", "")
        
        # Verify streaming format
        content = response.content.decode()
        lines = content.split('\n\n')
        
        # Should contain initial chunk, content chunks, usage chunk, and [DONE]
        assert any('chat.completion.chunk' in line for line in lines)
        assert any('[DONE]' in line for line in lines)
    
    def test_openai_invoke_empty_messages(self, test_client):
        """Test OpenAI request with empty messages array"""
        request_data = {
            "messages": []
        }
        
        response = test_client.post(
            "/dynamic/invoke",
            json=request_data
        )
        
        # Should handle gracefully or return appropriate error
        assert response.status_code in [200, 400]
    
    def test_openai_invoke_invalid_message_format(self, test_client):
        """Test OpenAI request with invalid message format"""
        request_data = {
            "messages": [
                {"role": "invalid_role", "content": "test"}
            ]
        }
        
        response = test_client.post(
            "/dynamic/invoke",
            json=request_data
        )
        
        # Should handle gracefully
        assert response.status_code == 200
    
    def test_backward_compatibility_with_original_endpoint(self, test_client):
        """Test that original /dynamic/request endpoint still works"""
        original_request = {
            "request_text": "I need to book a room",
            "request_source": "client",
            "guest_language": "en"
        }
        
        response = test_client.post(
            "/dynamic/request",
            json=original_request
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Original response format should be maintained
        assert "thread_id" in data
        assert "status" in data
        assert "result_message" in data
        assert "assigned_agent" in data
        assert "messages" in data


class TestMessageConversion:
    """Test message format conversion functions"""
    
    def test_detect_language_vietnamese(self):
        """Test Vietnamese language detection"""
        from api.routes.dynamic import detect_language
        
        vietnamese_text = "Xin chào, tôi muốn đặt phòng"
        assert detect_language(vietnamese_text) == "vi"
        
        english_text = "Hello, I want to book a room"
        assert detect_language(english_text) == "en"
    
    def test_convert_openai_to_hotel_request(self):
        """Test OpenAI to hotel request conversion"""
        # Note: convert_openai_to_hotel_request needs to be imported from API routes
# from api.routes.dynamic import convert_openai_to_hotel_request, OpenAIRequest, OpenAIMessage
from models.api.dynamic import OpenAIRequest, OpenAIMessage
        
        openai_request = OpenAIRequest(
            messages=[
                OpenAIMessage(role="system", content="You are a hotel assistant"),
                OpenAIMessage(role="user", content="Book a room for 2 guests"),
                OpenAIMessage(role="assistant", content="I'll help you with that")
            ],
            temperature=0.5,
            model="hotel-ai"
        )
        
        hotel_request = convert_openai_to_hotel_request(openai_request)
        
        assert hotel_request.request_text == "Book a room for 2 guests"
        assert hotel_request.request_source == "client"
        assert "openai_messages" in hotel_request.additional_params
        assert "conversation_context" in hotel_request.additional_params
        assert hotel_request.additional_params["temperature"] == 0.5
        assert hotel_request.additional_params["model"] == "hotel-ai"
    
    def test_hotel_tools_to_openai_functions(self):
        """Test conversion of hotel tools to OpenAI function format"""
        from api.routes.dynamic import hotel_tools_to_openai_functions
        
        tools = hotel_tools_to_openai_functions()
        
        assert len(tools) > 0
        
        # Check create_reservation tool
        reservation_tool = next((t for t in tools if t["function"]["name"] == "create_reservation"), None)
        assert reservation_tool is not None
        assert "parameters" in reservation_tool["function"]
        assert "required" in reservation_tool["function"]["parameters"]
        assert "guest_name" in reservation_tool["function"]["parameters"]["properties"]


class TestTokenEstimation:
    """Test token estimation functions"""
    
    def test_estimate_tokens(self):
        """Test token estimation"""
        from api.routes.dynamic import estimate_tokens
        
        # Test various text lengths
        assert estimate_tokens("") >= 1
        assert estimate_tokens("hello") >= 1
        assert estimate_tokens("a" * 40) == 10  # 40 chars / 4 = 10 tokens
        assert estimate_tokens("a" * 39) == 10  # Should round up
    
    def test_response_usage_calculation(self):
        """Test that response includes usage information"""
        # This would be tested with actual endpoint calls
        # Usage should include prompt_tokens, completion_tokens, total_tokens
        pass