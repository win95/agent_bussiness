# ai-pms-app/core/config.py
"""
Configuration and settings management for AI PMS application.
Uses Pydantic BaseSettings for type-safe, environment-based configuration.
"""

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from typing import Literal, Optional
import logging

logger = logging.getLogger(__name__)

class Settings(BaseSettings):
    """
    Application settings loaded from environment variables or .env file.
    """
    
    # Application
    APP_NAME: str = Field(default="Hotel AI System", description="Application name")
    DEBUG: bool = Field(default=False, description="Debug mode flag")
    ENVIRONMENT: Literal["development", "staging", "production"] = Field(default="development", description="Environment type")
    
    # ERP Configuration
    ERP_TYPE: Literal["tryton", "erpnext"] = Field(default="tryton", description="Type of ERP backend")
    
    # ERPNext settings
    ERPNEXT_URL: str = Field(default="", description="ERPNext site URL (e.g., https://your-site.erpnext.com)")
    ERPNEXT_API_KEY: str = Field(default="", description="ERPNext API key")
    ERPNEXT_API_SECRET: str = Field(default="", description="ERPNext API secret")
    
    # Neo4j Graph Database Configuration
    NEO4J_URI: str = Field(default="bolt://localhost:7687", description="Neo4j connection URI for graph database")
    NEO4J_USERNAME: str = Field(default="neo4j", description="Neo4j username")
    NEO4J_PASSWORD: str = Field(default="hotel_ai_password_2024", description="Neo4j password")
    NEO4J_DATABASE: str = Field(default="neo4j", description="Neo4j database name")
    
    # Redis Configuration
    REDIS_URL: str = Field(default="redis://localhost:6379/0", description="Redis connection URL")
    REDIS_CACHE_URL: str = Field(default="redis://localhost:6379/1", description="Redis cache URL")
    REDIS_SESSION_URL: str = Field(default="redis://localhost:6379/2", description="Redis session URL")
    REDIS_SOCKETIO_URL: str = Field(default="redis://localhost:6379/3", description="Redis Socket.IO URL")
    REDIS_QUEUE_URL: str = Field(default="redis://localhost:6379/4", description="Redis queue URL")
    REDIS_PUBSUB_URL: str = Field(default="redis://localhost:6379/5", description="Redis pub/sub URL")
    
    # API Configuration
    API_HOST: str = Field(default="0.0.0.0", description="API host")
    API_PORT: int = Field(default=8000, description="API port")
    API_WORKERS: int = Field(default=4, description="Number of worker processes")
    CORS_ORIGINS: str = Field(default='["*"]', description="CORS allowed origins")
    CORS_ALLOW_CREDENTIALS: bool = Field(default=True, description="CORS allow credentials")
    
    # FastAPI Configuration
    FASTAPI_RELOAD: bool = Field(default=True, description="FastAPI auto-reload")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    
    # Database Configuration (fallback)
    DATABASE_URL: str = Field(default="sqlite:///hotel_ai.db", description="Fallback database URL")
    
    # LLM Configuration
    LLM_MODEL: str = Field(default="gpt-3.5-turbo", description="LLM model name")
    LLM_TEMPERATURE: float = Field(default=0.1, description="LLM temperature")
    LLM_BASE_URL: str = Field(default="https://api.openai.com/v1", description="LLM base URL")
    OPENAI_API_KEY: str = Field(default="sk-placeholder-key", description="OpenAI API key")
    
    # Ollama Configuration
    OLLAMA_BASE_URL: str = Field(default="http://192.168.19.142:11434", description="Ollama server URL")
    OLLAMA_TIMEOUT: int = Field(default=30, description="Ollama timeout in seconds")
    OLLAMA_GPU_ACCELERATION: bool = Field(default=False, description="Ollama GPU acceleration")
    OLLAMA_NUM_GPU: int = Field(default=1, description="Ollama number of GPUs")
    OLLAMA_NUM_THREAD: int = Field(default=4, description="Ollama number of threads")
    OLLAMA_MAX_CONTEXT: int = Field(default=2048, description="Ollama max context length")
    OLLAMA_DEFAULT_MODEL: str = Field(default="qwen3:30b-instruct", description="Default Ollama model")
    
    # Graphiti Knowledge Graph Configuration
    GRAPHITI_API_KEY: str = Field(default="", description="Graphiti API key")
    GRAPHITI_BASE_URL: str = Field(default="http://localhost:8000", description="Graphiti base URL")
    GRAPHITI_TELEMETRY_ENABLED: bool = Field(default=False, description="Graphiti telemetry")
    GRAPHITI_SEMAPHORE_LIMIT: int = Field(default=10, description="Graphiti semaphore limit")
    
    # Security settings
    JWT_SECRET_KEY: str = Field(default="hotel-ai-super-secret-jwt-key-change-in-production", description="JWT secret key")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, description="Access token expiry in minutes")
    ENABLE_RATE_LIMITING: bool = Field(default=True, description="Enable rate limiting")
    MAX_REQUESTS_PER_MINUTE: int = Field(default=100, description="Max requests per minute")
    ENABLE_API_KEY_AUTH: bool = Field(default=True, description="Enable API key authentication")
    API_KEY_LENGTH: int = Field(default=32, description="API key length")
    
    # Production Optimizations
    PROD_IS_PRODUCTION: bool = Field(default=False, description="Production mode flag")
    PROD_DEBUG_MODE: bool = Field(default=False, description="Production debug mode")
    PROD_ENABLE_CONNECTION_POOLING: bool = Field(default=True, description="Enable connection pooling")
    PROD_MAX_POOL_CONNECTIONS: int = Field(default=100, description="Max pool connections")
    PROD_ENABLE_REDIS_CACHE: bool = Field(default=True, description="Enable Redis caching")
    PROD_CACHE_TTL_SECONDS: int = Field(default=300, description="Cache TTL in seconds")
    PROD_ENABLE_RATE_LIMITING: bool = Field(default=True, description="Enable production rate limiting")
    PROD_REQUESTS_PER_MINUTE: int = Field(default=1000, description="Production max requests per minute")
    PROD_ENABLE_METRICS: bool = Field(default=True, description="Enable metrics collection")
    PROD_METRICS_RETENTION_DAYS: int = Field(default=30, description="Metrics retention days")
    PROD_ENABLE_REQUEST_TRACING: bool = Field(default=False, description="Enable request tracing")
    PROD_ENABLE_DATA_COMPRESSION: bool = Field(default=True, description="Enable data compression")
    PROD_MAX_RESPONSE_SIZE_MB: int = Field(default=10, description="Max response size in MB")
    PROD_ENABLE_RESPONSE_STREAMING: bool = Field(default=True, description="Enable response streaming")
    PROD_ENABLE_HORIZONTAL_SCALING: bool = Field(default=False, description="Enable horizontal scaling")
    PROD_MAX_CONCURRENT_TESTS: int = Field(default=50, description="Max concurrent tests")
    PROD_HEALTH_CHECK_INTERVAL: int = Field(default=30, description="Health check interval")
    PROD_ENABLE_DETAILED_HEALTH_CHECKS: bool = Field(default=True, description="Enable detailed health checks")
    
    # LangSmith Tracing
    LANGCHAIN_TRACING_V2: bool = Field(default=False, description="LangSmith tracing enabled")
    LANGCHAIN_API_KEY: str = Field(default="", description="LangSmith API key")
    LANGCHAIN_PROJECT: str = Field(default="hotel-ai", description="LangSmith project name")
    LANGCHAIN_ENDPOINT: str = Field(default="https://api.smith.langchain.com", description="LangSmith endpoint")
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Create global settings instance
settings = Settings()

# Logging configuration
def setup_logging():
    """Setup logging configuration based on settings."""
    import sys
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    if settings.DEBUG:
        logging.basicConfig(level=logging.DEBUG, format=log_format, stream=sys.stdout)
    else:
        logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL), format=log_format, stream=sys.stdout)
    
    logger.info(f"Logging configured with level: {settings.LOG_LEVEL}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug mode: {settings.DEBUG}")

# Initialize logging
setup_logging()

# Global function for compatibility
def get_current_timestamp() -> str:
    """Get current timestamp as ISO string."""
    from datetime import datetime
    return datetime.utcnow().isoformat()

# Legacy compatibility
def get_langchain_info():
    """Get LangChain compatibility information for legacy code."""
    try:
        import langchain
        return {
            "langchain_version": getattr(langchain, "__version__", "unknown"),
            "available": True,
            "core_available": True
        }
    except ImportError:
        return {
            "langchain_version": "not_installed",
            "available": False,
            "core_available": False
        }