# AI-PMS-App Workflow Integration Specification

## Overview
This document specifies the workflow integration architecture, task templates, and LangGraph workflow patterns for the Advanced Reservation Management Tool.

---

## 1. Workflow Architecture

### 1.1 LangGraph Overview

The AI-PMS-App uses **LangGraph** for intelligent, stateful workflow orchestration.

**Key Features**:
- **State Management**: Persistent workflow state across steps
- **Dynamic Routing**: AI-driven decision-making for workflow paths
- **Error Recovery**: Automatic retry and fallback mechanisms
- **Human-in-the-Loop**: Approval steps for critical operations

**Architecture Pattern**:
```
┌─────────────────────────────────────────────────┐
│           Workflow Orchestrator                 │
│              (LangGraph)                        │
└────┬──────────┬──────────┬────────────────────┘
     │          │          │
     ▼          ▼          ▼
┌─────────┐ ┌─────────┐ ┌─────────────┐
│ Dynamic │ │Reserved │ │Housekeeping │
│Workflow │ │Workflow │ │  Workflow   │
└─────────┘ └─────────┘ └─────────────┘
     │          │          │
     └──────────┴──────────┘
                │
     ┌──────────▼──────────┐
     │   Task Templates     │
     │ (workflow_tasks.yaml)│
     └──────────┬──────────┘
                │
     ┌──────────▼──────────┐
     │   Service Layer     │
     │  (Business Services)│
     └─────────────────────┘
```

---

## 2. Workflow Types

### 2.1 Dynamic Workflows

**Location**: `workflows/dynamic/`

**Purpose**: AI-driven adaptive workflows that adjust based on context

**Characteristics**:
- Agent-based decision making
- Context-aware task selection
- Dynamic routing based on conditions
- Self-optimizing execution paths

**Example Use Cases**:
- Intelligent reservation processing
- Adaptive guest service handling
- Context-based upselling

---

### 2.2 Reservation Workflows

**Location**: `workflows/reservations/`

**Purpose**: Structured workflows for reservation lifecycle management

**Workflow Stages**:
1. **Search & Quote**: Availability search and rate quotation
2. **Booking**: Reservation creation and confirmation
3. **Pre-Arrival**: Guest communication and preferences
4. **Check-In**: Arrival processing and room assignment
5. **In-House**: Guest services and requests
6. **Check-Out**: Departure and billing
7. **Post-Stay**: Feedback and loyalty updates

---

### 2.3 Housekeeping Workflows

**Location**: `workflows/housekeeping/`

**Purpose**: Operational task management for hotel operations

**Example Workflows**:
- Room cleaning schedules
- Maintenance task tracking
- Inventory replenishment
- Quality inspections

---

## 3. Task Template System

### 3.1 Template File Structure

**File**: `workflows/workflow_tasks.yaml`

**Format**:
```yaml
task_name:
  description: "Human-readable task description"
  service: "service_name"
  method: "method_name"
  parameters:
    - name: "param_name"
      type: "param_type"
      required: boolean
      default: default_value
      description: "Parameter description"
  validation:
    - validation_rule_1
    - validation_rule_2
  post_actions:
    - action_1
    - action_2
  retry_policy:
    max_retries: 3
    backoff: "exponential"
  timeout: 30
```

---

### 3.2 Phase 1 Tasks (Group Management)

#### 3.2.1 Create Business Block

```yaml
create_business_block:
  description: "Create a business block for group reservations"
  service: "group_reservation"
  method: "create_business_block"
  parameters:
    - name: "block_request"
      type: "BlockRequest"
      required: true
      description: "Complete block creation request"
  validation:
    - check_inventory_availability
    - validate_contact_information
    - validate_date_range
    - verify_room_type_exists
  post_actions:
    - sync_inventory_channels
    - send_confirmation_email
    - update_analytics
  retry_policy:
    max_retries: 3
    backoff: "exponential"
  timeout: 30
```

---

#### 3.2.2 Manage Block

```yaml
manage_block:
  description: "Modify, extend, or update an existing business block"
  service: "group_reservation"
  method: "modify_block"
  parameters:
    - name: "block_id"
      type: "string"
      required: true
      description: "Block identifier"
    - name: "amendment"
      type: "BlockAmendment"
      required: true
      description: "Amendment details"
  validation:
    - verify_block_exists
    - check_amendment_allowed
    - validate_inventory_impact
  post_actions:
    - audit_trail_update
    - notify_stakeholders
    - sync_channels
  retry_policy:
    max_retries: 2
    backoff: "linear"
  timeout: 25
```

---

#### 3.2.3 Create Rooming List

```yaml
create_rooming_list:
  description: "Create rooming list and generate individual reservations"
  service: "group_reservation"
  method: "create_rooming_list"
  parameters:
    - name: "block_id"
      type: "string"
      required: true
      description: "Parent block ID"
    - name: "guest_entries"
      type: "List[RoomingListEntry]"
      required: true
      description: "Guest rooming list entries"
  validation:
    - verify_block_active
    - check_room_availability
    - validate_guest_data
  post_actions:
    - assign_rooms_intelligently
    - send_guest_confirmations
    - update_block_status
  retry_policy:
    max_retries: 3
    backoff: "exponential"
  timeout: 60
```

---

### 3.3 Phase 2 Tasks (Advanced Features)

#### 3.3.1 Check Advanced Availability

```yaml
check_advanced_availability:
  description: "Advanced availability check with inventory controls"
  service: "advanced_reservation_management"
  method: "check_advanced_availability"
  parameters:
    - name: "room_type"
      type: "string"
      required: true
    - name: "checkin_date"
      type: "string"
      required: true
    - name: "checkout_date"
      type: "string"
      required: true
    - name: "preferences"
      type: "RoomPreferences"
      required: false
  validation:
    - validate_date_format
    - check_date_range_valid
  post_actions:
    - cache_availability_result
    - track_search_metrics
  retry_policy:
    max_retries: 2
    backoff: "linear"
  timeout: 10
```

---

#### 3.3.2 Assign Intelligent Room

```yaml
assign_intelligent_room:
  description: "AI-powered room assignment with preference matching"
  service: "advanced_reservation_management"
  method: "assign_intelligent_room"
  parameters:
    - name: "reservation_id"
      type: "string"
      required: true
    - name: "preferences"
      type: "RoomPreferences"
      required: false
  validation:
    - verify_reservation_exists
    - check_room_unassigned
  post_actions:
    - update_reservation_record
    - notify_housekeeping
    - track_satisfaction_metric
  retry_policy:
    max_retries: 3
    backoff: "exponential"
  timeout: 20
```

---

#### 3.3.3 Get Block Analytics

```yaml
get_block_analytics:
  description: "Comprehensive block analytics with predictive insights"
  service: "group_reservation"
  method: "get_block_analytics"
  parameters:
    - name: "filters"
      type: "Dict"
      required: false
      default: {}
      description: "Filter criteria for analytics"
  validation:
    - validate_filter_format
  post_actions:
    - cache_analytics_result
  retry_policy:
    max_retries: 2
    backoff: "linear"
  timeout: 15
```

---

### 3.4 Phase 3 Tasks (Integration & Optimization)

#### 3.4.1 Get Reservation Insights

```yaml
get_reservation_insights:
  description: "Multi-dimensional reservation insights and predictions"
  service: "advanced_reservation_management"
  method: "get_reservation_insights"
  parameters:
    - name: "reservation_id"
      type: "string"
      required: true
  validation:
    - verify_reservation_exists
  post_actions:
    - cache_insights
    - trigger_recommendations
  retry_policy:
    max_retries: 2
    backoff: "linear"
  timeout: 15
```

---

#### 3.4.2 Sync All Channels

```yaml
sync_all_channels:
  description: "Real-time multi-channel inventory synchronization"
  service: "inventory_control"
  method: "sync_inventory_channels"
  parameters:
    - name: "room_type"
      type: "string"
      required: false
      description: "Specific room type or all if omitted"
    - name: "force_sync"
      type: "boolean"
      required: false
      default: false
  validation:
    - check_channel_connectivity
  post_actions:
    - log_sync_results
    - alert_on_failures
  retry_policy:
    max_retries: 3
    backoff: "exponential"
  timeout: 45
```

---

#### 3.4.3 Optimize Inventory

```yaml
optimize_inventory:
  description: "Automated inventory optimization with multiple strategies"
  service: "inventory_control"
  method: "optimize_inventory"
  parameters:
    - name: "strategy"
      type: "string"
      required: true
      description: "yield_management|overbooking|channel_allocation"
    - name: "target_date_range"
      type: "DateRange"
      required: true
  validation:
    - validate_strategy
    - check_date_range
  post_actions:
    - apply_optimizations
    - sync_channels
    - generate_optimization_report
  retry_policy:
    max_retries: 2
    backoff: "linear"
  timeout: 60
```

---

## 4. Workflow State Management

### 4.1 State Schema

**Neo4j Checkpointer**: `workflows/neo4j_checkpointer.py`

**State Structure**:
```python
{
    "workflow_id": "string",
    "workflow_type": "string",
    "status": "pending|running|completed|failed",
    "current_step": "string",
    "step_history": [
        {
            "step_name": "string",
            "started_at": "ISO-8601",
            "completed_at": "ISO-8601",
            "status": "success|failed",
            "output": {}
        }
    ],
    "context": {
        # Workflow-specific context data
    },
    "created_at": "ISO-8601",
    "updated_at": "ISO-8601"
}
```

---

### 4.2 State Transitions

**Reservation Workflow State Machine**:
```
PENDING → SEARCHING → QUOTING → BOOKING → CONFIRMED
                ↓         ↓         ↓
              FAILED   FAILED    FAILED
                         ↓
                    PRE_ARRIVAL → CHECKED_IN → IN_HOUSE → CHECKED_OUT
                         ↓            ↓          ↓             ↓
                    CANCELLED    CANCELLED  CANCELLED     POST_STAY
```

---

## 5. Workflow Execution Patterns

### 5.1 Sequential Execution

**Pattern**: Step-by-step execution with dependencies

```python
async def sequential_workflow():
    # Step 1: Check availability
    availability = await execute_task("check_advanced_availability", params)
    
    # Step 2: Create reservation (depends on Step 1)
    reservation = await execute_task("create_reservation", {
        "room_type": availability["room_type"]
    })
    
    # Step 3: Assign room (depends on Step 2)
    assignment = await execute_task("assign_intelligent_room", {
        "reservation_id": reservation["id"]
    })
    
    return assignment
```

---

### 5.2 Parallel Execution

**Pattern**: Independent tasks executed concurrently

```python
async def parallel_workflow():
    # Execute multiple independent tasks concurrently
    results = await asyncio.gather(
        execute_task("get_block_analytics", filters1),
        execute_task("get_inventory_analytics", filters2),
        execute_task("get_reservation_insights", res_id)
    )
    
    return aggregate_results(results)
```

---

### 5.3 Conditional Branching

**Pattern**: Dynamic routing based on conditions

```python
async def conditional_workflow(request):
    # Check availability
    availability = await execute_task("check_advanced_availability", request)
    
    if availability["available"]:
        # Direct booking path
        return await execute_task("create_reservation", request)
    else:
        # Alternative path
        alternatives = availability["alternatives"]
        if alternatives:
            return await execute_task("suggest_alternatives", alternatives)
        else:
            return {"status": "no_availability"}
```

---

### 5.4 Error Handling with Retry

**Pattern**: Automatic retry with exponential backoff

```python
async def retry_workflow(task_name, params, max_retries=3):
    for attempt in range(max_retries):
        try:
            result = await execute_task(task_name, params)
            return result
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            
            # Exponential backoff
            wait_time = 2 ** attempt
            await asyncio.sleep(wait_time)
            logger.warning(f"Retry {attempt + 1}/{max_retries} for {task_name}")
```

---

## 6. Integration with Service Layer

### 6.1 Service Resolution

Tasks are automatically routed to the appropriate service:

```python
class TaskExecutor:
    """Execute workflow tasks by routing to services"""
    
    SERVICE_REGISTRY = {
        "group_reservation": "get_group_reservation_service",
        "inventory_control": "get_inventory_service",
        "advanced_reservation_management": "get_advanced_tool"
    }
    
    async def execute_task(self, task_name: str, params: Dict) -> Dict:
        # Load task definition
        task_def = self.load_task_definition(task_name)
        
        # Get service instance
        service = self.get_service(task_def["service"])
        
        # Validate parameters
        self.validate_parameters(task_def, params)
        
        # Execute service method
        method = getattr(service, task_def["method"])
        result = await method(**params)
        
        # Execute post-actions
        await self.execute_post_actions(task_def["post_actions"], result)
        
        return result
```

---

### 6.2 Validation Chain

**Pre-execution Validation**:
```python
async def validate_task_execution(task_def, params):
    validators = {
        "check_inventory_availability": validate_inventory,
        "validate_contact_information": validate_contact,
        "verify_block_exists": verify_block,
        "validate_date_format": validate_dates
    }
    
    for validation_rule in task_def["validation"]:
        validator = validators[validation_rule]
        is_valid = await validator(params)
        if not is_valid:
            raise ValidationError(f"Validation failed: {validation_rule}")
```

---

## 7. Monitoring & Observability

### 7.1 Workflow Metrics

**Tracked Metrics**:
- Workflow execution time
- Task success/failure rates
- Step completion times
- Error frequency by task type
- Retry occurrences

**Metric Collection**:
```python
{
    "workflow_id": "wf_123",
    "workflow_type": "reservation_booking",
    "duration_ms": 2450,
    "steps_completed": 5,
    "steps_failed": 0,
    "retries": 1,
    "timestamp": "2026-02-06T11:45:00Z"
}
```

---

### 7.2 Logging Standards

**Structured Logging Format**:
```python
logger.info(
    "Task executed",
    extra={
        "workflow_id": workflow_id,
        "task_name": task_name,
        "duration_ms": duration,
        "status": "success",
        "params": sanitized_params
    }
)
```

---

## 8. Advanced Workflow Patterns

### 8.1 Saga Pattern (Distributed Transactions)

**Purpose**: Ensure consistency across multiple service calls

**Location**: `saga/`

**Pattern**:
```python
async def create_group_reservation_saga():
    compensations = []
    
    try:
        # Step 1: Create block
        block = await create_block(request)
        compensations.append(lambda: delete_block(block["id"]))
        
        # Step 2: Reserve inventory
        inventory = await reserve_inventory(block)
        compensations.append(lambda: release_inventory(inventory))
        
        # Step 3: Send confirmation
        confirmation = await send_confirmation(block)
        
        return {"success": True, "block": block}
        
    except Exception as e:
        # Execute compensations in reverse order
        for compensation in reversed(compensations):
            await compensation()
        raise
```

---

### 8.2 Human-in-the-Loop

**Pattern**: Workflow pauses for human approval

```python
async def approval_workflow(request):
    # Automated processing
    result = await process_request(request)
    
    # Pause for approval
    if requires_approval(result):
        approval = await wait_for_approval(result)
        
        if not approval["approved"]:
            return {"status": "rejected", "reason": approval["reason"]}
    
    # Continue workflow
    return await finalize_request(result)
```

---

## 9. Task Template Best Practices

1. **Keep tasks atomic**: Each task should do one thing well
2. **Define clear inputs**: Use dataclasses for complex parameters
3. **Specify validations**: Validate early to fail fast
4. **Use post-actions wisely**: Keep post-actions idempotent
5. **Set appropriate timeouts**: Balance responsiveness and completeness
6. **Design for retry**: Make tasks idempotent where possible
7. **Document parameters**: Provide clear descriptions
8. **Version templates**: Track changes to task definitions

---

## 10. Testing Workflows

### 10.1 Unit Testing Tasks

```python
async def test_create_business_block():
    """Test business block creation task"""
    
    # Arrange
    request = BlockRequest(
        block_name="Test Corp Block",
        # ... other fields
    )
    
    # Act
    result = await execute_task("create_business_block", {
        "block_request": request
    })
    
    # Assert
    assert result["success"] is True
    assert "block_id" in result
```

---

### 10.2 Integration Testing Workflows

```python
async def test_complete_reservation_workflow():
    """Test end-to-end reservation workflow"""
    
    # Execute workflow
    result = await run_workflow("reservation_booking", params)
    
    # Verify state transitions
    assert result["status"] == "confirmed"
    
    # Verify side effects
    inventory = await check_inventory()
    assert inventory["available_rooms"] == expected_count
```

---

*Last Updated: 2026-02-06*
