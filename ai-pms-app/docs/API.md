# Hotel AI PMS API Documentation

## Overview

The Hotel AI PMS provides a RESTful API for hotel management operations, agent management, and workflow execution.

## Base URL

```
http://localhost:8000
```

## Authentication

### API Key Authentication

Most endpoints require an API key passed via header:

```
X-Admin-API-Key: your-api-key
```

## Endpoints

### 1. Admin Agent Management

**Base Path:** `/api/admin/agents`

#### Create Agent
```
POST /api/admin/agents/
```

**Request Body:**
```json
{
  "name": "Front Desk Agent",
  "department_codes": ["FD", "front_desk"],
  "permissions": ["read", "write"],
  "staff_details": {
    "employee_id": "EMP001",
    "email": "agent@hotel.com"
  },
  "skills": ["check_in", "check_out"]
}
```

**Response:**
```json
{
  "success": true,
  "agent_id": "uuid-string",
  "message": "Agent created successfully"
}
```

#### Get Agent
```
GET /api/admin/agents/{agent_id}
```

**Response:**
```json
{
  "success": true,
  "agent": {
    "id": "uuid-string",
    "name": "Front Desk Agent",
    "status": "ready",
    "group_names": ["FD", "front_desk"]
  }
}
```

#### List Agents
```
GET /api/admin/agents/
```

**Query Parameters:**
- `status` (optional): Filter by status (ready, busy, offline)
- `department` (optional): Filter by department
- `limit` (optional): Max results (default: 50)

#### Update Agent
```
PUT /api/admin/agents/{agent_id}
```

#### Delete Agent
```
DELETE /api/admin/agents/{agent_id}
```

---

### 2. Chat API

**Base Path:** `/api/chat`

#### Send Message
```
POST /api/chat/message
```

**Request Body:**
```json
{
  "message": "Check in guest John Doe",
  "conversation_id": "optional-conversation-id",
  "context": {}
}
```

**Response:**
```json
{
  "success": true,
  "response": "I'll check in guest John Doe now.",
  "conversation_id": "new-or-existing-conversation-id",
  "actions": []
}
```

---

### 3. Tools API

**Base Path:** `/api/tools`

#### List Available Tools
```
GET /api/tools/
```

**Response:**
```json
{
  "tools": [
    {
      "name": "room_availability_checker",
      "description": "Check room availability",
      "category": "hotel_operations",
      "parameters": {
        "room_type": "string",
        "checkin_date": "date",
        "checkout_date": "date"
      }
    }
  ]
}
```

#### Execute Tool
```
POST /api/tools/execute
```

**Request Body:**
```json
{
  "tool_name": "room_availability_checker",
  "parameters": {
    "room_type": "deluxe",
    "checkin_date": "2024-03-01",
    "checkout_date": "2024-03-05"
  }
}
```

---

### 4. Monitoring API

**Base Path:** `/api/monitoring`

#### Health Check
```
GET /api/monitoring/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-03-01T12:00:00Z",
  "services": {
    "database": "healthy",
    "cache": "healthy",
    "agents": "healthy"
  }
}
```

#### System Metrics
```
GET /api/monitoring/metrics
```

---

## Error Responses

All endpoints return standard HTTP status codes:

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 404 | Not Found |
| 500 | Internal Server Error |

**Error Response Format:**
```json
{
  "success": false,
  "error": "Error message",
  "status_code": 400
}
```

## WebSocket

For real-time updates, connect to:

```
ws://localhost:8000/ws
```

## OpenAPI Schema

The full OpenAPI specification is available at:

```
http://localhost:8000/openapi.json
```

Interactive documentation:

```
http://localhost:8000/docs
```

---

## Rate Limiting

- Default: 100 requests/minute
- Authenticated: 1000 requests/minute

## Support

For issues and questions, contact: support@hotel-ai.local
