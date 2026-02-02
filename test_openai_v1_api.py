#!/usr/bin/env python3
"""
Test script for OpenAI v1 API conversion
Tests basic functionality without running full server
"""

import sys
import os
import json

# Add ai-pms-app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ai-pms-app'))

def test_basic_imports():
    """Test basic imports for v1 API"""
    print("🧪 Testing basic imports...")
    
    try:
        # Test core imports
        from models.api.openai_v1 import (
            ChatCompletionRequest, ChatCompletionResponse, 
            ModelList, ModelInfo, validate_chat_request
        )
        print("✅ OpenAI v1 models import successful")
        
        from api.routes.v1_chat import chat_router
        print("✅ Chat router import successful")
        
        from api.routes.v1_models import model_router
        print("✅ Model router import successful")
        
        from api.routes.v1_tools import tools_router
        print("✅ Tools router import successful")
        
        from api.v1_router import v1_router
        print("✅ Consolidated v1 router import successful")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_openai_request_validation():
    """Test OpenAI v1 request validation"""
    print("\n🧪 Testing OpenAI v1 request validation...")
    
    try:
        from models.api.openai_v1 import ChatCompletionRequest, validate_chat_request
        
        # Valid request
        valid_request = {
            "model": "hotel-ai",
            "messages": [
                {"role": "user", "content": "Hello, can you help me?"}
            ],
            "temperature": 0.7,
            "max_tokens": 100
        }
        
        request = ChatCompletionRequest(**valid_request)
        print("✅ Valid OpenAI v1 request created successfully")
        
        # Test validation
        validate_chat_request(request)
        print("✅ Request validation passed")
        
        # Test with function calling
        request_with_tools = ChatCompletionRequest(
            model="hotel-ai",
            messages=[
                {"role": "user", "content": "Book a room for 2 guests"}
            ],
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "create_reservation",
                        "description": "Create a hotel reservation",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "guest_name": {"type": "string"},
                                "number_of_guests": {"type": "integer"}
                            },
                            "required": ["guest_name", "number_of_guests"]
                        }
                    }
                }
            ]
        )
        print("✅ Request with function calling created successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Validation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_router_structure():
    """Test router structure and endpoints"""
    print("\n🧪 Testing router structure...")
    
    try:
        from api.v1_router import v1_router
        
        # Check router prefix
        print(f"✅ V1 router prefix: {v1_router.prefix}")
        
        # Check routes
        routes = []
        for route in v1_router.routes:
            if hasattr(route, 'path'):
                routes.append(f"{v1_router.prefix}{route.path}")
        
        expected_routes = [
            "/v1/chat/completions",
            "/v1/models", 
            "/v1/tools",
            "/v1/",
            "/v1/health",
            "/v1/metrics"
        ]
        
        print(f"✅ Available routes: {len(routes)}")
        for route in routes:
            print(f"   • {route}")
        
        # Check if expected routes exist
        missing_routes = [r for r in expected_routes if r not in routes]
        if missing_routes:
            print(f"⚠️  Missing routes: {missing_routes}")
        else:
            print("✅ All expected routes present")
        
        return len(missing_routes) == 0
        
    except Exception as e:
        print(f"❌ Router test failed: {e}")
        return False


def test_openai_response_format():
    """Test OpenAI v1 response format"""
    print("\n🧪 Testing OpenAI v1 response format...")
    
    try:
        from models.api.openai_v1 import ChatCompletionResponse, ModelList
        from datetime import datetime
        import time
        
        # Test chat completion response
        response_data = {
            "id": "chatcmpl-test123",
            "object": "chat.completion", 
            "created": int(time.time()),
            "model": "hotel-ai",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "Hello! I can help you with your hotel needs."
                },
                "finish_reason": "stop"
            }],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 15,
                "total_tokens": 25
            }
        }
        
        response = ChatCompletionResponse(**response_data)
        print("✅ Chat completion response format valid")
        
        # Test model list response
        models_data = {
            "object": "list",
            "data": [
                {
                    "id": "hotel-ai",
                    "object": "model",
                    "created": int(time.time()),
                    "owned_by": "hotel-ai-system"
                }
            ]
        }
        
        models = ModelList(**models_data)
        print("✅ Model list response format valid")
        
        return True
        
    except Exception as e:
        print(f"❌ Response format test failed: {e}")
        return False


def test_hotel_integration():
    """Test hotel workflow integration"""
    print("\n🧪 Testing hotel workflow integration...")
    
    try:
        from api.routes.v1_chat import convert_openai_to_hotel_request, convert_hotel_to_openai_response
        from models.api.openai_v1 import ChatCompletionRequest
        from models.api.dynamic import DynamicRequest
        
        # Test request conversion
        openai_request = ChatCompletionRequest(
            model="hotel-ai",
            messages=[
                {"role": "user", "content": "I need to book a room for John Doe"}
            ],
            temperature=0.7
        )
        
        hotel_request = convert_openai_to_hotel_request(openai_request)
        print("✅ OpenAI to hotel request conversion successful")
        
        assert isinstance(hotel_request, DynamicRequest)
        assert hotel_request.request_text == "I need to book a room for John Doe"
        assert hotel_request.request_source == "client"
        
        # Test response conversion
        hotel_response = {
            "result_message": "Booking created successfully for John Doe",
            "assigned_agent": "agent-123",
            "status": "completed"
        }
        
        openai_response = convert_hotel_to_openai_response(
            hotel_response, openai_request, "thread-123"
        )
        print("✅ Hotel to OpenAI response conversion successful")
        
        assert openai_response.model == "hotel-ai"
        assert openai_response.choices[0]["message"]["content"] == "Booking created successfully for John Doe"
        assert openai_response.thread_id == "thread-123"
        
        return True
        
    except Exception as e:
        print(f"❌ Hotel integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("🚀 Testing OpenAI v1 API Conversion")
    print("=" * 50)
    
    tests = [
        ("Basic Imports", test_basic_imports),
        ("Request Validation", test_openai_request_validation), 
        ("Router Structure", test_router_structure),
        ("Response Format", test_openai_response_format),
        ("Hotel Integration", test_hotel_integration)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name}: PASSED")
            else:
                print(f"❌ {test_name}: FAILED")
        except Exception as e:
            print(f"❌ {test_name}: ERROR - {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All tests passed! OpenAI v1 API conversion successful!")
        return 0
    else:
        print("⚠️  Some tests failed. Check the implementation.")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)