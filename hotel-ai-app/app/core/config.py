# hotel-ai-app/app/core/config.py
"""
Configuration and settings management for the hotel-ai application.
Uses Pydantic BaseSettings for type-safe, environment-based configuration.
"""

# hotel-ai-app/app/core/config.py
"""
Configuration and settings management for hotel-ai application.
Uses Pydantic BaseSettings for type-safe, environment-based configuration.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Literal, Optional

class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file"""
    
    APP_NAME: str = "Hotel AI System"
    DEBUG: bool = Field(default=False, description="Enable debug mode")
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    
    # Neo4j Configuration
    NEO4J_URI: str = Field(default="bolt://localhost:7687", description="Neo4j bolt protocol URI")
    NEO4J_USERNAME: str = Field(default="neo4j", description="Neo4j username")
    NEO4J_PASSWORD: str = Field(default="hotel_mock_password", description="Neo4j password")
    NEO4J_DATABASE: str = Field(default="neo4j", description="Neo4j database name")
    
    # API Configuration  
    API_HOST: str = Field(default="0.0.0.0", description="API host address")
    API_PORT: int = Field(default=8000, description="API port")
    API_WORKERS: int = Field(default=4, description="Number of API worker processes")
    CORS_ORIGINS: List[str] = Field(
        default=["*"],
        description="CORS allowed origins"
    )
    CORS_ALLOW_CREDENTIALS: bool = Field(default=True, description="Allow credentials in CORS requests")
    
    # FastAPI Configuration
    FASTAPI_RELOAD: bool = Field(default=True, description="Enable auto-reload for development")
    LOG_LEVEL: str = Field(default="INFO", description="Application log level")
    
    # Database Configuration
    DATABASE_URL: str = Field(
        default="sqlite:///hotel_ai.db",
        description="Database connection URL (fallback to SQLite)")
    )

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

    # Redis (for cache/session if needed)
    REDIS_URL: str = "redis://redis:6379/0"

    # LLM Configuration
    LLM_MODEL: str = "llama3"
    LLM_TEMPERATURE: float = 0.1

    # Notification providers (Twilio, SendGrid, etc.)
    TWILIO_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""
    SENDGRID_API_KEY: str = ""

    # LangSmith Tracing
    LANGCHAIN_TRACING_V2: bool = True
    LANGCHAIN_API_KEY: Optional[str] = Field(
        'lsv2_pt_ab43537f4687416fc1633a660b18e5f2738342e5f5cd4',
        description="LangSmith tracing key"
    )
    LANGCHAIN_PROJECT: str = "pr-aching-adrenalin-19"
    LANGCHAIN_ENDPOINT: str = "https://api.smith.langchain.com"

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()