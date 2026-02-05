# Agent Architecture Documentation

## Overview

The Hotel AI System features a Neo4j-based agent management system with event-driven architecture. The system has been refactored from ERP-dependent models to a streamlined OGM (Object-Graph Mapper) approach with UUID-based agent identification.

---

## Core Components

### AgentManager (`agents/agent_manager.py`)
The primary interface for agent lifecycle management, providing operations for:
- Agent creation with simplified parameters (no ERP coupling)
- Agent status management and transitions
- Task assignment and completion tracking
- Agent discovery and filtering by capabilities
- Event-driven state updates

**Key Features:**
- **UUID-based identification**: Agents identified by internal UUID only
- **OGM integration**: Uses pyneo4j-ogm for type-safe database operations
- **Hybrid service layer**: Combines Neo4j and OGM for optimal performance
- **Event-driven**: Publishes agent lifecycle events

### Hybrid Graph Service (`core/hybrid_graph_service.py`)
A performance optimization layer that provides:
- Intelligent query routing between Neo4j and OGM
- Fallback mechanisms for complex operations
- Caching and performance monitoring
- Database health checks and recovery

### Neo4j OGM (`core/neo4j_ogm.py`)
Object-Graph Mapper providing:
- Type-safe database operations
- Automatic schema management
- Query optimization and indexing
- Connection pooling and lifecycle management

### Event Bus Integration
The agent system publishes events for:
- Agent creation and deletion
- Status changes (ready → busy → ready)
- Task assignments and completions
- Group membership changes

---

## Agent Data Model

### Core Agent Fields (Post-ERP Cleanup)

```python
class Agent(NodeModel):
    # Identification
    id: str                           # UUID-based unique identifier
    name: Optional[str]                 # Human-readable display name
    
    # Status & Activity
    status: str                        # "ready", "busy", "offline"
    current_task_id: Optional[str]      # Currently assigned task
    
    # Organization & Permissions
    group_names: List[str]             # Team memberships
    permissions: List[str]              # Access control
    
    # Automatic timestamps
    created_at: datetime
    updated_at: datetime
```

### Removed Fields (Previous ERP Integration)
- ~~`erp_agent_id`~~ - External ERP identifier removed
- ~~`erp_type`~~ - ERP system type removed

### Agent Status Flow
```mermaid
graph LR
    offline --> ready
    ready --> busy
    busy --> ready
    busy --> offline
    offline --> ready
```

---

## Agent Lifecycle Management

### 1. Agent Creation
```python
# Simplified agent creation - no ERP parameters
async def create_agent(
    name: str,
    group_names: List[str],
    permissions: List[str],
    status: str = "offline"
) -> str:
    # Creates agent with UUID-based identification
    # Returns agent ID for further operations
```

### 2. Agent Discovery
```python
# Find available agents
agents = await agent_manager.find_ready_agents(
    group="housekeeping", 
    limit=5
)

# Get specific agent
agent = await agent_manager.get_agent(agent_id)
```

### 3. Task Assignment
```python
# Assign agent to task
success = await agent_manager.assign_agent_to_task(
    agent_id="agent-uuid",
    task_id="task-123"
)

# Complete task with performance data
await agent_manager.complete_agent_task(
    agent_id="agent-uuid",
    performance_data={"success": True, "duration": 120}
)
```

---

## Performance Optimizations

### Database Strategy
- **OGM over raw Cypher**: Type-safe operations with automatic query optimization
- **Connection pooling**: Efficient database connection management
- **Query caching**: Redis-based caching for frequently accessed agents
- **Index optimization**: Strategic indexes on status, groups, and task assignments

### Hybrid Service Benefits
- **Fallback mechanisms**: OGM for simple queries, Neo4j for complex ones
- **Performance monitoring**: Query execution time tracking
- **Graceful degradation**: System continues operating if one layer fails

### Caching Strategy
- Agent status changes cached for 5 minutes
- Group membership cached for 10 minutes
- Agent capability mappings cached for 30 minutes

---

## Usage Examples

### Creating Multiple Agents
```python
import asyncio
from agents.agent_manager import create_agent

async def setup_agents():
    # Create housekeeping agents
    housekeeping_ids = await asyncio.gather([
        create_agent("Room Service Agent", ["housekeeping"], ["room:read", "room:update"]),
        create_agent("Laundry Service Agent", ["housekeeping"], ["laundry:read", "laundry:update"]),
        create_agent("Maintenance Agent", ["housekeeping"], ["maintenance:read", "maintenance:update"])
    ])
    
    print(f"Created {len(housekeeping_ids)} housekeeping agents")
    return housekeeping_ids
```

### Agent Task Workflow
```python
async def process_guest_request():
    # Find available agent
    agents = await agent_manager.find_ready_agents(limit=1)
    
    if not agents:
        return {"status": "no_agents_available"}
    
    agent = agents[0]
    
    # Assign to task
    task_id = "guest-request-" + str(uuid.uuid4())[:8]
    success = await agent_manager.assign_agent_to_task(agent["id"], task_id)
    
    if success:
        # Simulate task processing
        await asyncio.sleep(5)
        
        # Complete task
        await agent_manager.complete_agent_task(
            agent["id"], 
            {"success": True, "guest_id": "guest-123"}
        )
        
        return {"status": "completed", "agent": agent["name"]}
```

### Agent Status Monitoring
```python
async def monitor_agent_health():
    # Get status distribution
    distribution = await agent_manager.get_agent_status_distribution()
    
    print(f"Agent Status Distribution:")
    for status, count in distribution.items():
        print(f"  {status}: {count}")
    
    # Find potentially stuck agents
    stuck_agents = await agent_manager.find_stuck_agents(
        stuck_timeout_minutes=30
    )
    
    if stuck_agents:
        print(f"Warning: {len(stuck_agents)} agents may be stuck")
        for agent in stuck_agents:
            print(f"  {agent['name']} ({agent['id']}) - busy since {agent['last_active']}")
```

---

## Configuration

### Environment Variables
```bash
# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=hotel_ai_password_2024
NEO4J_DATABASE=neo4j

# OGM Optimization
NEO4J_OGM_ENABLED=true
HYBRID_GRAPH_SERVICE=true

# Performance Settings
AGENT_CACHE_TTL=300
AGENT_STATUS_TIMEOUT=1800
```

### Settings Integration
```python
from core.config import settings
from agents.agent_manager import agent_manager

# Initialize with configuration
await agent_manager.initialize()
```

---

## Migration Notes

### From ERP-Based System
- **Agent identification**: Changed from ERP ID + UUID to UUID-only
- **Field removal**: Eliminated `erp_agent_id` and `erp_type` fields
- **Query simplification**: Removed ERP-based lookups and filters
- **Performance improvement**: Direct OGM operations instead of ERP integration layer

### Database Schema Changes
- **Nodes**: Simplified Agent node structure
- **Indexes**: Optimized for UUID-based queries
- **Constraints**: Removed ERP-based unique constraints
- **Relationships**: Simplified task and group relationships

### API Changes
- **Removed endpoints**: ERP-specific agent lookup endpoints
- **Updated parameters**: Agent creation no longer requires ERP information
- **Response format**: Eliminated ERP fields from agent responses

---

## Monitoring & Debugging

### Agent Health Metrics
- Agent status distribution and trends
- Task assignment success rates
- Average task completion times
- Agent utilization patterns
- Database query performance

### Common Issues & Solutions

#### Agent Not Responding
```python
# Check agent status
agent = await agent_manager.get_agent(agent_id)
if agent["status"] == "busy":
    # Check how long agent has been busy
    last_active = agent.get("last_active")
    if time_since(last_active) > TIMEOUT_MINUTES:
        # Reset to ready state
        await agent_manager.update_agent_status(agent_id, "ready")
```

#### Database Connection Issues
```python
# Verify Neo4j connectivity
health = await agent_manager.health_check()
if not health["neo4j_connected"]:
    print("Neo4j connection failed - check credentials")
    print(f"Neo4j URI: {settings.NEO4J_URI}")
```

### Performance Monitoring
```python
# Get performance metrics
metrics = await agent_manager.get_performance_metrics()

print(f"Query Performance:")
print(f"  Average time: {metrics['avg_query_time']}ms")
print(f"  Cache hit rate: {metrics['cache_hit_rate']}%")
print(f"  Active agents: {metrics['active_agent_count']}")
```

---

## Future Enhancements

### Planned Improvements
- **Agent auto-scaling**: Dynamic agent creation based on workload
- **Load balancing**: Intelligent task distribution across agents
- **Advanced permissions**: Role-based access control system
- **Agent capabilities**: Skill-based task assignment
- **Performance analytics**: Detailed agent performance tracking

### Integration Opportunities
- **External systems**: REST API hooks for external agent management
- **Workflow automation**: Enhanced LangGraph integration
- **Monitoring dashboard**: Real-time agent status visualization
- **A/B testing**: Agent performance comparison framework

---

## Troubleshooting

### Common Issues

#### Agent Creation Fails
**Symptoms**: Agent creation returns error
**Causes**: Invalid permissions, group not found, database issues
**Solutions**:
```python
# Validate inputs
if not group_names:
    raise ValueError("group_names cannot be empty")

# Check database connection
health = await agent_manager.health_check()
if not health["neo4j_connected"]:
    raise ConnectionError("Neo4j not available")
```

#### Agents Not Appearing in Queries
**Symptoms**: `find_ready_agents()` returns empty list
**Causes**: Wrong status, group mismatch, indexing issues
**Solutions**:
```python
# Check all agents
all_agents = await agent_manager.find_agents({})
ready_agents = [a for a in all_agents if a["status"] == "ready"]
print(f"All agents: {len(all_agents)}, Ready: {len(ready_agents)}")

# Rebuild indexes if needed
await agent_manager.rebuild_indexes()
```

---

## API Reference

### Core Methods
- `create_agent(name, groups, permissions, status)` - Create new agent
- `get_agent(agent_id)` - Get agent by UUID
- `find_ready_agents(group, limit)` - Find available agents
- `assign_agent_to_task(agent_id, task_id)` - Assign task
- `complete_agent_task(agent_id, performance_data)` - Complete task
- `update_agent_status(agent_id, status)` - Update status
- `get_agent_status_distribution()` - Get status statistics
- `health_check()` - Verify system health

### Convenience Functions
```python
from agents.agent_manager import (
    create_agent, get_agent, find_ready_agents,
    assign_agent_to_task, complete_agent_task
)
```

---

**Last Updated**: December 2025
**Version**: 2.0 (Post-ERP Architecture)
**Dependencies**: pyneo4j-ogm, Neo4j, Redis