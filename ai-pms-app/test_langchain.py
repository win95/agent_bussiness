#!/usr/bin/env python3
"""
Quick test for langchain_core fixes
"""

import sys
sys.path.insert(0, '/app')

try:
    from core.langchain_compat import get_langchain_info, SystemMessage, HumanMessage, AIMessage, tool
    
    langchain_info = get_langchain_info()
    print(f"✅ LangChain Status: {langchain_info['available']}")
    print(f"✅ Version: {langchain_info['version']}")
    
    # Test message creation
    system_msg = SystemMessage(content="Test system message")
    human_msg = HumanMessage(content="Test human message") 
    ai_msg = AIMessage(content="Test AI message")
    
    print("✅ Message Types Working:")
    print(f"  SystemMessage: {type(system_msg).__name__}")
    print(f"  HumanMessage: {type(human_msg).__name__}")
    print(f"  AIMessage: {type(ai_msg).__name__}")
    
    # Test tool decorator
    @tool(description="Test tool for validation")
    def test_tool(input_data: str) -> str:
        return f"Processed: {input_data}"
    
    result = test_tool.run("test input")
    print(f"✅ Tool System: {result}")
    
    print(f"🎉 SUCCESS: All langchain_core functionality working!")
    sys.exit(0)
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)