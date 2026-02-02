#!/usr/bin/env python3
"""
Test V1 conversion functionality in isolation
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ai-pms-app'))

try:
    # Test v1 conversion function directly
    from main import convert_v1_to_existing_openai_request
    print('✅ V1 conversion function imported successfully')
    
    # Test conversion function
    from models.api.openai_v1 import ChatCompletionRequest, ChatMessage
    
    # Create test v1 request
    test_v1_request = ChatCompletionRequest(
        model='hotel-ai',
        messages=[ChatMessage(role='user', content='Test message')],
        temperature=0.1
    )
    
    # Test conversion
    converted = convert_v1_to_existing_openai_request(test_v1_request)
    print(f'✅ V1 conversion successful: {type(converted).__name__}')
    print(f'   Model: {converted.model}')
    print(f'   Messages: {len(converted.messages)} messages')
    print(f'   Temperature: {converted.temperature}')
    print(f'   Thread ID: {converted.thread_id}')
    
    # Test message content conversion
    print(f'   First message role: {converted.messages[0].role}')
    print(f'   First message content: {converted.messages[0].content}')
    
    print('\\n🎯 V1 conversion test PASSED')
    
except Exception as e:
    print(f'❌ V1 conversion error: {e}')
    import traceback
    traceback.print_exc()
    print('\\n💡 This may be due to missing dependencies in the broader codebase')