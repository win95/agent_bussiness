# AI Agent Admin API Documentation

## Overview

The Hotel AI System provides comprehensive admin endpoints for managing AI agents through RESTful APIs. These endpoints allow administrators to perform CRUD operations, bulk operations, and advanced agent management tasks.

## Base URL

```
http://localhost:8000/api/staff/admin/
```

## Authentication

All admin endpoints require authentication and appropriate permissions. Use Bearer token authentication:

```bash
curl -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
     http://localhost:8000/api/staff/admin/agents
```

## Required Permissions

| Operation | Required Permission | Admin Roles |
|-----------|-------------------|-------------|
| Read agents | `READ_ALL_AGENTS` | All admin roles |
| Create agents | `CREATE_AGENTS` | Department Manager+ |
| Update agents | `UPDATE_ALL_AGENTS` | Department Manager+ |
| Delete agents | `DELETE_AGENTS` | General Manager+ |
| Bulk operations | `MANAGE_DEPARTMENT_STAFF` | Department Manager+ |
| Manage groups | `MANAGE_DEPARTMENT_STAFF` | Department Manager+ |
| View statistics | `VIEW_REPORTS` | All admin roles |

## Endpoints

### 1. List Agents

**GET** `/admin/agents`

List all AI agents with optional filtering.

**Query Parameters:**
- `department` (string, optional): Filter by department
- `status` (string, optional): Filter by status (ready, busy, offline)
- `group` (string, optional): Filter by group membership
- `include_performance` (boolean, optional): Include performance metrics
- `limit` (integer, optional): Maximum results (default: 100, max: 500)
- `offset` (integer, optional): Number of results to skip (default: 0)

**Response:**
```json
{
  "status": "success",
  "data": {
    "agents": [
      {
        "id": "agent_id_123",
        "erp_agent_id": "HK001",
        "name": "Housekeeping Agent 1",
        "email": "agent@hotel.com",
        "group_names": ["housekeeping", "staff"],
        "permissions": ["read", "task_assign"],
        "status": "ready",
        "current_task_id": null,
        "last_active_at": "2024-01-29T10:30:00Z",
        "created_at": "2024-01-15T08:00:00Z",
        "updated_at": "2024-01-29T10:30:00Z"
      }
    ],
    "pagination": {
      "total": 25,
      "limit": 100,
      "offset": 0,
      "has_next": false
    }
  }
}
```

### 2. Create Agent

**POST** `/admin/agents`

Create a new AI agent.

**Request Body:**
```json
{
  "erp_agent_id": "HK002",
  "erp_type": "erpnext",
  "name": "Housekeeping Agent 2",
  "group_names": ["housekeeping", "staff"],
  "permissions": ["read", "task_assign"],
  "status": "offline",
  "email": "agent2@hotel.com",
  "phone": "+1234567891"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Agent created successfully",
  "data": {
    "agent_id": "agent_id_456",
    "erp_agent_id": "HK002",
    "name": "Housekeeping Agent 2",
    "status": "offline"
  }
}
```

### 3. Get Agent Details

**GET** `/admin/agents/{agent_id}`

Get detailed information about a specific agent.

**Path Parameters:**
- `agent_id` (string): Agent ERP ID or internal ID

**Query Parameters:**
- `include_full_history` (boolean, optional): Include full activity history

**Response:**
```json
{
  "status": "success",
  "data": {
    "id": "agent_id_123",
    "erp_agent_id": "HK001",
    "erp_type": "erpnext",
    "name": "Housekeeping Agent 1",
    "email": "agent@hotel.com",
    "phone": "+1234567890",
    "group_names": ["housekeeping", "staff"],
    "permissions": ["read", "task_assign"],
    "status": "ready",
    "current_task_id": null,
    "last_active_at": "2024-01-29T10:30:00Z",
    "created_at": "2024-01-15T08:00:00Z",
    "updated_at": "2024-01-29T10:30:00Z",
    "groups": ["housekeeping", "staff"]
  }
}
```

### 4. Update Agent

**PUT** `/admin/agents/{agent_id}`

Update agent information.

**Path Parameters:**
- `agent_id` (string): Agent ERP ID or internal ID

**Request Body:**
```json
{
  "name": "Updated Agent Name",
  "email": "updated@hotel.com",
  "permissions": ["read", "task_assign", "admin"],
  "status": "offline"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Agent updated successfully",
  "data": {
    "agent_id": "HK001",
    "updated_fields": ["name", "email", "permissions", "status"]
  }
}
```

### 5. Delete Agent

**DELETE** `/admin/agents/{agent_id}`

Delete an agent with safety checks.

**Path Parameters:**
- `agent_id` (string): Agent ERP ID or internal ID

**Query Parameters:**
- `force_delete` (boolean, optional): Force delete even if agent has active tasks

**Response:**
```json
{
  "status": "success",
  "message": "Agent deleted successfully",
  "data": {
    "deleted_agent_id": "HK001",
    "agent_name": "Housekeeping Agent 1"
  }
}
```

### 6. Update Agent Status

**PUT** `/admin/agents/{agent_id}/status`

Advanced status management for agents.

**Path Parameters:**
- `agent_id` (string): Agent ERP ID or internal ID

**Request Body:**
```json
{
  "status": "busy",
  "reason": "Assigned to maintenance task",
  "duration_minutes": 120,
  "current_task_id": "task_123"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Agent status updated successfully",
  "data": {
    "agent_id": "HK001",
    "previous_status": "ready",
    "new_status": "busy",
    "reason": "Assigned to maintenance task"
  }
}
```

### 7. Bulk Operations

**POST** `/admin/agents/bulk`

Perform bulk operations on multiple agents.

**Request Body:**
```json
{
  "agent_ids": ["HK001", "HK002", "HK003"],
  "operation": "update_status",
  "parameters": {
    "status": "offline",
    "reason": "End of shift"
  }
}
```

**Available Operations:**
- `update_status`: Update agent status
- `add_to_groups`: Add agents to groups
- `remove_from_groups`: Remove agents from groups
- `set_permissions`: Set agent permissions
- `bulk_delete`: Delete multiple agents

**Response:**
```json
{
  "status": "success",
  "message": "Bulk update_status completed",
  "data": {
    "results": [
      {"agent_id": "HK001", "success": true},
      {"agent_id": "HK002", "success": true},
      {"agent_id": "HK003", "success": false}
    ],
    "failed_operations": [
      {"agent_id": "HK003", "error": "Agent not found"}
    ],
    "summary": {
      "total_agents": 3,
      "successful": 2,
      "failed": 1,
      "success_rate": 66.67
    }
  }
}
```

### 8. Get Agent Groups

**GET** `/admin/agents/{agent_id}/groups`

Get agent's group memberships.

**Response:**
```json
{
  "status": "success",
  "data": {
    "agent_id": "HK001",
    "groups": ["housekeeping", "staff", "training"],
    "group_count": 3
  }
}
```

### 9. Add Agent to Groups

**POST** `/admin/agents/{agent_id}/groups`

Add agent to multiple groups.

**Request Body:**
```json
{
  "groups": ["training", "maintenance"]
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Group membership updated",
  "data": {
    "agent_id": "HK001",
    "added_groups": ["training", "maintenance"],
    "failed_groups": []
  }
}
```

### 10. Remove Agent from Group

**DELETE** `/admin/agents/{agent_id}/groups/{group_name}`

Remove agent from a specific group.

**Response:**
```json
{
  "status": "success",
  "message": "Agent removed from group successfully",
  "data": {
    "agent_id": "HK001",
    "removed_group": "training"
  }
}
```

### 11. Assign Task to Agent

**POST** `/admin/agents/{agent_id}/assign-task`

Assign a task to an agent.

**Request Body:**
```json
{
  "task_id": "task_123",
  "priority": "high",
  "due_date": "2024-01-30T17:00:00Z",
  "metadata": {
    "location": "Room 301",
    "special_requirements": ["deep_clean"]
  }
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Task assigned successfully",
  "data": {
    "agent_id": "HK001",
    "task_id": "task_123",
    "priority": "high",
    "agent_name": "Housekeeping Agent 1"
  }
}
```

### 12. Get Agent Statistics

**GET** `/admin/agents/stats`

Get comprehensive agent statistics.

**Query Parameters:**
- `group_by` (string, optional): Group statistics by (default: "department")
- `time_range` (string, optional): Time range (default: "7d")

**Response:**
```json
{
  "status": "success",
  "data": {
    "summary": {
      "total_agents": 15,
      "ready_agents": 10,
      "busy_agents": 3,
      "offline_agents": 2,
      "readiness_percentage": 66.67
    },
    "status_distribution": {
      "ready": 10,
      "busy": 3,
      "offline": 2
    },
    "activity": {
      "busy_agents": [...],
      "busy_agent_count": 3
    },
    "by_department": {
      "housekeeping": {"total": 5, "ready": 3, "busy": 2},
      "front_office": {"total": 4, "ready": 2, "busy": 1},
      "food_beverage": {"total": 6, "ready": 4, "busy": 2}
    }
  },
  "timestamp": "2024-01-29T15:30:00Z"
}
```

### 13. Search Agents

**POST** `/admin/agents/search`

Advanced agent search with multiple criteria.

**Request Body:**
```json
{
  "text_query": "housekeeping",
  "status": "ready",
  "groups": ["housekeeping"],
  "min_efficiency": 80,
  "max_workload": 3,
  "created_after": "2024-01-01T00:00:00Z",
  "limit": 50,
  "offset": 0
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "agents": [...],
    "pagination": {
      "total": 8,
      "limit": 50,
      "offset": 0,
      "has_next": false
    },
    "search_criteria": {
      "text_query": "housekeeping",
      "status": "ready",
      "groups": ["housekeeping"]
    }
  }
}
```

## Error Responses

### Authentication Error (401)
```json
{
  "detail": "Authentication required for admin access"
}
```

### Permission Error (403)
```json
{
  "detail": "Insufficient permissions: Agent creation access required"
}
```

### Validation Error (422)
```json
{
  "detail": [
    {
      "loc": ["body", "erp_agent_id"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

### Not Found Error (404)
```json
{
  "detail": "Agent not found"
}
```

### Server Error (500)
```json
{
  "detail": "Failed to create agent: Database connection error"
}
```

## Usage Examples

### Create and Configure Agent
```bash
# Create agent
curl -X POST "http://localhost:8000/api/staff/admin/agents" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "erp_agent_id": "HK004",
    "erp_type": "erpnext", 
    "name": "New Housekeeping Agent",
    "group_names": ["housekeeping", "staff"],
    "permissions": ["read", "task_assign"],
    "status": "ready"
  }'

# Add to training group
curl -X POST "http://localhost:8000/api/staff/admin/agents/HK004/groups" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"groups": ["training"]}'
```

### Bulk Status Update
```bash
curl -X POST "http://localhost:8000/api/staff/admin/agents/bulk" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_ids": ["HK001", "HK002", "HK003"],
    "operation": "update_status",
    "parameters": {"status": "offline", "reason": "End of shift"}
  }'
```

### Get Statistics
```bash
curl -X GET "http://localhost:8000/api/staff/admin/agents/stats?group_by=department&time_range=30d" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Rate Limiting

- **Read operations**: 100 requests per minute
- **Write operations**: 50 requests per minute  
- **Bulk operations**: 10 requests per minute
- **Search operations**: 30 requests per minute

## Audit Trail

All admin actions are logged with:
- Admin user ID and role
- Action performed
- Target agent(s)
- Timestamp
- IP address
- Success/failure status
- Detailed parameters

## SDK Examples

### Python
```python
import requests

headers = {"Authorization": "Bearer YOUR_TOKEN"}

# List agents
response = requests.get(
    "http://localhost:8000/api/staff/admin/agents",
    headers=headers
)
agents = response.json()["data"]["agents"]

# Create agent
agent_data = {
    "erp_agent_id": "HK005",
    "erp_type": "erpnext",
    "name": "Python Agent",
    "group_names": ["housekeeping"],
    "permissions": ["read"]
}
response = requests.post(
    "http://localhost:8000/api/staff/admin/agents",
    json=agent_data,
    headers=headers
)
```

### JavaScript
```javascript
const headers = {
  "Authorization": "Bearer YOUR_TOKEN",
  "Content-Type": "application/json"
};

// Get agent statistics
fetch("http://localhost:8000/api/staff/admin/agents/stats", {headers})
  .then(response => response.json())
  .then(data => console.log(data.data.summary));

// Bulk update
const bulkData = {
  agent_ids: ["HK001", "HK002"],
  operation: "update_status",
  parameters: {status: "ready"}
};
fetch("http://localhost:8000/api/staff/admin/agents/bulk", {
  method: "POST",
  headers,
  body: JSON.stringify(bulkData)
});
```

## Support

For API support and questions:
- Check the application logs for detailed error messages
- Verify authentication tokens and permissions
- Contact the system administrator
- Review the audit logs for action tracking