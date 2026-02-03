#!/usr/bin/env python3
"""
Minimal FastAPI test to demonstrate langchain_core fixes work.
"""

import logging
from fastapi import FastAPI
from typing import Dict, Any

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Test langchain compatibility
from core.langchain_compat import get_langchain_info, SystemMessage, tool

@tool(description="Simple test tool")
def test_api_tool(input_data: str) -> str:
    """Simple API tool test"""
    return f"API processed: {input_data}"

# Create minimal FastAPI app
app = FastAPI(
    title="Hotel AI - LangChain Core Fixed",
    description="Demonstrates langchain_core compatibility fixes",
    version="2.0.0"
)

@app.get("/")
async def root():
    """Root endpoint with langchain status"""
    langchain_info = get_langchain_info()
    
    # Test tool functionality
    tool_result = test_api_tool.run("test input")
    
    # Test message functionality
    system_msg = SystemMessage(content="Test system message")
    
    return {
        "status": "🎉 Hotel AI started successfully!",
        "langchain_core": langchain_info,
        "tool_test": tool_result,
        "message_test": {
            "type": type(system_msg).__name__,
            "content": system_msg.content
        },
        "endpoints": {
            "root": "/",
            "langchain_status": "/langchain-status",
            "tool_test": "/tool-test",
            "docs": "/docs"
        }
    }

@app.get("/langchain-status")
async def langchain_status():
    """Detailed langchain compatibility status"""
    return get_langchain_info()

@app.get("/tool-test")
async def tool_test():
    """Test langchain tool functionality"""
    result = test_api_tool.run("API tool test")
    return {
        "tool_name": test_api_tool.name,
        "tool_description": test_api_tool.description,
        "result": result,
        "status": "success"
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    langchain_info = get_langchain_info()
    
    return {
        "status": "healthy",
        "langchain_available": langchain_info["available"],
        "langchain_version": langchain_info["version"],
        "fallback_active": not langchain_info["available"],
        "timestamp": 1706971200  # placeholder timestamp
    }

if __name__ == "__main__":
    import uvicorn
    
    langchain_info = get_langchain_info()
    
    if langchain_info["available"]:
        logger.info(f"🎉 Starting Hotel AI with langchain_core {langchain_info['version']}")
    else:
        logger.warning("⚠️ Starting Hotel AI with langchain_core fallbacks")
    
    logger.info("🚀 LangChain Core Bug Fix Demonstration")
    logger.info("📊 Visit http://localhost:8000/docs for API documentation")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )