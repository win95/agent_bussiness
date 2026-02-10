# config/llm_config.py
"""
Unified LLM Configuration for Hotel AI PMS System
Manages OpenAI and Ollama API configuration with automatic provider selection
"""

import os
import logging
from typing import Dict, Any, Optional, List
from enum import Enum

logger = logging.getLogger(__name__)

class LLMProvider(Enum):
    """Supported LLM providers"""
    OPENAI = "openai"
    OLLAMA = "ollama"
    AUTO = "auto"

def get_llm_config() -> Dict[str, Any]:
    """Get OpenAI LLM configuration from environment (legacy compatibility)"""
    return {
        "api_key": os.getenv("OPENAI_API_KEY", ""),
        "model": os.getenv("OPENAI_MODEL", "gpt-4"),
        "temperature": float(os.getenv("OPENAI_TEMPERATURE", "0.1")),
        "max_tokens": int(os.getenv("OPENAI_MAX_TOKENS", "4096")),
        "base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        "timeout": int(os.getenv("OPENAI_TIMEOUT", "30"))
    }

def get_openai_config() -> Dict[str, Any]:
    """Get OpenAI configuration"""
    return {
        "provider": "openai",
        "api_key": os.getenv("OPENAI_API_KEY", ""),
        "model": os.getenv("OPENAI_MODEL", "gpt-4"),
        "base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        "temperature": float(os.getenv("OPENAI_TEMPERATURE", "0.1")),
        "max_tokens": int(os.getenv("OPENAI_MAX_TOKENS", "4096")),
        "timeout": int(os.getenv("OPENAI_TIMEOUT", "30"))
    }

def get_ollama_config() -> Dict[str, Any]:
    """Get Ollama configuration"""
    return {
        "provider": "ollama",
        "model": os.getenv("OLLAMA_MODEL", "qwen3:30b-a3b"),
        "base_url": os.getenv("OLLAMA_BASE_URL", "http://192.168.19.142:11434"),
        "temperature": float(os.getenv("LLM_TEMPERATURE", "0.1")),
        "timeout": int(os.getenv("OLLAMA_TIMEOUT", "30")),
        "num_gpu": int(os.getenv("OLLAMA_NUM_GPU", "1")),
        "num_thread": int(os.getenv("OLLAMA_NUM_THREAD", "4")),
        "max_context": int(os.getenv("OLLAMA_MAX_CONTEXT", "2048")),
        "gpu_acceleration": os.getenv("OLLAMA_GPU_ACCELERATION", "false").lower() == "true"
    }

def get_active_llm_provider() -> str:
    """Get the active LLM provider based on configuration"""
    provider = os.getenv("LLM_PROVIDER", "auto").lower()
    
    if provider == "auto":
        # Auto mode: try OpenAI first, fallback to Ollama
        if is_openai_available():
            return "openai"
        else:
            return "ollama"
    
    return provider

def get_provider_config(provider: Optional[str] = None) -> Dict[str, Any]:
    """Get configuration for specific LLM provider"""
    provider = provider or get_active_llm_provider()
    
    if provider == "openai":
        return get_openai_config()
    elif provider == "ollama":
        return get_ollama_config()
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")

def get_auto_llm_config() -> Dict[str, Any]:
    """Auto-select best available LLM provider configuration"""
    provider = get_active_llm_provider()
    config = get_provider_config(provider)
    config["auto_selected"] = True
    config["selected_provider"] = provider
    return config

def is_openai_available() -> bool:
    """Check if OpenAI is properly configured"""
    api_key = os.getenv("OPENAI_API_KEY", "")
    return bool(api_key and api_key.strip() and api_key != "sk-placeholder-key")

def is_ollama_available() -> bool:
    """Check if Ollama is configured"""
    base_url = os.getenv("OLLAMA_BASE_URL", "")
    return bool(base_url and base_url.strip())

def get_available_providers() -> List[str]:
    """Get list of available LLM providers"""
    providers = []
    if is_openai_available():
        providers.append("openai")
    if is_ollama_available():
        providers.append("ollama")
    return providers

def validate_any_llm_config() -> bool:
    """Validate that essential LLM configuration is available"""
    available_providers = get_available_providers()
    return len(available_providers) > 0

def validate_provider_config(provider: str) -> bool:
    """Validate configuration for specific provider"""
    if provider == "openai":
        return is_openai_available()
    elif provider == "ollama":
        return is_ollama_available()
    else:
        return False

def get_llm_fallback_chain() -> List[str]:
    """Get list of providers to try in order (fallback chain)"""
    provider = os.getenv("LLM_PROVIDER", "auto").lower()
    
    if provider == "openai":
        return ["openai"]
    elif provider == "ollama":
        return ["ollama"]
    else:  # auto
        chain = []
        if is_openai_available():
            chain.append("openai")
        if is_ollama_available():
            chain.append("ollama")
        return chain if chain else ["ollama"]  # Last resort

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