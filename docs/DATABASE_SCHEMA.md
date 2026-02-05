# Database Schema Documentation

## Overview

The Hotel AI System uses Neo4j graph database with pyneo4j-ogm for agent and workflow management. The database has been migrated from SQL/ERP-dependent models to a pure graph-based architecture with UUID-based identification.

---

## Neo4j Graph Structure

### Node Types

#### Agent Node
Primary node representing AI agents in the system.

```cypher
// Agent Node Structure
CREATE (a:Agent {
    id: str,                    // UUID-based unique identifier
    name: str,                  // Human-readable display name
    status: str,                // "ready", "busy", "offline"
    group_names: [str],         // Team memberships
    permissions: [str],          // Access control list
    current_task_id: str,       // Currently assigned task
    created_at: datetime,        // Creation timestamp
    updated_at: datetime          // Last update timestamp
})
```

**Field Descriptions:**
- `id`: Primary identifier using UUID format (no ERP coupling)
- `name`: Display name for UI and logging
- `status`: Agent availability state
- `group_names`: Array of team/group memberships
- `permissions`: Array of action permissions
- `current_task_id`: Reference to active task assignment

#### Task Node
Represents work items assigned to agents.

```cypher
CREATE (t:Task {
    id: str,                    // Task UUID
    type: str,                  // Task category
    status: str,                // "pending", "assigned", "completed", "failed"
    assigned_agent_id: str,       // Agent UUID reference
    created_at: datetime,         // Creation timestamp
    completed_at: datetime,       // Completion timestamp
    metadata: dict               // Task-specific data
})
```

#### Group Node
Organizes agents into logical teams.

```cypher
CREATE (g:Group {
    id: str,                    // Group UUID
    name: str,                  // Group display name
    description: str,            // Group purpose
    created_at: datetime          // Creation timestamp
})
```

### Relationship Types

#### ASSIGNED_TO Relationship
Links agents to their current tasks.

```cypher
// Agent assigned to task
CREATE (a:Agent)-[:ASSIGNED_TO]->(t:Task {
    assigned_at: datetime,         // Assignment timestamp
    priority: int,               // Task priority level
    role: str                    // Agent's role in task
})

// Task belongs to agent (inverse)
MATCH (a:Agent)<-[:ASSIGNED_TO]-(t:Task)
RETURN a, t
```

#### MEMBER_OF Relationship
Organizes agents into groups.

```cypher
// Agent belongs to group
CREATE (a:Agent)-[:MEMBER_OF]->(g:Group {
    joined_at: datetime,            // When agent joined group
    role: str                    // Agent's role in group
    permissions: [str]            // Group-specific permissions
})

// Group contains agents (inverse)
MATCH (a:Agent)-[:MEMBER_OF]->(g:Group)
RETURN a, g
```

#### HAS_PERMISSION Relationship
Defines agent access rights.

```cypher
// Agent has specific permission
CREATE (a:Agent)-[:HAS_PERMISSION]->(p:Permission {
    granted_at: datetime,           // When permission granted
    granted_by: str,               // Who granted permission
    context: str                  // Permission scope/usage
})

// Permission assigned to agent (inverse)
MATCH (a:Agent)-[:HAS_PERMISSION]->(p:Permission)
RETURN a, p
```

---

## Database Schema Changes (Migration History)

### Pre-Migration (ERP-Dependent)
```cypher
// Old Agent structure with ERP fields
CREATE (a:Agent {
    id: int,                    // Sequential integer ID
    erp_agent_id: str,         // External ERP identifier
    erp_type: str,              // ERP system type
    name: str,
    status: str,
    // ... other fields
})
```

### Post-Migration (Current)
```cypher
// New Agent structure - ERP-free
CREATE (a:Agent {
    id: str,                    // UUID-based identifier
    name: str,
    status: str,
    group_names: [str],
    permissions: [str],
    // ... other fields
})
```

### Migration Impact
- **Agent Identification**: Changed from ERP ID + UUID to UUID-only
- **Field Removal**: Eliminated `erp_agent_id` and `erp_type` fields
- **Query Simplification**: Removed ERP-based filters and lookups
- **Performance Improvement**: Direct graph traversals instead of ERP integration

---

## Index Strategy

### Primary Indexes
```cypher
// Essential for performance
CREATE INDEX agent_id_index FOR (a:Agent) ON (a.id);
CREATE INDEX agent_status_index FOR (a:Agent) ON (a.status);
CREATE INDEX agent_group_index FOR (a:Agent) ON (a.group_names);
CREATE INDEX agent_task_index FOR (a:Agent) ON (a.current_task_id);

// Task indexes
CREATE INDEX task_id_index FOR (t:Task) ON (t.id);
CREATE INDEX task_status_index FOR (t:Task) ON (t.status);
CREATE INDEX task_assigned_index FOR (t:Task) ON (t.assigned_agent_id);

// Group indexes
CREATE INDEX group_name_index FOR (g:Group) ON (g.name);
```

### Composite Indexes
```cypher
// Agent lookup by status and group
CREATE INDEX agent_status_group_index FOR (a:Agent) ON (a.status, a.group_names);

// Task assignment queries
CREATE INDEX task_agent_status_index FOR (t:Task) ON (t.assigned_agent_id, t.status);
```

### Index Rationale
- **UUID-based queries**: Fast lookups by agent ID
- **Status filtering**: Efficient agent availability checks
- **Group membership**: Quick team-based agent discovery
- **Task assignment**: Optimized workload distribution queries

---

## Query Patterns

### Agent Discovery
```cypher
// Find available agents
MATCH (a:Agent {status: "ready"})
RETURN a ORDER BY a.created_at DESC
LIMIT 10;

// Find agents by group
MATCH (a:Agent)-[:MEMBER_OF]->(g:Group {name: "housekeeping"})
RETURN a, g;

// Find agents by permission
MATCH (a:Agent)-[:HAS_PERMISSION]->(p:Permission {name: "room:update"})
RETURN a, p;
```

### Task Assignment
```cypher
// Get agent's current tasks
MATCH (a:Agent {id: $agent_id})-[:ASSIGNED_TO]->(t:Task)
WHERE t.status IN ["assigned", "in_progress"]
RETURN a, t ORDER BY t.created_at DESC;

// Find unassigned tasks
MATCH (t:Task {status: "pending"})
WHERE NOT EXISTS((t)<-[:ASSIGNED_TO]-())
RETURN t ORDER BY t.priority DESC, t.created_at ASC;
```

### Performance Monitoring
```cypher
// Agent status distribution
MATCH (a:Agent)
RETURN a.status as status, count(a) as count
ORDER BY count DESC;

// Task completion metrics
MATCH (t:Task {status: "completed"})
WHERE t.completed_at >= timestamp() - duration({days: 7})
RETURN count(t) as completed_this_week;

// Agent utilization
MATCH (a:Agent)-[:ASSIGNED_TO]->(t:Task)
WHERE t.status = "in_progress"
WITH a, count(t) as active_tasks
WHERE a.status = "busy"
RETURN a.name, a.id, active_tasks
ORDER BY active_tasks DESC;
```

---

## Constraints

### Uniqueness Constraints
```cypher
// Agent ID must be unique
CREATE CONSTRAINT agent_id_unique FOR (a:Agent) REQUIRE a.id IS UNIQUE;

// Group name must be unique
CREATE CONSTRAINT group_name_unique FOR (g:Group) REQUIRE g.name IS UNIQUE;

// Task ID must be unique
CREATE CONSTRAINT task_id_unique FOR (t:Task) REQUIRE t.id IS UNIQUE;

// Permission names must be unique
CREATE CONSTRAINT permission_name_unique FOR (p:Permission) REQUIRE p.name IS UNIQUE;
```

### Data Integrity Rules
```cypher
// Agent cannot be assigned to completed tasks
CREATE CONSTRAINT task_assignment_valid FOR () REQUIRE 
    (a:Agent)-[:ASSIGNED_TO]->(t:Task) 
    WHERE t.status IN ["pending", "assigned", "in_progress"];

// Group membership requires valid group
CREATE CONSTRAINT agent_group_valid FOR () REQUIRE 
    (a:Agent)-[:MEMBER_OF]->(g:Group);

// Permission assignment requires valid agent
CREATE CONSTRAINT agent_permission_valid FOR () REQUIRE 
    (a:Agent)-[:HAS_PERMISSION]->(p:Permission);
```

---

## Performance Considerations

### Query Optimization
- **Use indexes**: Always filter on indexed properties
- **Limit results**: Use LIMIT clauses for large datasets
- **Avoid traversals**: Prefer direct property lookups over deep traversals
- **Batch operations**: Use UNWIND for multiple updates

### Connection Management
- **Connection pooling**: Shared connections for concurrent operations
- **Transaction size**: Keep transactions small (100-500 operations)
- **Query timeouts**: Set appropriate timeouts for complex queries
- **Retry logic**: Implement exponential backoff for failures

### Caching Strategy
- **Agent status**: Cache for 5 minutes (frequently accessed)
- **Group membership**: Cache for 10 minutes (team-based queries)
- **Permission sets**: Cache for 30 minutes (security queries)
- **Task assignments**: Cache for 2 minutes (workload distribution)

---

## Migration Commands

### Data Cleanup (Remove ERP Fields)
```cypher
// Remove ERP fields from existing agents
MATCH (a:Agent)
REMOVE a.erp_agent_id, a.erp_type;

// Add UUID-based IDs to agents missing them
MATCH (a:Agent)
WHERE a.id IS NULL
SET a.id = randomUUID() + toString(id(a));
```

### Schema Validation
```cypher
// Verify all agents have UUID IDs
MATCH (a:Agent)
WHERE a.id IS NULL
RETURN count(a) as agents_missing_ids;

// Check for orphaned tasks
MATCH (t:Task)
WHERE t.assigned_agent_id IS NOT NULL
AND NOT EXISTS((t:Task)-[:ASSIGNED_TO]-(:Agent))
RETURN t;
```

### Index Rebuilding
```cypher
// Drop old ERP-based indexes
DROP INDEX agent_erp_id_index IF EXISTS;

// Create new optimized indexes
CREATE INDEX IF NOT EXISTS FOR (a:Agent) ON (a.status, a.group_names);
CREATE INDEX IF NOT EXISTS FOR (t:Task) ON (t.assigned_agent_id, t.status);

// Verify index creation
CALL db.indexes() YIELD name, state
WHERE name STARTS WITH "agent_" OR name STARTS WITH "task_"
RETURN name, state;
```

---

## OGM Integration

### Node Models (Python)
```python
from pyneo4j_ogm import NodeModel
from pydantic import Field
from typing import List, Optional
from datetime import datetime

class Agent(NodeModel):
    """Neo4j Agent node with OGM"""
    
    id: str = Field(index=True, unique=True, description="Unique agent identifier")
    name: Optional[str] = Field(None, description="Agent display name")
    status: str = Field(index=True, description="Agent status")
    group_names: List[str] = Field(default_factory=list, index=True)
    permissions: List[str] = Field(default_factory=list)
    current_task_id: Optional[str] = Field(None, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

### Repository Operations
```python
from pyneo4j_ogm import Neo4jOGM
from models.graph.nodes import Agent

class AgentRepository:
    def __init__(self):
        self.ogm = Neo4jOGM()
    
    async def find_ready_agents(self, limit: int = 10) -> List[Agent]:
        """Find available agents using OGM"""
        return await self.ogm.find_all(
            Agent, 
            filters={"status": "ready"},
            limit=limit
        )
    
    async def create_agent(self, agent_data: dict) -> Agent:
        """Create agent with type safety"""
        agent = Agent(**agent_data)
        return await self.ogm.save(agent)
    
    async def update_agent_status(self, agent_id: str, status: str) -> bool:
        """Update agent status efficiently"""
        return await self.ogm.update_properties(
            Agent, agent_id, {"status": status, "updated_at": datetime.utcnow()}
        )
```

---

## Monitoring & Maintenance

### Health Checks
```cypher
// Verify database connectivity
RETURN 1;

// Check agent node integrity
MATCH (a:Agent)
WHERE a.id IS NULL OR a.status IS NULL
RETURN count(a) as invalid_agents;

// Verify relationship consistency
MATCH (a:Agent)-[r]->(b)
WHERE a.id IS NULL OR b.id IS NULL
RETURN type(r), count(*) as broken_relationships;
```

### Performance Metrics
```cypher
// Database statistics
CALL db.info() YIELD databaseName, storeSize, relationshipCount;
RETURN databaseName, storeSize, relationshipCount;

// Index usage analysis
CALL db.indexes() YIELD description, state, type, labels, properties;
RETURN description, state, type, labels, properties;

// Query performance
CALL dbms.queryJmx("org.neo4j:*") YIELD name, description, value;
RETURN name, description, value;
```

### Backup Strategy
- **Regular backups**: Daily full backups to S3-compatible storage
- **Incremental backups**: Hourly transaction logs
- **Point-in-time recovery**: Restore to specific timestamps
- **Cross-region replication**: Disaster recovery capabilities

---

## Security Considerations

### Access Control
- **Neo4j authentication**: Configured with username/password
- **Network security**: Bolt protocol with TLS encryption
- **Query permissions**: Limited database user permissions
- **Audit logging**: All database operations logged

### Data Protection
- **Sensitive data**: Agent credentials encrypted at rest
- **Query parameterization**: All queries use parameter binding
- **Input validation**: Type checking before database operations
- **Data retention**: Configured retention policies for old data

---

**Last Updated**: December 2025
**Version**: 2.0 (Neo4j + OGM Architecture)
**Schema Version**: neo4j-v2.0 (Post-ERP)