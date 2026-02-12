# API Reference Guide

## Overview

This document provides a comprehensive reference to all available APIs in the Hotel AI Management System. The system is organized into modular API domains with clear separation of concerns.

## API Architecture

### Base URL
```
Development: http://localhost:8000
Production: https://api.hotel-ai-system.com
```

### Common Headers
```http
Content-Type: application/json
Accept: application/json
X-Request-ID: <uuid>
X-Timestamp: <iso-timestamp>
```

### Authentication Methods
- **Admin APIs**: API Key authentication (`X-Admin-API-Key`)
- **Chat APIs**: User-based authentication with session tokens
- **Tool APIs**: Service key authentication
- **Agent Skills APIs**: Internal system authentication

## API Categories

### 1. Admin Management APIs

#### Base URL: `/admin/agents/`
**Purpose**: Complete agent lifecycle management for administrators
**Authentication**: Required (Admin API Key)
**Documentation**: [ADMIN_API.md](ADMIN_API.md)

**Key Endpoints**:
| Method | Endpoint | Description | Auth Required |
|---------|---------|-------------|----------------|
| POST | `/` | Create agent | ✅ |
| POST | `/admin` | Create admin agent | ✅ |
| GET | `/` | List all agents | ✅ |
| GET | `/{agent_id}` | Get agent details | ✅ |
| PUT | `/{agent_id}` | Update agent | ✅ |
| DELETE | `/{agent_id}` | Delete agent | ✅ |
| POST | `/{agent_id}/suspend` | Suspend agent | ✅ |
| POST | `/{agent_id}/reactivate` | Reactivate agent | ✅ |
| PUT | `/{agent_id}/permissions` | Set permissions | ✅ |
| PUT | `/{agent_id}/skills/all` | Assign all skills | ✅ |
| POST | `/bulk` | Bulk create agents | ✅ |
| PUT | `/bulk` | Bulk update agents | ✅ |
| DELETE | `/bulk` | Bulk delete agents | ✅ |
| GET | `/stats` | Agent statistics | ✅ |
| POST | `/create-default-admin` | Create default admin | ✅ |
| GET | `/health` | Admin health check | ✅ |

### 2. Chat & Communication APIs

#### Base URL: `/api/chat/`
**Purpose**: Department-aware messaging and conversation management
**Authentication**: Optional (user-based)
**Documentation**: [LEAN_CHAT_API.md](LEAN_CHAT_API.md)

**Key Endpoints**:
| Method | Endpoint | Description | Auth Required |
|---------|---------|-------------|----------------|
| POST | `/message` | Send message to agent | ❌ |
| GET | `/agents/available/{department}` | Get available agents | ❌ |
| GET | `/threads/{thread_id}/history` | Get conversation history | ❌ |
| POST | `/threads/{thread_id}/escalate` | Escalate to human | ❌ |
| GET | `/departments` | List departments | ❌ |
| GET | `/health` | Chat service health | ❌ |

### 3. Tools Management APIs

#### Base URL: `/tools/`
**Purpose**: Tool discovery, validation, and execution
**Authentication**: Service Key
**Documentation**: Refer to individual tool documentation

**Key Endpoints**:
| Method | Endpoint | Description | Auth Required |
|---------|---------|-------------|----------------|
| GET | `/` | List available tools | ✅ |
| GET | `/{tool_name}` | Get tool details | ✅ |
| POST | `/{tool_name}/execute` | Execute tool | ✅ |
| POST | `/{tool_name}/validate` | Validate parameters | ✅ |
| GET | `/categories` | List tool categories | ✅ |
| GET | `/property-types` | List property types | ✅ |
| GET | `/stats` | Registry statistics | ✅ |
| POST | `/refresh` | Refresh registry | ✅ |
| GET | `/openai-functions` | OpenAI compatibility | ✅ |

### 4. Agent Skills Management APIs

#### Base URL: `/agent-skills/`
**Purpose**: Agent skill assignment, assessment, and performance tracking
**Authentication**: Internal system authentication
**Documentation**: Refer to skills documentation

**Key Endpoints**:
| Method | Endpoint | Description | Auth Required |
|---------|---------|-------------|----------------|
| GET | `/skills/library` | Get skill library | ✅ |
| POST | `/skills/assign` | Assign skill to agent | ✅ |
| GET | `/agents/{agent_id}/skills` | Get agent skills | ✅ |
| POST | `/skills/assess` | Assess agent skill | ✅ |
| GET | `/agents/{agent_id}/workload` | Get agent workload | ✅ |
| POST | `/agents/{agent_id}/schedule` | Create schedule | ✅ |
| GET | `/agents/{agent_id}/availability` | Check availability | ✅ |
| POST | `/agents/{agent_id}/performance` | Track performance | ✅ |
| GET | `/agents/{agent_id}/profile` | Complete profile | ✅ |
| GET | `/skills/validate/{skill_id}` | Validate prerequisites | ✅ |
| GET | `/skills/categories` | Get categories | ✅ |
| GET | `/skills/levels` | Get levels | ✅ |
| GET | `/health` | Skills system health | ✅ |

### 5. System APIs

#### Base URL: `/`
**Purpose**: System information and health monitoring
**Authentication**: None (public)

**Key Endpoints**:
| Method | Endpoint | Description | Auth Required |
|---------|---------|-------------|----------------|
| GET | `/` | System overview | ❌ |
| GET | `/health` | System health check | ❌ |
| GET | `/docs` | OpenAPI documentation | ❌ |
| GET | `/redoc` | ReDoc documentation | ❌ |

## Response Formats

### Success Response
```json
{
    "success": true,
    "data": {
        // Response data varies by endpoint
    },
    "timestamp": "2024-02-11T17:00:00Z",
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### Error Response
```json
{
    "success": false,
    "error": {
        "code": "AGENT_NOT_FOUND",
        "message": "Agent with ID 'invalid-id' not found",
        "details": {
            "agent_id": "invalid-id",
            "search_criteria": {
                "id": "invalid-id"
            }
        }
    },
    "status_code": 404,
    "timestamp": "2024-02-11T17:00:00Z",
    "request_id": "550e8400-e29b-41d4-a716-446655440001"
}
```

### Validation Error Response
```json
{
    "success": false,
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Request data validation failed",
        "validation_errors": [
            {
                "field": "email",
                "message": "Invalid email format",
                "value": "invalid-email"
            },
            {
                "field": "permissions", 
                "message": "Invalid permission value",
                "value": "invalid-permission"
            }
        ]
    },
    "status_code": 400,
    "timestamp": "2024-02-11T17:00:00Z"
}
```

## Rate Limiting

### Standard Rate Limits
| API Category | Requests/Minute | Burst Limit | Authentication |
|--------------|----------------|--------------|----------------|
| Admin APIs | 100 | 200 | Required |
| Chat APIs | 50 | 100 | Optional |
| Tools APIs | 200 | 500 | Required |
| Skills APIs | 100 | 200 | Internal |

### Rate Limit Headers
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642697400
X-RateLimit-Retry-After: 60
```

## Status Codes

### Informational (2xx)
- `200 OK`: Successful request
- `201 Created`: Resource created successfully
- `202 Accepted`: Request accepted for processing
- `204 No Content`: Successful request with no response body

### Redirection (3xx)
- `301 Moved Permanently`: Resource permanently moved
- `302 Found`: Resource temporarily moved

### Client Errors (4xx)
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required/failed
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `409 Conflict`: Resource already exists
- `422 Unprocessable Entity`: Validation failed
- `429 Too Many Requests`: Rate limit exceeded

### Server Errors (5xx)
- `500 Internal Server Error`: Unexpected server error
- `502 Bad Gateway`: Upstream service error
- `503 Service Unavailable`: Service temporarily unavailable
- `504 Gateway Timeout`: Request timeout

## SDKs & Client Libraries

### Official SDKs

#### Python SDK
```python
# Installation
pip install hotel-ai-sdk

# Usage
from hotel_ai_sdk import AdminClient, ChatClient, ToolsClient

admin = AdminClient(
    base_url="https://api.hotel-ai-system.com",
    api_key="your-admin-api-key"
)

# Create agent
result = await admin.agents.create(
    name="Front Desk Agent",
    departments=["FD"],
    permissions=["read", "write"]
)
```

#### JavaScript/TypeScript SDK
```typescript
// Installation
npm install @hotel-ai/sdk

// Usage
import { AdminClient, ChatClient } from '@hotel-ai/sdk';

const admin = new AdminClient({
    baseURL: 'https://api.hotel-ai-system.com',
    apiKey: 'your-admin-api-key'
});

// List agents
const agents = await admin.agents.list({
    status: 'ready',
    limit: 50
});
```

#### cURL Examples
```bash
# Create agent
curl -X POST "https://api.hotel-ai-system.com/admin/agents/" \
  -H "X-Admin-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Front Desk Agent",
    "department_codes": ["FD"],
    "permissions": ["read", "write"]
  }'

# Get agents
curl -X GET "https://api.hotel-ai-system.com/admin/agents/" \
  -H "X-Admin-API-Key: your-api-key" \
  -G
```

## Pagination

### Standard Pagination Parameters
- `limit`: Number of items per page (default: 100, max: 1000)
- `offset`: Number of items to skip (default: 0)
- `sort_by`: Field to sort by
- `sort_order`: `asc` or `desc` (default: `desc`)

### Pagination Response
```json
{
    "success": true,
    "data": [...],
    "pagination": {
        "total_count": 250,
        "limit": 100,
        "offset": 0,
        "has_next": true,
        "has_previous": false,
        "next_offset": 100,
        "page_count": 3
    }
}
```

## Filtering & Search

### Common Filter Parameters
- `status`: Filter by status
- `group_names`: Filter by departments (comma-separated)
- `created_after`: Filter agents created after date
- `created_before`: Filter agents created before date
- `search`: Full-text search across name/email
- `permissions`: Filter by specific permissions

### Advanced Search Example
```bash
GET /admin/agents/?status=ready&group_names=FD,HK&limit=50&sort_by=created_at&sort_order=desc
```

## Bulk Operations

### Bulk Create
```json
POST /admin/agents/bulk
{
    "agents": [
        {"name": "Agent 1", "department_codes": ["FD"]},
        {"name": "Agent 2", "department_codes": ["HK"]}
    ],
    "transaction": true,
    "continue_on_error": false
}
```

### Bulk Update
```json
PUT /admin/agents/bulk
{
    "updates": [
        {"agent_id": "id1", "status": "busy"},
        {"agent_id": "id2", "permissions": ["read"]}
    ]
}
```

### Bulk Delete
```json
DELETE /admin/agents/bulk
{
    "agent_ids": ["id1", "id2", "id3"]
}
```

## Webhooks & Events

### Webhook Configuration
```json
POST /admin/webhooks
{
    "url": "https://your-system.com/webhooks/hotel-ai",
    "events": ["agent.created", "agent.updated", "agent.deleted"],
    "secret": "webhook-secret-key"
}
```

### Event Types
- `agent.created`: Agent created
- `agent.updated`: Agent updated
- `agent.deleted`: Agent deleted
- `agent.suspended`: Agent suspended
- `agent.assigned`: Agent assigned to task
- `agent.completed`: Agent completed task
- `system.maintenance`: System maintenance mode

## Monitoring & Analytics

### Health Check Response
```json
{
    "status": "healthy",
    "version": "2.0.0",
    "timestamp": "2024-02-11T17:00:00Z",
    "services": {
        "admin_api": "healthy",
        "chat_api": "healthy", 
        "tools_api": "healthy",
        "skills_api": "healthy",
        "database": "healthy",
        "redis": "healthy"
    },
    "metrics": {
        "uptime_seconds": 86400,
        "requests_per_minute": 45,
        "average_response_time_ms": 125,
        "error_rate_percent": 0.1
    }
}
```

### Metrics Endpoint
```json
GET /admin/metrics
{
    "success": true,
    "metrics": {
        "agent_metrics": {
            "total_agents": 150,
            "active_agents": 120,
            "busy_agents": 25,
            "offline_agents": 5
        },
        "api_metrics": {
            "requests_per_minute": 125,
            "average_response_time_ms": 180,
            "error_rate_percent": 0.2,
            "p95_response_time_ms": 350,
            "p99_response_time_ms": 750
        },
        "system_metrics": {
            "cpu_usage_percent": 45.2,
            "memory_usage_percent": 67.8,
            "disk_usage_percent": 23.1,
            "database_connections": 45
        }
    }
}
```

## Versioning & Changelog

### API Versioning
- **Current Version**: v2.0.0
- **Version Format**: Semantic versioning (major.minor.patch)
- **Backward Compatibility**: Maintained within major versions
- **Deprecation Policy**: 6 months notice before breaking changes

### Recent Changes
- **v2.0.0**: Added admin controller APIs, enhanced bulk operations
- **v1.9.0**: Improved chat workflow integration, added department codes
- **v1.8.0**: Enhanced tool discovery, added performance metrics

## Troubleshooting

### Common Issues

#### Authentication Errors
```bash
# Check API key
curl -H "X-Admin-API-Key: your-key" http://localhost:8000/admin/agents/health

# Common causes
- Missing or incorrect API key
- API key expired
- Insufficient permissions
```

#### Rate Limit Errors
```json
{
    "error": {
        "code": "RATE_LIMIT_EXCEEDED",
        "message": "Too many requests. Try again after 60 seconds.",
        "retry_after": 60
    }
}
```

#### Validation Errors
```json
{
    "error": {
        "code": "VALIDATION_ERROR",
        "validation_errors": [
            {
                "field": "department_codes",
                "message": "Invalid department code. Must be one of: FD, HK, MT, FB, SEC, MG, HR, FN, MK, IT, CONC, RES"
            }
        ]
    }
}
```

## Support

### Documentation
- **API Reference**: https://docs.hotel-ai-system.com
- **Getting Started**: https://docs.hotel-ai-system.com/getting-started
- **SDK Documentation**: https://docs.hotel-ai-system.com/sdks
- **Examples**: https://docs.hotel-ai-system.com/examples

### Contact
- **API Support**: api-support@hotel-ai-system.com
- **Status Page**: https://status.hotel-ai-system.com
- **Developer Discord**: https://discord.gg/hotel-ai-devs

---

*This API reference provides comprehensive documentation for all available endpoints in the Hotel AI Management System.*