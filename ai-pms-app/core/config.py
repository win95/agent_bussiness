# ai-pms-app/core/config.py
"""
Configuration and settings management for the AI PMS application.
Uses Pydantic BaseSettings for type-safe, environment-based configuration.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Literal, Optional
import logging

# Check langchain compatibility early
logger = logging.getLogger(__name__)

class Settings(BaseSettings):
    """
    Application settings loaded from environment variables or .env file.
    """

    # Application
    APP_NAME: str = "Hotel AI System"
    DEBUG: bool = False
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"

    # ERP Configuration
    ERP_TYPE: Literal["tryton", "erpnext"] = Field("tryton", description="Type of ERP backend")

    # ERPNext settings
    ERPNEXT_URL: str = Field("", description="ERPNext site URL (e.g., https://your-site.erpnext.com)")
    ERPNEXT_API_KEY: str = ""
    ERPNEXT_API_SECRET: str = ""

    # Neo4j Graph Database Configuration
    NEO4J_URI: str = Field(
        "neo4j://neo4j:7687",
        description="Neo4j connection URI for graph database"
    )
    NEO4J_USERNAME: str = Field(
        "neo4j", 
        description="Neo4j username"
    )
    NEO4J_PASSWORD: str = Field(
        "password", 
        description="Neo4j password"
    )
    GRAPHITI_DATABASE: str = Field(
        "neo4j",
        description="Neo4j database name for Graphiti integration"
    )

    # Graphiti Knowledge Graph Configuration
    GRAPHITI_API_KEY: Optional[str] = Field(
        None,
        description="OpenAI API key for Graphiti LLM integration"
    )
    GRAPHITI_BASE_URL: str = Field(
        "http://localhost:8000",
        description="Graphiti service base URL"
    )
    GRAPHITI_TELEMETRY_ENABLED: bool = Field(
        False,
        description="Enable Graphiti telemetry (opt-in)"
    )
    GRAPHITI_SEMAPHORE_LIMIT: int = Field(
        10,
        description="Concurrent operation limit for Graphiti"
    )

    # Simplified Redis Configuration (3 databases)
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_CACHE_DB: int = Field(0, description="Redis database for caching")
    REDIS_SESSIONS_DB: int = Field(1, description="Redis database for sessions")
    REDIS_SSE_DB: int = Field(2, description="Redis database for SSE state")

    # LLM Configuration (User Setup)
    LLM_PROVIDER: Literal["openai", "ollama"] = Field("ollama", description="LLM provider")
    LLM_MODEL: str = "llama3"  # Will be qwen3-coder:30b
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = Field(4096, description="Maximum tokens for LLM responses")
    OLLAMA_BASE_URL: str = Field("", description="Complete Ollama base URL including path")
    OLLAMA_TIMEOUT: int = Field(60, description="Ollama request timeout in seconds")
    OPENAI_MODEL: str = Field("", description="OpenAI model name")
    OPENAI_API_KEY: Optional[str] = None

    # OpenAI Compatibility Configuration
    AI_MODEL_NAME: str = Field("AM-Hotel", description="AI model identifier for OpenAI compatibility")

    # Notification providers (Twilio, SendGrid, etc.)
    TWILIO_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""
    SENDGRID_API_KEY: str = ""

    # SSE Configuration (keeping all endpoints)
    SSE_ENABLED: bool = Field(True, description="Enable Server-Sent Events")
    SSE_HEARTBEAT_INTERVAL: int = Field(30, description="SSE heartbeat interval in seconds")
    SSE_MAX_CLIENTS: int = Field(100, description="Maximum concurrent SSE clients")

    # Multi-Property Configuration
    PROPERTY_TYPE_DEFAULT: Literal["hotel", "apartment", "mixed"] = Field(
        "hotel", 
        description="Default property type for the system"
    )
    APARTMENT_FEATURES_ENABLED: bool = Field(
        True,
        description="Enable apartment management features"
    )
    RESIDENTIAL_SERVICES_ENABLED: bool = Field(
        True,
        description="Enable residential services features"
    )
    ALLOW_MIXED_PROPERTY_TYPES: bool = Field(
        True,
        description="Allow both hotel and apartment properties in same system"
    )
    PROPERTY_LEVEL_AGENT_GROUPS: bool = Field(
        True,
        description="Enable property-specific agent group assignments"
    )
    
    # Apartment-Specific Settings
    DEFAULT_LEASE_TERM_MONTHS: int = Field(
        12,
        description="Default lease term in months for apartments"
    )
    SECURITY_DEPOSIT_MULTIPLIER: float = Field(
        1.5,
        description="Security deposit as multiplier of monthly rent"
    )
    TENANT_SCREENING_REQUIRED: bool = Field(
        True,
        description="Require tenant screening for all applications"
    )
    TENANT_SCREENING_THRESHOLD: int = Field(
        70,
        description="Minimum screening score for tenant approval (0-100)"
    )
    AUTOMATIC_RENT_REMINDERS: bool = Field(
        True,
        description="Enable automatic rent payment reminders"
    )
    MAINTENANCE_AUTO_ASSIGNMENT: bool = Field(
        True,
        description="Automatically assign maintenance requests to available agents"
    )
    APARTMENT_ANALYTICS_ENABLED: bool = Field(
        True,
        description="Enable apartment-specific analytics and reporting"
    )
    
    # Property Management System Integration Settings
    INTEGRATION_YARDI_ENABLED: bool = Field(
        False,
        description="Enable Yardi property management integration"
    )
    INTEGRATION_REALPAGE_ENABLED: bool = Field(
        False,
        description="Enable RealPage property management integration"
    )
    INTEGRATION_APPFOLIO_ENABLED: bool = Field(
        False,
        description="Enable AppFolio property management integration"
    )
    
    # LangSmith Tracing
    LANGCHAIN_TRACING_V2: bool = True
    LANGCHAIN_API_KEY: Optional[str] = Field(
        'lsv2_pt_ab43537f4687416fc1633a660b18e5f2738342e5f5cd4',
        description="LangSmith tracing key"
    )
    LANGCHAIN_PROJECT: str = "pr-aching-adrenalin-19"
    LANGCHAIN_ENDPOINT: str = "https://api.smith.langchain.com"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Check langchain compatibility
        try:
            from core.langchain_compat import get_langchain_info
            langchain_info = get_langchain_info()
            if not langchain_info["available"]:
                logger.warning(f"langchain_core not available: {langchain_info}")
            else:
                logger.info(f"langchain_core version {langchain_info['version']} loaded")
        except Exception as e:
            logger.error(f"Failed to check langchain compatibility: {e}")

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()