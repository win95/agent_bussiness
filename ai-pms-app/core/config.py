# ai-pms-app/core/config.py
"""
Configuration and settings management for AI PMS application.
Uses Pydantic BaseSettings for type-safe, environment-based configuration.
"""

from pydantic import Field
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
    ENVIRONMENT: Literal["development", "staging", "production"] = Field(
        default="development", description="Environment type"
    )

    # Neo4j Graph Database Configuration (DEPRECATED - use FalkorDB)
    # NEO4J_URI: str = Field(default="bolt://localhost:7687", description="Neo4j connection URI")
    # NEO4J_USERNAME: str = Field(default="neo4j", description="Neo4j username")
    # NEO4J_PASSWORD: str = Field(default="hotel_ai_password_2024", description="Neo4j password")
    # NEO4J_DATABASE: str = Field(default="neo4j", description="Neo4j database name")

    # FalkorDB Graph Database Configuration (replaces Neo4j)
    FALKORDB_HOST: str = Field(default="localhost", description="FalkorDB host")
    FALKORDB_PORT: int = Field(default=6379, description="FalkorDB port (Redis protocol)")
    FALKORDB_PASSWORD: str = Field(default="", description="FalkorDB password (optional)")
    FALKORDB_DATABASE: str = Field(default="hotel_ai", description="Graph name in FalkorDB")
    FALKORDB_USE_SSL: bool = Field(default=False, description="Use SSL connection")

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

    # LLM Provider Configuration
    LLM_PROVIDER: str = Field(default="auto", description="LLM provider: openai, ollama, auto")
    LLM_MODEL: str = Field(default="gpt-3.5-turbo", description="Default LLM model name")
    LLM_TEMPERATURE: float = Field(default=0.1, description="Default LLM temperature")
    LLM_MAX_TOKENS: int = Field(default=4096, description="Default LLM max tokens")
    LLM_TIMEOUT: int = Field(default=30, description="Default LLM timeout in seconds")

    # OpenAI Configuration
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key")
    OPENAI_MODEL: str = Field(default="gpt-4", description="OpenAI model name")
    OPENAI_BASE_URL: str = Field(default="https://api.openai.com/v1", description="OpenAI base URL")
    OPENAI_TEMPERATURE: float = Field(default=0.1, description="OpenAI temperature")
    OPENAI_MAX_TOKENS: int = Field(default=4096, description="OpenAI max tokens")
    OPENAI_TIMEOUT: int = Field(default=30, description="OpenAI timeout in seconds")

    # Ollama Configuration
    OLLAMA_BASE_URL: str = Field(default="http://192.168.19.142:11434", description="Ollama server URL")
    OLLAMA_MODEL: str = Field(default="qwen3:30b-a3b", description="Ollama model name")
    OLLAMA_TIMEOUT: int = Field(default=30, description="Ollama timeout in seconds")
    OLLAMA_GPU_ACCELERATION: bool = Field(default=False, description="Ollama GPU acceleration")
    OLLAMA_NUM_GPU: int = Field(default=1, description="Ollama number of GPUs")
    OLLAMA_NUM_THREAD: int = Field(default=4, description="Ollama number of threads")
    OLLAMA_MAX_CONTEXT: int = Field(default=2048, description="Ollama max context length")
    OLLAMA_DEFAULT_MODEL: str = Field(default="qwen3:30b-a3b", description="Default Ollama model (legacy)")

    # Security settings
    JWT_SECRET_KEY: str = Field(
        default="pms-agent-super-secret-jwt-key-change-in-production", description="JWT secret key"
    )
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
    LANGCHAIN_PROJECT: str = Field(default="pms-agent", description="LangSmith project name")
    LANGCHAIN_ENDPOINT: str = Field(default="https://api.smith.langchain.com", description="LangSmith endpoint")

    def get_llm_provider_config(self, provider: Optional[str] = None) -> dict:
        """Get configuration for specific LLM provider"""
        provider = provider or self.LLM_PROVIDER

        if provider == "openai":
            return {
                "provider": "openai",
                "model": self.OPENAI_MODEL,
                "temperature": self.OPENAI_TEMPERATURE,
                "max_tokens": self.OPENAI_MAX_TOKENS,
                "timeout": self.OPENAI_TIMEOUT,
                "api_key": self.OPENAI_API_KEY,
                "base_url": self.OPENAI_BASE_URL,
            }
        elif provider == "ollama":
            return {
                "provider": "ollama",
                "model": self.OLLAMA_MODEL,
                "temperature": self.LLM_TEMPERATURE,
                "timeout": self.OLLAMA_TIMEOUT,
                "base_url": self.OLLAMA_BASE_URL,
                "num_gpu": self.OLLAMA_NUM_GPU,
                "num_thread": self.OLLAMA_NUM_THREAD,
                "max_context": self.OLLAMA_MAX_CONTEXT,
                "gpu_acceleration": self.OLLAMA_GPU_ACCELERATION,
            }
        elif provider == "auto":
            # Auto mode: try OpenAI first, fallback to Ollama
            return self.get_auto_llm_config()
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")

    def get_auto_llm_config(self) -> dict:
        """Auto-select best available LLM provider"""
        # Try OpenAI if API key is available
        if self.OPENAI_API_KEY and self.OPENAI_API_KEY.strip():
            return self.get_llm_provider_config("openai")
        # Fallback to Ollama
        return self.get_llm_provider_config("ollama")

    def is_provider_available(self, provider: str) -> bool:
        """Check if LLM provider is properly configured"""
        if provider == "openai":
            return bool(self.OPENAI_API_KEY and self.OPENAI_API_KEY.strip())
        elif provider == "ollama":
            return True  # Ollama is considered available if URL is configured
        else:
            return False

    def get_available_providers(self) -> list:
        """Get list of configured LLM providers"""
        providers = []
        if self.is_provider_available("openai"):
            providers.append("openai")
        if self.is_provider_available("ollama"):
            providers.append("ollama")
        return providers

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Allow extra fields to be ignored during migration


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
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


# Legacy compatibility
def get_langchain_info():
    """Get LangChain compatibility information for legacy code."""
    try:
        import langchain

        return {
            "langchain_version": getattr(langchain, "__version__", "unknown"),
            "available": True,
            "core_available": True,
        }
    except ImportError:
        return {"langchain_version": "not_installed", "available": False, "core_available": False}
