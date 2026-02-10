# Lean Chat API Documentation

## Overview

The Lean Chat API is a modern, department-aware AI agent system that provides intelligent routing between user requests and specialized hotel staff agents. It replaces the legacy OpenAI v1 compatibility layer with a clean RESTful API design that integrates seamlessly with the existing dynamic workflow system.

## Architecture

### Core Components

1. **Chat Models** (`api/chat/models.py`)
   - Comprehensive request/response models with Pydantic validation
   - Support for all 2-letter department codes (FD, HK, MT, FB, SEC, MG, HR, FN, MK, IT, CONC, RES)
   - Message threading and session management
   - Priority levels and escalation support

2. **Department Code Mapping** (`api/chat/department_codes.py`)
   - Bridges 2-letter department codes to existing department enums
   - Priority-based routing (1-10 scale)
   - Support for both core hotel and extended operations departments

3. **Core Chat Service** (`api/chat/chat_service.py`)
   - `LeanChatService`: Main chat processing engine
   - `DepartmentAgentSelector`: Intelligent agent selection algorithm
   - `WorkflowChatIntegration`: Dynamic workflow execution adapter
   - Multi-factor scoring: skills, workload, performance, priority

4. **API Router** (`api/chat/chat_router.py`)
   - 5 REST endpoints with comprehensive functionality
   - OpenAPI documentation generation
   - Error handling and response standardization

5. **Workflow Integration** (`api/chat/workflow_integration.py`)
   - `ChatWorkflowAdapter`: Bridges chat to dynamic workflows
   - `ChatWorkflowManager`: Execution tracking and state persistence
   - Business outcome extraction and metadata generation

## API Endpoints

### Core Chat Operations

#### POST `/api/chat/message`
Send a message to the department-aware AI agent system.

**Request Body:**
```json
{
    "message": "I need help with a broken air conditioner in room 302",
    "department_hint": "HK",
    "user_id": "guest123", 
    "thread_id": "thread_456",
    "language": "en",
    "priority": "3",
    "additional_context": {
        "room_number": "302",
        "issue_type": "hvac_maintenance"
    },
    "enable_workflow_execution": true
}
```

**Response:**
```json
{
    "response": "I've assigned Housekeeping Agent Sarah to handle your HVAC maintenance request. She has the skills and tools to address this quickly.",
    "responding_agent": {
        "agent_id": "agent_hk_003",
        "agent_name": "Sarah Chen", 
        "department": "HK",
        "department_name": "Housekeeping",
        "confidence_level": 0.92,
        "skills_used": ["room_management", "hvac_maintenance", "guest_communications"],
        "response_time_ms": 2400
    },
    "thread_id": "thread_456",
    "session_id": "session_789", 
    "message_id": "msg_123456",
    "workflow_execution": {
        "workflow_id": "wf_hvac_302_001",
        "execution_steps": [...],
        "execution_time_ms": 2400,
        "tasks_created": ["maintenance_task_302_hvac"],
        "business_outcome": "maintenance_task_mt_456"
    },
    "confidence": 0.92,
    "suggestions": [
        "You will receive a notification when technician is on the way",
        "If the issue isn't resolved within 30 minutes, you can request escalation"
    ],
    "total_response_time_ms": 2500
}
```

#### GET `/api/chat/agents/available/{department}`
Get available agents for a specific department.

**Parameters:**
- `department`: 2-letter department code (FD, HK, MT, FB, etc.)
- `status`: Filter by agent status (ready, busy, offline)

**Response:**
```json
{
    "department": "HK",
    "department_name": "Housekeeping", 
    "available_agents": [...],
    "count": 3,
    "timestamp": "2026-02-10T15:30:00Z"
}
```

#### GET `/api/chat/threads/{thread_id}/history`
Retrieve conversation history for a specific thread.

**Parameters:**
- `thread_id`: Conversation thread identifier
- `limit`: Maximum messages to return (1-200)
- `offset`: Number of messages to skip for pagination

**Response:**
```json
{
    "thread_id": "thread_456",
    "messages": [...],
    "total_count": 25,
    "limit": 50,
    "has_more": true
}
```

#### POST `/api/chat/threads/{thread_id}/escalate`
Escalate a conversation thread to human agents.

**Request Body:**
```json
{
    "reason": "Guest is requesting room change due to noise issue",
    "priority": 2
}
```

**Response:**
```json
{
    "thread_id": "thread_456",
    "escalation_id": "esc_20260210_153045",
    "status": "escalated", 
    "reason": "Guest is requesting room change due to noise issue",
    "priority": 2,
    "estimated_response_time": "5-10 minutes",
    "assigned_to": null
}
```

#### GET `/api/chat/departments`
List all supported departments with their codes and descriptions.

**Response:**
```json
{
    "departments": {
        "FD": {"code": "FD", "name": "Front Office", "type": "front_office"},
        "HK": {"code": "HK", "name": "Housekeeping", "type": "housekeeping"},
        "MT": {"code": "MT", "name": "Maintenance", "type": "maintenance"},
        ...
    },
    "count": 11,
    "timestamp": "2026-02-10T15:30:00Z"
}
```

#### GET `/api/chat/health`
Health check for the chat service.

**Response:**
```json
{
    "status": "healthy",
    "timestamp": "2026-02-10T15:30:00Z",
    "components": {
        "agent_manager": "healthy",
        "skills_manager": "healthy", 
        "workflow_system": "healthy",
        "department_mapping": "healthy"
    },
    "metrics": {
        "active_threads": 25,
        "available_agents": 12,
        "average_response_time_ms": 2500
    }
}
```

## Department Codes

### Core Hotel Operations

| Code | Department | Typical Functions | Priority |
|-------|-------------|------------------|----------|
| **FD** | Front Desk | check-in, check-out, booking, reservations | 2 |
| **HK** | Housekeeping | room cleaning, amenities, maintenance requests | 4 |
| **MT** | Maintenance | repairs, HVAC, plumbing, electrical issues | 3 |
| **FB** | Food & Beverage | restaurant, bar, room service, dining | 5 |
| **SEC** | Security | safety, emergencies, lost items, incidents | 2 |

### Extended Operations

| Code | Department | Typical Functions | Priority |
|-------|-------------|------------------|----------|
| **MG** | Management | complaints, policy, supervisor | 7 |
| **HR** | Human Resources | staff, training, hiring | 8 |
| **FN** | Finance | billing, payments, invoices | 9 |
| **MK** | Marketing | promotions, advertising, events | 10 |
| **IT** | Information Technology | WiFi, computers, software | 6 |

### Guest Services

| Code | Department | Typical Functions | Priority |
|-------|-------------|------------------|----------|
| **CONC** | Concierge | tours, transport, recommendations | 5 |
| **RES** | Reservations | booking modifications, availability | 5 |

## Agent Selection Algorithm

The system uses a multi-factor scoring algorithm to select the best available agent:

### Scoring Factors

1. **Skill Matching** (40 points)
   - Calculates percentage of required skills possessed by agent
   - Higher skill match = higher score

2. **Workload Consideration** (25 points)
   - Fewer current tasks = higher score
   - Accounts for agent capacity and availability

3. **Agent Performance** (20 points)
   - Based on historical efficiency scores
   - Higher performance = higher score

4. **Priority Alignment** (15 points)
   - Matches message priority with agent department priority
   - Emergency requests routed to higher-priority departments

5. **Complexity Bonus** (5 points)
   - Simple requests handled by highly skilled agents get bonus

### Selection Process

1. **Department Detection**: Auto-detects from message content or uses department hint
2. **Agent Discovery**: Finds all ready agents in target department
3. **Scoring**: Applies multi-factor algorithm to each agent
4. **Selection**: Chooses highest-scoring available agent
5. **Fallback**: Provides alternatives if no agents available

## Workflow Integration

### Chat-to-Workflow Adapter

The system seamlessly integrates chat requests with the existing dynamic workflow system:

### Integration Features

1. **State Creation**: Optimizes workflow state for chat processing
2. **Thread Management**: Maintains conversation context and continuity
3. **Business Outcome Tracking**: Extracts booking references, task IDs, results
4. **Step-by-Step Logging**: Records complete execution path
5. **Agent Assignment**: Passes selected agent information to workflow

### Workflow States

- **received**: Initial message received
- **analyzing**: Intent analysis and agent selection
- **executing**: Task execution in progress  
- **completed**: Request processed successfully
- **pending_human**: Requires human input or escalation
- **failed**: Error occurred during processing

### Business Outcomes

- **Booking References**: `booking_{reference}`
- **Task IDs**: `tasks_{task1,task2,task3}`
- **Room Assignments**: `rooms_{count}_assigned`
- **Notifications**: `notifications_{count}_sent`

## Error Handling

### Error Response Format

```json
{
    "error_code": "NO_AGENTS_AVAILABLE",
    "error_message": "No agents are currently available in HK department",
    "error_details": {
        "department": "HK",
        "requested_time": "2026-02-10T15:30:00Z",
        "total_agents": 3,
        "busy_agents": 3
    },
    "suggested_retry": true,
    "retry_after_ms": 30000,
    "fallback_options": ["Try general chat", "Request human agent", "Schedule callback"],
    "request_id": "msg_123456"
}
```

### Error Codes

| Code | Description | HTTP Status |
|-------|-------------|-------------|
| `INVALID_DEPARTMENT_CODE` | Invalid 2-letter department code | 400 |
| `NO_AGENTS_AVAILABLE` | No agents available in department | 503 |
| `PROCESSING_ERROR` | Internal processing error | 500 |
| `WORKFLOW_EXECUTION_FAILED` | Workflow execution failed | 500 |
| `DEPARTMENT_DETECTION_FAILED` | Could not determine appropriate department | 400 |

## Threading and Sessions

### Thread Management

- **Thread IDs**: Persistent conversation identifiers
- **Session IDs**: User session tracking across multiple threads
- **Message IDs**: Unique identifiers for each message
- **Continuity**: Maintains conversation context and history

### Session Features

- **Agent Memory**: Agents remember previous interactions in thread
- **Context Preservation**: Business context maintained across messages
- **Escalation Handoff**: Smooth transfer to human agents when needed

## Priority Levels

### Message Priority

| Level | Code | Description | Use Case |
|-------|-------|-------------|-----------|
| Emergency | 5 | Life safety, security threats, major incidents | Highest priority routing |
| Urgent | 4 | Serious guest issues, service failures | High priority agent selection |
| High | 3 | Important requests needing quick resolution | Priority agent assignment |
| Normal | 2 | Standard guest service requests | Regular processing |
| Low | 1 | Informational requests, general inquiries | Standard processing |

### Escalation Priority

| Priority | Response Time | Description |
|---------|---------------|-------------|
| 1 | 1-2 minutes | Emergency - immediate human intervention |
| 2 | 5-10 minutes | High - urgent human response |
| 3 | 10-15 minutes | Normal - standard human response |
| 4 | 30-60 minutes | Low - non-urgent human response |
| 5 | 2-4 hours | Informational - response when available |

## Usage Examples

### Front Desk Request

**Request:**
```bash
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{
    "message": "I need to check in, reservation under Johnson",
    "department_hint": "FD",
    "user_id": "guest456",
    "priority": "2"
  }'
```

**Response:**
```json
{
    "response": "I've assigned Front Desk Agent Michael to handle your check-in. He can access your reservation and get you checked in quickly.",
    "responding_agent": {
        "agent_id": "agent_fd_001",
        "agent_name": "Michael Rodriguez",
        "department": "FD", 
        "department_name": "Front Desk"
    },
    "workflow_execution": {
        "tasks_created": ["reservation_lookup_johnson"],
        "business_outcome": "booking_johnson_123456"
    }
}
```

### Maintenance Request

**Request:**
```bash
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{
    "message": "The air conditioner in room 305 is not working",
    "department_hint": "MT", 
    "user_id": "guest789",
    "additional_context": {
        "room_number": "305",
        "issue_type": "hvac_failure"
    }
  }'
```

**Response:**
```json
{
    "response": "I've assigned Maintenance Agent David to fix the HVAC issue in room 305. He has the necessary skills and tools for air conditioning repair.",
    "responding_agent": {
        "agent_id": "agent_mt_002",
        "agent_name": "David Chen",
        "department": "MT",
        "skills_used": ["hvac_maintenance", "property_access"]
    },
    "workflow_execution": {
        "workflow_id": "wf_hvac_305_002",
        "execution_steps": [
            {"step": "analyze_request", "status": "completed"},
            {"step": "assign_agent", "status": "completed", "agent_id": "agent_mt_002"},
            {"step": "create_maintenance_task", "status": "completed"}
        ],
        "tasks_created": ["maintenance_hvac_305"],
        "business_outcome": "maintenance_task_789"
    },
    "suggestions": [
        "David will be at room 305 within 15 minutes",
        "Emergency maintenance available 24/7 if needed"
    ]
}
```

### Human Escalation

**Request:**
```bash
curl -X POST http://localhost:8000/api/chat/threads/thread_456/escalate \
  -H "Content-Type: application/json" \
  -d '{
    "reason": "Guest is requesting manager assistance for billing dispute",
    "priority": "2"
  }'
```

**Response:**
```json
{
    "thread_id": "thread_456",
    "escalation_id": "esc_20260210_163045",
    "status": "escalated",
    "reason": "Guest is requesting manager assistance for billing dispute",
    "priority": 2,
    "estimated_response_time": "5-10 minutes",
    "assigned_to": "manager_billing_001"
}
```

## Performance Considerations

### Response Time Targets

| Priority | Target Response Time | SLA |
|----------|-------------------|-----|
| Emergency | <2 seconds | 99% |
| Urgent | <30 seconds | 95% |
| High | <2 minutes | 90% |
| Normal | <30 seconds | 85% |
| Low | <5 minutes | 80% |

### Agent Selection Performance

- **Agent Availability**: >90% of requests find available agents
- **Selection Accuracy**: >85% of agents match request requirements
- **First Response**: <5 seconds for agent assignment
- **Workflow Execution**: <10 seconds for simple requests

### Scalability

- **Concurrent Users**: Supports 100+ concurrent chat sessions
- **Thread Management**: Efficient thread pooling and cleanup
- **Agent Pool**: Dynamic load balancing across departments
- **Caching**: Department routing and agent capability caching

## Integration Points

### Existing Systems

1. **Unified Agent Manager**: Leverages existing agent lifecycle management
2. **Agent Skills Manager**: Integrates with existing skill assignment system
3. **Dynamic Workflow Graph**: Seamlessly connects to existing LangGraph workflows
4. **Neo4j Database**: Uses existing graph database for persistence
5. **Redis Caching**: Integrates with existing cache layer

### Data Flow

```
User Request → Chat API → Department Detection → Agent Selection → Workflow Execution → Response Generation
                     ↓                    ↓                    ↓                  ↓
               Agent Manager ← Skills Manager ← Dynamic Graph ← Business Logic
                     ↓                    ↓                  ↓                  ↓
                 Neo4j ← Redis Cache ← State Management ← Result Tracking
```

## Security Considerations

### Authentication & Authorization

- **Request Validation**: All inputs validated using Pydantic models
- **Rate Limiting**: Prevents abuse and ensures system stability
- **Input Sanitization**: Protection against injection attacks
- **Access Control**: Department-based access restrictions

### Privacy & Compliance

- **Data Minimization**: Only collect necessary conversation data
- **Thread Isolation**: Users can only access their own threads
- **Audit Logging**: Complete audit trail for compliance
- **Data Retention**: Configurable message and thread retention policies

## Monitoring & Analytics

### Key Metrics

1. **Conversation Metrics**
   - Active threads count
   - Average response time
   - Agent utilization rates
   - Department request distribution

2. **Performance Metrics** 
   - API response times
   - Error rates by type
   - System resource utilization
   - Workflow execution performance

3. **Business Metrics**
   - Request completion rates
   - Escalation frequency
   - Department efficiency scores
   - Customer satisfaction predictions

### Health Monitoring

- **Component Health**: Real-time health of all integrated systems
- **Dependency Tracking**: Status of external dependencies
- **Capacity Planning**: Agent availability and workload forecasting
- **Alerting**: Proactive alerts for system issues

## Deployment

### Environment Requirements

- **Python**: 3.8+ with async support
- **Dependencies**: FastAPI, Pydantic, existing ai-pms-app dependencies
- **Database**: Neo4j for agent and conversation data
- **Cache**: Redis for session and performance data

### Configuration

- **Department Routing**: Customizable department detection rules
- **Agent Selection**: Tunable scoring algorithm parameters
- **Workflow Integration**: Configurable workflow adapter settings
- **Performance**: Adjustable response time targets and limits

### Production Considerations

- **Load Balancing**: Multiple API instances behind load balancer
- **Database Scaling**: Neo4j cluster for high availability
- **Caching Strategy**: Distributed Redis cache for session management
- **Monitoring**: Comprehensive logging and metrics collection
- **Backup & Recovery**: Automated backup and disaster recovery

---

## Version History

### v1.0.0 (2026-02-10)
- Initial implementation of Lean Chat API
- Complete department-aware routing (FD, HK, MT, FB, etc.)
- Integration with existing dynamic workflow system
- 5 REST endpoints with comprehensive functionality
- Multi-factor agent selection algorithm
- Workflow execution tracking and business outcome extraction

---

*This documentation provides comprehensive guidance for using the Lean Chat API effectively in production environments.*