# config/llm_config.py
"""
LLM Configuration for Real-Time Testing System
Manages OpenAI and LangSmith API configuration
"""

import os
from typing import Dict, Any, Optional

def get_llm_config() -> Dict[str, Any]:
    """Get OpenAI LLM configuration from environment"""
    return {
        "api_key": os.getenv("OPENAI_API_KEY", "your-openai-api-key-here"),
        "model": os.getenv("OPENAI_MODEL", "gpt-4"),
        "temperature": float(os.getenv("OPENAI_TEMPERATURE", "0.1")),
        "max_tokens": int(os.getenv("OPENAI_MAX_TOKENS", "2000"))
    }

def get_langsmith_config() -> Optional[Dict[str, Any]]:
    """Get LangSmith tracing configuration"""
    if not os.getenv("LANGSMITH_API_KEY"):
        return None
    return {
        "api_key": os.getenv("LANGSMITH_API_KEY"),
        "project": os.getenv("LANGSMITH_PROJECT", "pms-agent-testing")
    }

def validate_llm_config() -> bool:
    """Validate that essential LLM configuration is available"""
    llm_config = get_llm_config()
    
    # Check if API key is provided (not the placeholder)
    if llm_config["api_key"] == "your-openai-api-key-here":
        return False
    
    # Check if API key looks reasonable (length > 10)
    if len(llm_config["api_key"]) < 10:
        return False
    
    return True

def get_test_config() -> Dict[str, Any]:
    """Get testing configuration parameters"""
    return {
        "default_duration": int(os.getenv("TEST_DEFAULT_DURATION", "900")),  # 15 minutes
        "smoke_test_duration": int(os.getenv("TEST_SMOKE_DURATION", "60")),  # 1 minute
        "max_test_scenarios": int(os.getenv("TEST_MAX_SCENARIOS", "20")),
        "performance_threshold": float(os.getenv("TEST_PERFORMANCE_THRESHOLD", "0.8")),
        "enable_database_testing": os.getenv("TEST_ENABLE_DATABASE", "true").lower() == "true",
        "enable_optimization": os.getenv("TEST_ENABLE_OPTIMIZATION", "true").lower() == "true"
    }

def get_database_config() -> Dict[str, Any]:
    """Get database configuration for testing"""
    return {
        "neo4j": {
            "uri": os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            "username": os.getenv("NEO4J_USERNAME", "neo4j"),
            "password": os.getenv("NEO4J_PASSWORD", ""),
            "database": os.getenv("NEO4J_DATABASE", "neo4j")
        },
        "redis": {
            "url": os.getenv("REDIS_URL", "redis://localhost:6379"),
            "max_connections": int(os.getenv("REDIS_MAX_CONNECTIONS", "10"))
        }
    }