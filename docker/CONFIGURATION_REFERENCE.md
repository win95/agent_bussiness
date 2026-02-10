# Hotel AI System - Configuration Reference

This comprehensive reference provides detailed information about all environment variables and configuration options available in the Hotel AI System.

## 📋 Table of Contents

- [Core Application Variables](#core-application-variables)
- [Database Configuration Variables](#database-configuration-variables)
- [LLM Provider Variables](#llm-provider-variables)
- [OpenAI Configuration](#openai-configuration)
- [Ollama Configuration](#ollama-configuration)
- [API Server Configuration](#api-server-configuration)
- [Security and Authentication](#security-and-authentication)
- [Monitoring and Observability](#monitoring-and-observability)
- [Third-Party Integration Variables](#third-party-integration-variables)
- [Development-Specific Variables](#development-specific-variables)

---

## Core Application Variables

### `APP_NAME`
- **Description**: Application identification name used in logs and headers
- **Required**: No
- **Default**: `"Hotel AI System"`
- **Example**: `APP_NAME="My Hotel AI"`
- **Environment**: dev/prod/both
- **Notes**: Appears in API responses and monitoring dashboards

### `DEBUG`
- **Description**: Enable debug mode with verbose logging and error details
- **Required**: No
- **Default**: `false`
- **Example**: `DEBUG=true`
- **Environment**: development
- **Notes**: Should never be enabled in production for security

### `ENVIRONMENT`
- **Description**: Current environment type
- **Required**: No
- **Default**: `"development"`
- **Options**: `"development"`, `"staging"`, `"production"`
- **Example**: `ENVIRONMENT=production`
- **Environment**: dev/prod/both
- **Notes**: Affects logging, monitoring, and security settings

### `LOG_LEVEL`
- **Description**: Logging verbosity level
- **Required**: No
- **Default**: `"INFO"`
- **Options**: `"DEBUG"`, `"INFO"`, `"WARNING"`, `"ERROR"`, `"CRITICAL"`
- **Example**: `LOG_LEVEL=DEBUG`
- **Environment**: dev/prod/both
- **Notes**: DEBUG level includes detailed request/response information

---

## Database Configuration Variables

### Neo4j Graph Database

### `NEO4J_URI`
- **Description**: Neo4j database connection URI
- **Required**: Yes
- **Default**: `"neo4j://localhost:7687"`
- **Example**: `NEO4J_URI=bolt://neo4j:7687`
- **Environment**: dev/prod/both
- **Notes**: Use `neo4j://` for secured connections in production

### `NEO4J_USERNAME`
- **Description**: Neo4j database username
- **Required**: No
- **Default**: `"neo4j"`
- **Example**: `NEO4J_USERNAME=neo4j`
- **Environment**: dev/prod/both
- **Notes**: Change from default for production security

### `NEO4J_PASSWORD`
- **Description**: Neo4j database password
- **Required**: Yes
- **Default**: None (must be set)
- **Example**: `NEO4J_PASSWORD=your_strong_password_here`
- **Environment**: dev/prod/both
- **Notes**: Use strong password with at least 16 characters

### `NEO4J_DATABASE`
- **Description**: Neo4j database name
- **Required**: No
- **Default**: `"neo4j"`
- **Example**: `NEO4J_DATABASE=hotel_ai_prod`
- **Environment**: dev/prod/both
- **Notes**: Use separate databases for different environments

### `DATABASE_URL`
- **Description**: Fallback database connection (SQLite)
- **Required**: No
- **Default**: `"sqlite:///hotel_ai.db"`
- **Example**: `DATABASE_URL=postgresql://user:pass@localhost/db`
- **Environment**: dev/prod/both
- **Notes**: Used only when Neo4j is unavailable

### Neo4j Memory Configuration

### `NEO4J_dbms_memory_heap_initial__size`
- **Description**: Initial heap memory allocation
- **Required**: No
- **Default**: `"512M"`
- **Example**: `NEO4J_dbms_memory_heap_initial__size=1G`
- **Environment**: production
- **Notes**: Should be 25-50% of available RAM

### `NEO4J_dbms_memory_heap_max__size`
- **Description**: Maximum heap memory allocation
- **Required**: No
- **Default**: `"2G"`
- **Example**: `NEO4J_dbms_memory_heap_max__size=4G`
- **Environment**: production
- **Notes**: Should not exceed 50% of available RAM

### `NEO4J_dbms_memory_pagecache_size`
- **Description**: Memory for page caching
- **Required**: No
- **Default**: `"1G"`
- **Example**: `NEO4J_dbms_memory_pagecache_size=2G`
- **Environment**: production
- **Notes**: Improves query performance significantly

### Redis Cache System

### `REDIS_URL`
- **Description**: Main Redis connection for caching
- **Required**: Yes
- **Default**: `"redis://localhost:6379/0"`
- **Example**: `REDIS_URL=redis://redis:6379/0`
- **Environment**: dev/prod/both
- **Notes**: Database 0 used for main cache

### `REDIS_CACHE_URL`
- **Description**: Redis connection for cache store
- **Required**: No
- **Default**: `"redis://localhost:6379/1"`
- **Example**: `REDIS_CACHE_URL=redis://redis:6379/1`
- **Environment**: dev/prod/both
- **Notes**: Database 1 used for structured caching

### `REDIS_SESSION_URL`
- **Description**: Redis connection for user sessions
- **Required**: No
- **Default**: `"redis://localhost:6379/2"`
- **Example**: `REDIS_SESSION_URL=redis://redis:6379/2`
- **Environment**: dev/prod/both
- **Notes**: Database 2 used for session storage

### `REDIS_SOCKETIO_URL`
- **Description**: Redis connection for WebSocket support
- **Required**: No
- **Default**: `"redis://localhost:6379/3"`
- **Example**: `REDIS_SOCKETIO_URL=redis://redis:6379/3`
- **Environment**: dev/prod/both
- **Notes**: Database 3 used for Socket.IO adapters

### `REDIS_QUEUE_URL`
- **Description**: Redis connection for task queue
- **Required**: No
- **Default**: `"redis://localhost:6379/4"`
- **Example**: `REDIS_QUEUE_URL=redis://redis:6379/4`
- **Environment**: dev/prod/both
- **Notes**: Database 4 used for background tasks

### `REDIS_PUBSUB_URL`
- **Description**: Redis connection for pub/sub messaging
- **Required**: No
- **Default**: `"redis://localhost:6379/5"`
- **Example**: `REDIS_PUBSUB_URL=redis://redis:6379/5`
- **Environment**: dev/prod/both
- **Notes**: Database 5 used for real-time messaging

---

## LLM Provider Variables

### `LLM_PROVIDER`
- **Description**: LLM provider selection
- **Required**: No
- **Default**: `"auto"`
- **Options**: `"openai"`, `"ollama"`, `"auto"`
- **Example**: `LLM_PROVIDER=openai`
- **Environment**: dev/prod/both
- **Notes**: Auto mode tries OpenAI first, falls back to Ollama

### `LLM_MODEL`
- **Description**: Default LLM model name
- **Required**: No
- **Default**: `"gpt-3.5-turbo"`
- **Example**: `LLM_MODEL=qwen2.5:7b-instruct`
- **Environment**: dev/prod/both
- **Notes**: Overridden by provider-specific model settings

### `LLM_TEMPERATURE`
- **Description**: Default LLM temperature (creativity)
- **Required**: No
- **Default**: `0.1`
- **Range**: `0.0` to `2.0`
- **Example**: `LLM_TEMPERATURE=0.7`
- **Environment**: dev/prod/both
- **Notes**: Lower values = more deterministic, higher = more creative

### `LLM_MAX_TOKENS`
- **Description**: Default maximum tokens for LLM responses
- **Required**: No
- **Default**: `4096`
- **Range**: `1` to `128000`
- **Example**: `LLM_MAX_TOKENS=8192`
- **Environment**: dev/prod/both
- **Notes**: Depends on model context window size

### `LLM_TIMEOUT`
- **Description**: Default LLM request timeout in seconds
- **Required**: No
- **Default**: `30`
- **Range**: `5` to `300`
- **Example**: `LLM_TIMEOUT=60`
- **Environment**: dev/prod/both
- **Notes**: Increase for complex requests or slow models

---

## OpenAI Configuration

### `OPENAI_API_KEY`
- **Description**: OpenAI API authentication key
- **Required**: Yes (when using OpenAI provider)
- **Default**: None
- **Example**: `OPENAI_API_KEY=sk-your-openai-api-key-here`
- **Environment**: dev/prod/both
- **Notes**: Keep secret, never commit to version control

### `OPENAI_MODEL`
- **Description**: OpenAI model selection
- **Required**: No
- **Default**: `"gpt-4"`
- **Options**: `"gpt-3.5-turbo"`, `"gpt-4"`, `"gpt-4-turbo"`, `"gpt-4o"`
- **Example**: `OPENAI_MODEL=gpt-4o`
- **Environment**: dev/prod/both
- **Notes**: Different models have different capabilities and pricing

### `OPENAI_BASE_URL`
- **Description**: OpenAI API endpoint URL
- **Required**: No
- **Default**: `"https://api.openai.com/v1"`
- **Example**: `OPENAI_BASE_URL=https://api.openai.com/v1`
- **Environment**: dev/prod/both
- **Notes**: Override for OpenAI-compatible endpoints

### `OPENAI_TEMPERATURE`
- **Description**: OpenAI-specific temperature setting
- **Required**: No
- **Default**: `0.1`
- **Range**: `0.0` to `2.0`
- **Example**: `OPENAI_TEMPERATURE=0.2`
- **Environment**: dev/prod/both
- **Notes**: Overrides the general LLM_TEMPERATURE

### `OPENAI_MAX_TOKENS`
- **Description**: OpenAI-specific maximum tokens
- **Required**: No
- **Default**: `4096`
- **Range**: `1` to `128000`
- **Example**: `OPENAI_MAX_TOKENS=8000`
- **Environment**: dev/prod/both
- **Notes**: Must be compatible with chosen model

### `OPENAI_TIMEOUT`
- **Description**: OpenAI-specific timeout in seconds
- **Required**: No
- **Default**: `30`
- **Range**: `5` to `300`
- **Example**: `OPENAI_TIMEOUT=45`
- **Environment**: dev/prod/both
- **Notes**: Accounts for OpenAI API response times

---

## Ollama Configuration

### `OLLAMA_BASE_URL`
- **Description**: Ollama server base URL
- **Required**: Yes (when using Ollama provider)
- **Default**: `"http://localhost:11434"`
- **Example**: `OLLAMA_BASE_URL=http://192.168.1.100:11434`
- **Environment**: dev/prod/both
- **Notes**: Use host.docker.internal for Docker networking

### `OLLAMA_MODEL`
- **Description**: Default Ollama model
- **Required**: No
- **Default**: `"qwen2.5:7b-instruct"`
- **Example**: `OLLAMA_MODEL=llama3:8b-instruct`
- **Environment**: dev/prod/both
- **Notes**: Model must be available in Ollama server

### `OLLAMA_GPU_ACCELERATION`
- **Description**: Enable GPU acceleration for Ollama
- **Required**: No
- **Default**: `true`
- **Example**: `OLLAMA_GPU_ACCELERATION=false`
- **Environment**: dev/prod/both
- **Notes**: Requires GPU drivers and Ollama GPU support

### `OLLAMA_NUM_GPU`
- **Description**: Number of GPU layers to offload
- **Required**: No
- **Default**: `99`
- **Range**: `0` to `99`
- **Example**: `OLLAMA_NUM_GPU=50`
- **Environment**: production
- **Notes**: Higher values use more GPU memory but increase speed

### `OLLAMA_NUM_THREAD`
- **Description**: Number of CPU threads for Ollama
- **Required**: No
- **Default**: `8`
- **Range**: `1` to `32`
- **Example**: `OLLAMA_NUM_THREAD=16`
- **Environment**: production
- **Notes**: More threads improve parallel processing

### `OLLAMA_MAX_CONTEXT`
- **Description**: Maximum context window size
- **Required**: No
- **Default**: `4096`
- **Range**: `512` to `128000`
- **Example**: `OLLAMA_MAX_CONTEXT=8192`
- **Environment**: dev/prod/both
- **Notes**: Must be compatible with chosen model

---

---

## API Server Configuration

### `API_HOST`
- **Description**: API server bind address
- **Required**: No
- **Default**: `"0.0.0.0"`
- **Example**: `API_HOST=127.0.0.1`
- **Environment**: dev/prod/both
- **Notes**: Use 0.0.0.0 for Docker containers

### `API_PORT`
- **Description**: API server port number
- **Required**: No
- **Default**: `8000`
- **Range**: `1024` to `65535`
- **Example**: `API_PORT=8080`
- **Environment**: dev/prod/both
- **Notes**: Ensure port is not in use by other services

### `API_WORKERS`
- **Description**: Number of worker processes for API server
- **Required**: No
- **Default**: `1` (development), `4` (production)
- **Range**: `1` to `32`
- **Example**: `API_WORKERS=8`
- **Environment**: production
- **Notes**: More workers improve concurrent request handling

### `CORS_ORIGINS`
- **Description**: Allowed origins for CORS
- **Required**: No
- **Default**: `["*"]` (development), `[]` (production)
- **Example**: `CORS_ORIGINS=["http://localhost:3000", "https://myapp.com"]`
- **Environment**: dev/prod/both
- **Notes**: Important for web application security

### `CORS_ALLOW_CREDENTIALS`
- **Description**: Allow credentials in CORS requests
- **Required**: No
- **Default**: `false`
- **Example**: `CORS_ALLOW_CREDENTIALS=true`
- **Environment**: dev/prod/both
- **Notes**: Required for cookie-based authentication

### `FASTAPI_RELOAD`
- **Description**: Enable FastAPI auto-reload on code changes
- **Required**: No
- **Default**: `true` (development), `false` (production)
- **Example**: `FASTAPI_RELOAD=true`
- **Environment**: development
- **Notes**: Improves development experience

---

## Security and Authentication

### JWT Authentication

### `JWT_SECRET_KEY`
- **Description**: Secret key for JWT token signing
- **Required**: Yes (production)
- **Default**: `"development-secret-key"`
- **Example**: `JWT_SECRET_KEY=$(openssl rand -hex 32)`
- **Environment**: production
- **Notes**: Must be changed from default in production

### `ACCESS_TOKEN_EXPIRE_MINUTES`
- **Description**: JWT token expiration time
- **Required**: No
- **Default**: `30`
- **Range**: `5` to `1440` (24 hours)
- **Example**: `ACCESS_TOKEN_EXPIRE_MINUTES=60`
- **Environment**: dev/prod/both
- **Notes**: Balance between security and user experience

### Rate Limiting

### `ENABLE_RATE_LIMITING`
- **Description**: Enable API rate limiting
- **Required**: No
- **Default**: `false` (development), `true` (production)
- **Example**: `ENABLE_RATE_LIMITING=true`
- **Environment**: production
- **Notes**: Protects against API abuse

### `MAX_REQUESTS_PER_MINUTE`
- **Description**: Maximum requests per minute per IP
- **Required**: No
- **Default**: `100`
- **Range**: `10` to `10000`
- **Example**: `MAX_REQUESTS_PER_MINUTE=200`
- **Environment**: production
- **Notes**: Adjust based on expected traffic patterns

### API Key Authentication

### `ENABLE_API_KEY_AUTH`
- **Description**: Enable API key authentication
- **Required**: No
- **Default**: `false`
- **Example**: `ENABLE_API_KEY_AUTH=true`
- **Environment**: production
- **Notes**: For external API integrations

### `API_KEY_LENGTH`
- **Description**: Length of generated API keys
- **Required**: No
- **Default**: `32`
- **Range**: `16` to `64`
- **Example**: `API_KEY_LENGTH=48`
- **Environment**: production
- **Notes**: Longer keys are more secure

---

---

## Monitoring and Observability

---

## Third-Party Integration Variables

### LangSmith Tracing

### `LANGCHAIN_TRACING_V2`
- **Description**: Enable LangSmith v2 tracing
- **Required**: No
- **Default**: `false`
- **Example**: `LANGCHAIN_TRACING_V2=true`
- **Environment**: dev/prod/both
- **Notes**: Requires LANGCHAIN_API_KEY

### `LANGCHAIN_API_KEY`
- **Description**: LangSmith API key for tracing
- **Required**: No
- **Default**: None
- **Example**: `LANGCHAIN_API_KEY=lsv2_pt_your_key_here`
- **Environment**: dev/prod/both
- **Notes**: Get from LangSmith platform

### `LANGCHAIN_PROJECT`
- **Description**: LangSmith project name
- **Required**: No
- **Default**: `"hotel-ai-system"`
- **Example**: `LANGCHAIN_PROJECT=production-workflows`
- **Environment**: dev/prod/both
- **Notes**: Organizes traces in LangSmith dashboard

### Notification Services

### `TWILIO_ACCOUNT_SID`
- **Description**: Twilio account SID for SMS notifications
- **Required**: No
- **Default**: None
- **Example**: `TWILIO_ACCOUNT_SID=ACyour_sid_here`
- **Environment**: production
- **Notes**: Optional notification service

### `TWILIO_AUTH_TOKEN`
- **Description**: Twilio authentication token
- **Required**: No
- **Default**: None
- **Example**: `TWILIO_AUTH_TOKEN=your_auth_token_here`
- **Environment**: production
- **Notes**: Keep secret, never commit

### `SENDGRID_API_KEY`
- **Description**: SendGrid API key for email notifications
- **Required**: No
- **Default**: None
- **Example**: `SENDGRID_API_KEY=SG.your_key_here`
- **Environment**: production
- **Notes**: Optional email service integration

---

## Development-Specific Variables

### `DEMO_MODE`
- **Description**: Enable demo mode with sample data
- **Required**: No
- **Default**: `false`
- **Example**: `DEMO_MODE=true`
- **Environment**: development
- **Notes**: Creates demo agents and workflows automatically

### `MOCK_LLM_RESPONSES`
- **Description**: Mock LLM responses for testing
- **Required**: No
- **Default**: `false`
- **Example**: `MOCK_LLM_RESPONSES=true`
- **Environment**: development/testing
- **Notes**: Reduces API usage during testing

### `SKIP_DATABASE_INITIALIZATION`
- **Description**: Skip database schema initialization
- **Required**: No
- **Default**: `false`
- **Example**: `SKIP_DATABASE_INITIALIZATION=true`
- **Environment**: development
- **Notes**: Useful for testing with existing data

---

## 🔧 Configuration Validation

### Environment Variable Validation Script

```bash
#!/bin/bash
# validate-config.sh

echo "🔍 Validating environment configuration..."

# Define critical variables
critical_vars=(
    "NEO4J_PASSWORD"
    "LLM_PROVIDER"
    "REDIS_URL"
)

# Define provider-specific variables
provider_specific_vars() {
    case $1 in
        "openai")
            echo "OPENAI_API_KEY"
            ;;
        "ollama")
            echo "OLLAMA_BASE_URL"
            ;;
        "auto")
            echo "OPENAI_API_KEY"
            echo "OLLAMA_BASE_URL"
            ;;
    esac
}

# Check critical variables
missing_critical=()
for var in "${critical_vars[@]}"; do
    if [ -z "${!var}" ]; then
        missing_critical+=("$var")
    fi
done

if [ ${#missing_critical[@]} -gt 0 ]; then
    echo "❌ Missing critical variables: ${missing_critical[*]}"
    echo "These must be set in your environment file."
    exit 1
fi

# Check provider-specific variables
provider_vars=($(provider_specific_vars $LLM_PROVIDER))
missing_provider=()
for var in "${provider_vars[@]}"; do
    if [ -z "${!var}" ]; then
        missing_provider+=("$var")
    fi
done

if [ ${#missing_provider[@]} -gt 0 ]; then
    echo "⚠️  Missing variables for $LLM_PROVIDER provider: ${missing_provider[*]}"
    echo "These are recommended for optimal functionality."
fi

echo "✅ Environment configuration validation passed"
```

### Configuration Templates

#### Development Template (.env.development)
```bash
# Development Environment Configuration
DEBUG=true
ENVIRONMENT=development
LOG_LEVEL=DEBUG

# Database
NEO4J_URI=neo4j://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=dev_password_123
NEO4J_DATABASE=hotel_ai_dev

REDIS_URL=redis://localhost:6379/0

# LLM Provider (use Ollama for free development)
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b-instruct

# API Server
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=1
FASTAPI_RELOAD=true

# Security (development)
JWT_SECRET_KEY=development_secret_key_not_for_production
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# CORS (allow all in development)
CORS_ORIGINS=["*"]
CORS_ALLOW_CREDENTIALS=true

# Development optimizations
ENABLE_CACHING=false
ENABLE_CONNECTION_POOLING=false
```

#### Production Template (.env.production)
```bash
# Production Environment Configuration
DEBUG=false
ENVIRONMENT=production
LOG_LEVEL=INFO

# Database
NEO4J_URI=neo4j://neo4j:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_strong_production_password_here
NEO4J_DATABASE=hotel_ai_prod

REDIS_URL=redis://redis:6379/0

# LLM Provider
LLM_PROVIDER=auto
OPENAI_API_KEY=sk-your-openai-api-key
OPENAI_MODEL=gpt-4
OLLAMA_BASE_URL=http://host.docker.internal:11434

# API Server
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4
FASTAPI_RELOAD=false

# Security (production)
JWT_SECRET_KEY=$(openssl rand -hex 32)
ACCESS_TOKEN_EXPIRE_MINUTES=30
ENABLE_RATE_LIMITING=true
MAX_REQUESTS_PER_MINUTE=100

# CORS (restrict in production)
CORS_ORIGINS=["https://your-domain.com"]
CORS_ALLOW_CREDENTIALS=true

# Production optimizations
ENABLE_CACHING=true
ENABLE_CONNECTION_POOLING=true
MAX_POOL_CONNECTIONS=200
CACHE_TTL_SECONDS=300
ENABLE_DATA_COMPRESSION=true

# Monitoring
ENABLE_METRICS=true
ENABLE_TRACING=true
```

---

## 📚 Additional Resources

- [Environment Setup Guide](./ENVIRONMENT_SETUP.md) - Step-by-step environment setup
- [Security Configuration Guide](./SECURITY_SETUP.md) - Detailed security setup
- [Production Deployment Guide](./PRODUCTION_DEPLOYMENT.md) - Production-specific configuration
- [Troubleshooting Guide](./TROUBLESHOOTING.md) - Configuration issue resolution

For help with specific configuration issues, see the troubleshooting guide or open an issue on GitHub.