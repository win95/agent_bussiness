# ai-pms-app/core/config.py
"""
Configuration and settings management for the AI PMS application.
Uses Pydantic BaseSettings for type-safe, environment-based configuration.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Literal, Optional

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

    # Notification providers (Twilio, SendGrid, etc.)
    TWILIO_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""
    SENDGRID_API_KEY: str = ""

    # SSE Configuration (keeping all endpoints)
    SSE_ENABLED: bool = Field(True, description="Enable Server-Sent Events")
    SSE_HEARTBEAT_INTERVAL: int = Field(30, description="SSE heartbeat interval in seconds")
    SSE_MAX_CLIENTS: int = Field(100, description="Maximum concurrent SSE clients")

    # OpenAI Compatibility Configuration (from latest commit)
    AI_MODEL_NAME: str = Field("AM-Hotel", description="AI model identifier for OpenAI compatibility")
    
    # Agent System Configuration (NEW)
    AGENT_NAMING_AUTO_GENERATE: bool = Field(True, description="Auto-generate agent names using patterns")
    HIERARCHY_DEPARTMENT_DEPTH: int = Field(2, description="Organization hierarchy depth (Department → Division)")
    AGENT_NAME_HISTORY_LIMIT: int = Field(10, description="Agent name change history limit")
    INITIALIZE_AGENTS_ON_STARTUP: bool = Field(False, description="Auto-initialize production agents on startup")
    AGENT_UNIFIED_SCHEMA: bool = Field(True, description="Use unified personnel schema (Agent + Staff)")
    AGENT_STATUS_SYNC_ENABLED: bool = Field(True, description="Enable agent-staff status synchronization")
    
    # Agent Initialization Configuration
    AGENT_INITIALIZATION_MODE: str = Field("production", description="Initialization mode: demo|production|custom")
    AGENT_COUNT_PER_DIVISION: int = Field(2, description="Default agents per division for initialization")
    AGENT_MANAGEMENT_DEPARTMENTS: str = Field("all", description="Departments to initialize: all|core|custom")
    AGENT_SKILL_DISTRIBUTION: str = Field("balanced", description="Skill distribution: balanced|senior_heavy|junior_heavy")
    
    # Agent Performance Configuration
    AGENT_PERFORMANCE_TRACKING: bool = Field(True, description="Enable agent performance analytics")
    AGENT_EFFICIENCY_THRESHOLD: float = Field(70.0, description="Minimum efficiency score threshold")
    AGENT_WORKLOAD_MAX: int = Field(5, description="Maximum concurrent tasks per agent")
    AGENT_RESPONSE_TIMEOUT: int = Field(300, description="Agent response timeout in seconds")
    
    # Agent Security Configuration
    AGENT_PERMISSIONS_ENFORCED: bool = Field(True, description="Enforce agent permission checks")
    AGENT_AUDIT_LOGGING: bool = Field(True, description="Enable agent action audit logging")
    AGENT_SESSION_TIMEOUT: int = Field(3600, description="Agent session timeout in seconds")
    
    # Agent Integration Configuration
    AGENT_WEBHOOK_EVENTS: bool = Field(True, description="Enable agent webhook event notifications")
    AGENT_SSE_STREAMING: bool = Field(True, description="Enable agent real-time SSE updates")
    AGENT_WEBSOCKET_SUPPORT: bool = Field(True, description="Enable agent WebSocket connections")
    
    # Development & Testing Configuration
    AGENT_MOCK_DATA: bool = Field(False, description="Use mock agent data for testing")
    AGENT_DEBUG_MODE: bool = Field(False, description="Enable agent debug logging")
    AGENT_TEST_MODE: bool = Field(False, description="Run in test mode with limited agents")
    
    # Legacy Compatibility Configuration
    AGENT_LEGACY_MODE: bool = Field(False, description="Maintain compatibility with legacy agent system")
    STAFF_AGENT_BRIDGE_ENABLED: bool = Field(True, description="Enable staff-agent bridge functionality")
    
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


# Agent system configuration helpers
def get_agent_config() -> dict:
    """Get agent system configuration as dictionary"""
    return {
        "naming": {
            "auto_generate": settings.AGENT_NAMING_AUTO_GENERATE,
            "history_limit": settings.AGENT_NAME_HISTORY_LIMIT
        },
        "hierarchy": {
            "depth": settings.HIERARCHY_DEPARTMENT_DEPTH,
            "unified_schema": settings.AGENT_UNIFIED_SCHEMA
        },
        "initialization": {
            "mode": settings.AGENT_INITIALIZATION_MODE,
            "auto_startup": settings.INITIALIZE_AGENTS_ON_STARTUP,
            "agents_per_division": settings.AGENT_COUNT_PER_DIVISION,
            "departments": settings.AGENT_MANAGEMENT_DEPARTMENTS,
            "skill_distribution": settings.AGENT_SKILL_DISTRIBUTION
        },
        "performance": {
            "tracking": settings.AGENT_PERFORMANCE_TRACKING,
            "efficiency_threshold": settings.AGENT_EFFICIENCY_THRESHOLD,
            "workload_max": settings.AGENT_WORKLOAD_MAX,
            "response_timeout": settings.AGENT_RESPONSE_TIMEOUT
        },
        "security": {
            "permissions_enforced": settings.AGENT_PERMISSIONS_ENFORCED,
            "audit_logging": settings.AGENT_AUDIT_LOGGING,
            "session_timeout": settings.AGENT_SESSION_TIMEOUT
        },
        "integration": {
            "webhook_events": settings.AGENT_WEBHOOK_EVENTS,
            "sse_streaming": settings.AGENT_SSE_STREAMING,
            "websocket_support": settings.AGENT_WEBSOCKET_SUPPORT
        },
        "compatibility": {
            "legacy_mode": settings.AGENT_LEGACY_MODE,
            "staff_bridge": settings.STAFF_AGENT_BRIDGE_ENABLED,
            "status_sync": settings.AGENT_STATUS_SYNC_ENABLED
        },
        "development": {
            "mock_data": settings.AGENT_MOCK_DATA,
            "debug_mode": settings.AGENT_DEBUG_MODE,
            "test_mode": settings.AGENT_TEST_MODE
        }
    }


def is_production_mode() -> bool:
    """Check if running in production mode"""
    return (
        settings.ENVIRONMENT == "production" and
        settings.AGENT_INITIALIZATION_MODE == "production" and
        not settings.AGENT_MOCK_DATA and
        not settings.AGENT_TEST_MODE
    )


def is_development_mode() -> bool:
    """Check if running in development mode"""
    return (
        settings.ENVIRONMENT == "development" or
        settings.DEBUG or
        settings.AGENT_DEBUG_MODE
    )


def get_initialization_config() -> dict:
    """Get initialization configuration based on mode"""
    if settings.AGENT_INITIALIZATION_MODE == "demo":
        return {
            "agents_per_division": 1,
            "departments": ["housekeeping", "front_office"],
            "skill_distribution": "balanced",
            "include_management": False
        }
    elif settings.AGENT_INITIALIZATION_MODE == "production":
        return {
            "agents_per_division": settings.AGENT_COUNT_PER_DIVISION,
            "departments": "all" if settings.AGENT_MANAGEMENT_DEPARTMENTS == "all" else settings.AGENT_MANAGEMENT_DEPARTMENTS.split(","),
            "skill_distribution": settings.AGENT_SKILL_DISTRIBUTION,
            "include_management": True
        }
    else:  # custom
        return {
            "agents_per_division": settings.AGENT_COUNT_PER_DIVISION,
            "departments": settings.AGENT_MANAGEMENT_DEPARTMENTS.split(",") if settings.AGENT_MANAGEMENT_DEPARTMENTS != "all" else "all",
            "skill_distribution": settings.AGENT_SKILL_DISTRIBUTION,
            "include_management": True
        }


# Environment validation
def validate_agent_environment() -> list[str]:
    """Validate agent system environment and return warnings"""
    warnings = []
    
    # Check required configurations
    if not settings.NEO4J_PASSWORD:
        warnings.append("NEO4J_PASSWORD not set - database connection will fail")
    
    if settings.AGENT_UNIFIED_SCHEMA and not settings.AGENT_STATUS_SYNC_ENABLED:
        warnings.append("Unified schema requires status sync - enabling AGENT_STATUS_SYNC_ENABLED")
    
    if settings.INITIALIZE_AGENTS_ON_STARTUP and settings.AGENT_MOCK_DATA:
        warnings.append("Cannot initialize real agents with mock data - disabling AGENT_MOCK_DATA")
    
    if settings.AGENT_COUNT_PER_DIVISION > 10:
        warnings.append("High agent count per division may impact performance")
    
    if settings.AGENT_WORKLOAD_MAX > 10:
        warnings.append("High workload limit may cause agent overload")
    
    return warnings


# Print configuration on startup
def print_agent_config():
    """Print agent system configuration for debugging"""
    config = get_agent_config()
    
    print("🤖 Agent System Configuration:")
    print(f"   Mode: {settings.AGENT_INITIALIZATION_MODE}")
    print(f"   Unified Schema: {config['hierarchy']['unified_schema']}")
    print(f"   Auto-Initialize: {config['initialization']['auto_startup']}")
    print(f"   Agents per Division: {config['initialization']['agents_per_division']}")
    print(f"   Performance Tracking: {config['performance']['tracking']}")
    print(f"   Security Enforced: {config['security']['permissions_enforced']}")
    print(f"   Legacy Compatibility: {config['compatibility']['legacy_mode']}")
    
    # Validate and print warnings
    warnings = validate_agent_environment()
    if warnings:
        print("⚠️  Environment Warnings:")
        for warning in warnings:
            print(f"   - {warning}")