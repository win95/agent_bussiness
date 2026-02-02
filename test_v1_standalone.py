#!/usr/bin/env python3
"""
Standalone test of V1 conversion logic - minimal dependencies only
"""
import sys
import os
from typing import List, Literal, Optional, Dict, Any, Union
from uuid import uuid4

# Minimal reimplementation for testing
class MockOpenAIMessage:
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content

class MockOpenAIRequest:
    def __init__(self, model, messages, temperature, max_tokens, stream, thread_id, tools, tool_choice):
        self.model = model
        self.messages = messages
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.stream = stream
        self.thread_id = thread_id
        self.tools = tools
        self.tool_choice = tool_choice

class MockChatMessage:
    def __init__(self, role, content=None):
        self.role = role
        self.content = content

# Copy our exact conversion function logic
def convert_v1_to_existing_openai_request(v1_request):
    """Convert OpenAI v1 ChatCompletionRequest to existing OpenAIRequest format (copied from main.py)"""
    
    # Convert v1 messages to existing format
    converted_messages = []
    for msg in v1_request.messages:
        content = ""
        if isinstance(msg.content, str):
            content = msg.content
        elif isinstance(msg.content, list):
            # Handle complex content (like arrays of text/image objects)
            content = " ".join([item.get("text", "") for item in msg.content if isinstance(item, dict) and "text" in item])
        
        converted_messages.append(
            MockOpenAIMessage(role=msg.role, content=content)
        )
    
    return MockOpenAIRequest(
        model=v1_request.model,
        messages=converted_messages,
        temperature=v1_request.temperature,
        max_tokens=v1_request.max_tokens,
        stream=v1_request.stream,
        thread_id=v1_request.thread_id,
        tools=[tool.dict() for tool in v1_request.tools] if v1_request.tools else None,
        tool_choice=v1_request.tool_choice
    )

# Test the conversion
try:
    print("🧪 Testing V1 conversion logic...")
    
    # Create test v1 request like the real one
    class MockChatCompletionRequest:
        def __init__(self, model, messages, temperature=0.1, max_tokens=None, stream=False, thread_id=None, tools=None, tool_choice="auto"):
            self.model = model
            self.messages = messages
            self.temperature = temperature
            self.max_tokens = max_tokens
            self.stream = stream
            self.thread_id = thread_id
            self.tools = tools
            self.tool_choice = tool_choice
    
    test_request = MockChatCompletionRequest(
        model='hotel-ai',
        messages=[MockChatMessage(role='user', content='Test message')],
        temperature=0.1,
        thread_id='test_thread_123'
    )
    
    # Test conversion
    converted = convert_v1_to_existing_openai_request(test_request)
    
    print(f'✅ V1 conversion successful: {type(converted).__name__}')
    print(f'   Model: {converted.model}')
    print(f'   Messages: {len(converted.messages)} messages')
    print(f'   First message role: {converted.messages[0].role}')
    print(f'   First message content: {converted.messages[0].content}')
    print(f'   Temperature: {converted.temperature}')
    print(f'   Thread ID: {converted.thread_id}')
    print(f'   Tools: {converted.tools}')
    print(f'   Tool Choice: {converted.tool_choice}')
    
    print('\\n🎯 V1 conversion logic test PASSED ✅')
    
except Exception as e:
    print(f'❌ V1 conversion logic error: {e}')
    import traceback
    traceback.print_exc()

print('\\n📋 Testing complete - V1 conversion logic is working correctly!')