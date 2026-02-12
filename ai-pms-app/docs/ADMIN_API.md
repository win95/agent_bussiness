# Admin API Documentation

## Overview

The Admin API provides comprehensive management capabilities for AI agents in the hotel management system. It offers full CRUD operations, bulk operations, advanced monitoring, and system configuration capabilities for administrators with appropriate permissions.

## Architecture

### Core Components

1. **Admin Agent Controller** (`agents/admin_agent_controller.py`)
   - Ultimate system administrator agent creation and management
   - Full agent lifecycle management (CRUD operations)
   - Bulk operations with transaction support
   - Skills and permissions management
   - Agent statistics and analytics

2. **Admin Models** (`models/domain/admin_agent.py`)
   - Extended agent models with admin-specific fields
   - Bulk operation request/response models
   - Admin profile and audit log models
   - Security and permission validation

3. **Admin API Router** (`api/admin/admin_router.py`)
   - 15+ REST endpoints with comprehensive functionality
   - Authentication and authorization middleware
   - Error handling and response standardization
   - Bulk operations support

4. **Admin Authentication** (`core/admin_auth.py`)
   - Simple API key authentication system
   - Permission validation middleware
   - Audit logging for security
   - Rate limiting and abuse prevention

5. **Admin Initializer** (`agents/admin_initializer.py`)
   - Automatic default admin agent creation
   - System bootstrapping for new installations
   - Admin system health monitoring
   - Recovery and emergency procedures

## Authentication & Security

### API Key Authentication
All admin API endpoints require authentication via API key:

```bash
# Query parameter method
GET /admin/agents/?api_key=admin-key-12345

# Header method (preferred)
X-Admin-API-Key: admin-key-12345
```

**Current Default Key**: `admin-key-12345` (for development)

### Permission Levels
- **READ_ONLY**: View agents and basic information
- **LIMITED**: Create/update agents with restrictions
- **FULL_ACCESS**: Complete agent management
- **SUPER_ADMIN**: System configuration and emergency overrides

### Security Headers
```http
X-Admin-API-Key: your-api-key
Content-Type: application/json
Accept: application/json
```

## API Endpoints

### Agent Management

#### POST `/admin/agents/`
Create a new agent with specified permissions and skills.

**Request Body:**
```json
{
    "name": "John Smith - Front Desk",
    "department_codes": ["FD", "CONC"],
    "permissions": ["read", "write"],
    "staff_details": {
        "employee_id": "EMP001",
        "role": "agent",
        "email": "john.smith@hotel.com",
        "phone": "+1-555-0123"
    },
    "skills": ["hotel_checkin", "guest_communications"]
}
```

**Response:**
```json
{
    "success": true,
    "agent_id": "550e8400-e29b-41d4-a716-446655440000",
    "agent": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "John Smith - Front Desk",
        "status": "ready",
        "permissions": ["read", "write"],
        "group_names": ["FD", "CONC"],
        "created_at": "2024-02-11T17:00:00Z"
    },
    "assigned_skills": ["hotel_checkin", "guest_communications"],
    "created_at": "2024-02-11T17:00:00Z"
}
```

#### POST `/admin/agents/admin`
Create an admin agent with full system permissions and all skills.

**Request Body:**
```json
{
    "name": "System Administrator",
    "email": "admin@hotel.com",
    "department_codes": ["admin", "management", "system", "all"],
    "metadata": {
        "access_level": "super_admin",
        "emergency_override": true,
        "system_config_access": true
    }
}
```

**Response:**
```json
{
    "success": true,
    "agent_id": "550e8400-e29b-41d4-a716-446655440001",
    "agent": {
        "id": "550e8400-e29b-41d4-a716-446655440001",
        "name": "System Administrator",
        "status": "ready",
        "permissions": ["read", "write", "delete", "admin"],
        "group_names": ["admin", "management", "system", "all"],
        "metadata": {
            "agent_type": "admin",
            "access_level": "super_admin",
            "emergency_override": true,
            "system_config_access": true,
            "auto_skills_assigned": true
        }
    },
    "skills_count": 15,
    "permissions": ["read", "write", "delete", "admin"],
    "created_at": "2024-02-11T17:00:00Z"
}
```

#### GET `/admin/agents/`
List all agents with filtering options.

**Query Parameters:**
- `status`: Filter by agent status (`ready`, `busy`, `offline`)
- `group_names`: Filter by department codes (comma-separated)
- `limit`: Maximum results to return (default: 100, max: 1000)
- `offset`: Results offset for pagination (default: 0)
- `api_key`: Admin API key

**Response:**
```json
{
    "success": true,
    "agents": [
        {
            "id": "550e8400-e29b-41d4-a716-446655440001",
            "name": "System Administrator",
            "status": "ready",
            "permissions": ["read", "write", "delete", "admin"],
            "group_names": ["admin", "management", "system"],
            "last_active_at": "2024-02-11T16:45:00Z",
            "metadata": {
                "agent_type": "admin"
            }
        }
    ],
    "total_count": 25,
    "limit": 100,
    "offset": 0,
    "filters": {
        "status": null,
        "group_names": null
    }
}
```

#### GET `/admin/agents/{agent_id}`
Get comprehensive agent details including skills, workload, and performance.

**Response:**
```json
{
    "success": true,
    "agent": {
        "id": "550e8400-e29b-41d4-a716-446655440001",
        "name": "System Administrator",
        "status": "ready",
        "permissions": ["read", "write", "delete", "admin"],
        "group_names": ["admin", "management", "system"]
    },
    "agent_skills": {
        "hotel_checkin": {
            "assignment_id": "skill-001",
            "level": "expert",
            "certified": true,
            "assigned_at": "2024-02-11T17:00:00Z"
        }
    },
    "workload": {
        "agent_id": "550e8400-e29b-41d4-a716-446655440001",
        "active_tasks_count": 2,
        "workload_score": 45.0,
        "agent_status": "ready"
    },
    "availability": {
        "agent_id": "550e8400-e29b-41d4-a716-446655440001",
        "is_available": true,
        "availability_windows": [
            {
                "start_time": "08:00",
                "end_time": "18:00",
                "schedule_type": "recurring",
                "timezone": "America/New_York"
            }
        ]
    },
    "performance": {
        "agent_id": "550e8400-e29b-41d4-a716-446655440001",
        "period_days": 30,
        "aggregated_metrics": {
            "task_completion_count": 145,
            "avg_task_duration": 12.5,
            "customer_satisfaction_score": 4.6,
            "productivity_score": 87.3
        }
    }
}
```

#### PUT `/admin/agents/{agent_id}`
Update agent properties, status, or permissions.

**Request Body:**
```json
{
    "name": "Updated Agent Name",
    "permissions": ["read", "write", "admin"],
    "status": "ready",
    "metadata": {
        "last_updated_by": "admin",
        "update_reason": "Role change"
    }
}
```

**Response:**
```json
{
    "success": true,
    "agent_id": "550e8400-e29b-41d4-a716-446655440001",
    "updated_fields": ["name", "permissions", "metadata"],
    "agent": {
        "id": "550e8400-e29b-41d4-a716-446655440001",
        "name": "Updated Agent Name",
        "permissions": ["read", "write", "admin"],
        "status": "ready",
        "updated_at": "2024-02-11T17:00:00Z"
    },
    "updated_at": "2024-02-11T17:00:00Z"
}
```

#### DELETE `/admin/agents/{agent_id}`
Delete agent (soft delete by suspending).

**Response:**
```json
{
    "success": true,
    "agent_id": "550e8400-e29b-41d4-a716-446655440001",
    "message": "Agent marked as deleted (suspended)",
    "deleted_at": "2024-02-11T17:00:00Z"
}
```

### Agent Status Management

#### POST `/admin/agents/{agent_id}/suspend`
Suspend an active agent.

**Request Body:**
```json
{
    "reason": "Performance review - temporary suspension pending investigation"
}
```

#### POST `/admin/agents/{agent_id}/reactivate`
Reactivate a suspended agent.

### Permissions & Skills Management

#### PUT `/admin/agents/{agent_id}/permissions`
Set specific permissions for an agent.

**Request Body:**
```json
{
    "permissions": ["read", "write", "delete"]
}
```

#### PUT `/admin/agents/{agent_id}/skills/all`
Assign all available skills to an agent at specified level.

**Request Body:**
```json
{
    "level": "expert"
}
```

**Response:**
```json
{
    "success": true,
    "agent_id": "550e8400-e29b-41d4-a716-446655440001",
    "assigned_skills_count": 15,
    "assigned_skills": ["hotel_checkin", "hotel_checkout", "reservation_management", ...],
    "errors": [],
    "skill_level": "expert",
    "certified": true,
    "valid_until": "2034-02-11T17:00:00Z"
}
```

### Bulk Operations

#### POST `/admin/agents/bulk`
Create multiple agents in a single operation.

**Request Body:**
```json
{
    "agents": [
        {
            "name": "Front Desk Agent 1",
            "department_codes": ["FD"],
            "permissions": ["read", "write"]
        },
        {
            "name": "Front Desk Agent 2", 
            "department_codes": ["FD"],
            "permissions": ["read", "write"]
        }
    ],
    "transaction": true,
    "continue_on_error": false
}
```

**Response:**
```json
{
    "success": true,
    "total_requested": 2,
    "created_count": 2,
    "failed_count": 0,
    "created_agents": [...],
    "errors": [],
    "duration_ms": 1250,
    "started_at": "2024-02-11T17:00:00Z",
    "completed_at": "2024-02-11T17:00:01.250Z"
}
```

#### PUT `/admin/agents/bulk`
Update multiple agents in a single operation.

#### DELETE `/admin/agents/bulk`
Delete multiple agents in a single operation (soft delete).

### Statistics & Monitoring

#### GET `/admin/agents/stats`
Get agent statistics and system metrics.

**Response:**
```json
{
    "success": true,
    "stats": {
        "total_agents": 25,
        "active_agents": 18,
        "busy_agents": 4,
        "offline_agents": 3,
        "admin_agents": 2,
        "agents_by_department": {
            "FD": 8,
            "HK": 6,
            "MT": 3,
            "CONC": 4,
            "admin": 2,
            "MG": 2
        },
        "agents_by_role": {
            "agent": 18,
            "supervisor": 4,
            "manager": 2,
            "admin": 1
        },
        "agents_with_skills": 22,
        "average_workload": 42.5,
        "last_updated": "2024-02-11T17:00:00Z"
    }
}
```

### System Management

#### POST `/admin/agents/create-default-admin`
Create default admin agent for system initialization.

#### GET `/admin/agents/health`
Admin system health check.

**Response:**
```json
{
    "status": "healthy",
    "admin_controller": "available",
    "features": [
        "agent_crud_operations",
        "bulk_operations", 
        "skill_management",
        "permission_management",
        "status_management"
    ],
    "timestamp": "2024-02-11T17:00:00Z"
}
```

## Error Handling

### HTTP Status Codes
- `200 OK`: Successful operation
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Missing or invalid API key
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Agent or resource not found
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: System error

### Error Response Format
```json
{
    "success": false,
    "error": "Agent with ID 'invalid-id' not found",
    "status_code": 404,
    "path": "/admin/agents/invalid-id",
    "timestamp": "2024-02-11T17:00:00Z"
}
```

## Rate Limiting

- **Default Limit**: 100 requests per minute per API key
- **Burst Limit**: 200 requests per minute for bulk operations
- **Sliding Window**: Rate limits reset every minute
- **Headers**: Rate limit info included in response headers

## Audit Trail

All admin operations are logged with:
- Admin agent ID and name
- Action performed
- Target agent/resource
- Timestamp
- IP address
- Success/failure status
- Additional context and metadata

## SDK Examples

### Python Client
```python
import requests
import json

class AdminAPIClient:
    def __init__(self, base_url, api_key):
        self.base_url = base_url.rstrip('/')
        self.headers = {
            'X-Admin-API-Key': api_key,
            'Content-Type': 'application/json'
        }
    
    def create_agent(self, name, departments, permissions=None):
        url = f"{self.base_url}/admin/agents/"
        data = {
            'name': name,
            'department_codes': departments,
            'permissions': permissions or ['read', 'write']
        }
        response = requests.post(url, json=data, headers=self.headers)
        return response.json()
    
    def get_agents(self, status=None, departments=None, limit=100):
        url = f"{self.base_url}/admin/agents/"
        params = {
            'api_key': self.headers['X-Admin-API-Key'],
            'status': status,
            'group_names': ','.join(departments) if departments else None,
            'limit': limit
        }
        response = requests.get(url, params=params, headers=self.headers)
        return response.json()

# Usage
client = AdminAPIClient('http://localhost:8000', 'admin-key-12345')
result = client.create_agent('New Agent', ['FD', 'HK'])
print(result)
```

### JavaScript Client
```javascript
class AdminAPIClient {
    constructor(baseUrl, apiKey) {
        this.baseUrl = baseUrl.replace(/\/$/, '');
        this.headers = {
            'X-Admin-API-Key': apiKey,
            'Content-Type': 'application/json'
        };
    }
    
    async createAgent(name, departments, permissions = null) {
        const url = `${this.baseUrl}/admin/agents/`;
        const data = {
            name,
            department_codes: departments,
            permissions: permissions || ['read', 'write']
        };
        
        const response = await fetch(url, {
            method: 'POST',
            headers: this.headers,
            body: JSON.stringify(data)
        });
        
        return response.json();
    }
    
    async getAgents(options = {}) {
        const params = new URLSearchParams({
            api_key: this.headers['X-Admin-API-Key'],
            ...options
        });
        const url = `${this.baseUrl}/admin/agents/?${params}`;
        
        const response = await fetch(url, {
            method: 'GET',
            headers: this.headers
        });
        
        return response.json();
    }
}

// Usage
const client = new AdminAPIClient('http://localhost:8000', 'admin-key-12345');
client.createAgent('New Agent', ['FD', 'HK'])
    .then(result => console.log(result));
```

## Deployment & Configuration

### Environment Variables
```bash
# Admin API Configuration
ADMIN_API_KEY=admin-key-12345
ADMIN_RATE_LIMIT_PER_MINUTE=100
ADMIN_BULK_OPERATION_LIMIT=50
ENABLE_ADMIN_AUDIT_LOGGING=true
ADMIN_SESSION_TIMEOUT_MINUTES=60
```

### Docker Configuration
```dockerfile
# Add to Dockerfile
ENV ADMIN_API_KEY=admin-key-12345
ENV ADMIN_RATE_LIMIT_PER_MINUTE=100
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Production Checklist
- [ ] Update default admin API key
- [ ] Configure rate limits for production load
- [ ] Enable audit logging
- [ ] Set up SSL/TLS termination
- [ ] Configure monitoring and alerting
- [ ] Test all endpoints with production data
- [ ] Document custom admin workflows
- [ ] Set up backup and recovery procedures

---

*This documentation covers the complete Admin API functionality for comprehensive agent management in the hotel AI system.*