# Integration Test Cases for Chat API

## Test Categories

### 1. End-to-End Workflow Integration
- **Complete request flow**: Message → Agent selection → Workflow execution → Response
- **Business outcome tracking**: Verify booking references, task IDs, etc.
- **Thread management**: Conversation continuity and history
- **Error recovery**: Workflow failure and retry mechanisms

### 2. Multi-Department Coordination
- **Cross-department requests**: Issues requiring multiple departments
- **Agent handoff**: Smooth transitions between departments
- **Parallel execution**: Multiple tasks running simultaneously
- **Department isolation**: Each department handles its specialized tasks

### 3. Agent Skills Integration
- **Skill-based routing**: Agents matched to required skills
- **Skill validation**: Agent skill levels and certifications
- **Performance tracking**: Agent effectiveness measurements
- **Workload distribution**: Fair task assignment across agents

### 4. System Integration Points
- **Neo4j integration**: State persistence and retrieval
- **Redis caching**: Session management and performance
- **Agent manager**: Unified agent lifecycle management
- **Dynamic workflow**: Seamless LangGraph integration

### 5. Error Handling Integration
- **Graceful degradation**: System continues functioning with partial failures
- **Fallback mechanisms**: Alternative pathways when primary systems fail
- **Error propagation**: Consistent error handling across all components
- **Recovery strategies**: Automatic retry and human escalation

## Test Scenarios

### Complete Hotel Booking Workflow

```python
HOTEL_BOOKING_SCENARIO = {
    "name": "Complete hotel booking with room assignment",
    "steps": [
        {
            "step": 1,
            "action": "User sends booking request",
            "message": "I need a room for 2 nights from March 15-17, king bed, ocean view",
            "expected_department": "FD"
        },
        {
            "step": 2,
            "action": "System selects Front Desk agent",
            "expected_agent": "Alice Johnson (FD)",
            "validation": "Agent has reservation_management skills"
        },
        {
            "step": 3,
            "action": "Agent executes workflow",
            "expected_workflow_steps": [
                "check_room_availability",
                "create_reservation", 
                "assign_room"
            ],
            "expected_outcome": "Booking reference generated"
        },
        {
            "step": 4,
            "action": "Housekeeping notified for room preparation",
            "expected_notification": "Housekeeping prepares room 302"
        },
        {
            "step": 5,
            "action": "User receives confirmation",
            "expected_response": {
                "booking_reference": "BK123456789",
                "room_number": "302",
                "confirmation_details": "King bed, ocean view"
            }
        }
    ]
}
```

### Multi-Department Emergency Scenario

```python
EMERGENCY_SCENARIO = {
    "name": "Medical emergency requiring multiple departments",
    "request": "Guest has medical emergency in room 402",
    "priority": "1",  # Emergency
    "expected_response": {
        "initial_department": "SEC",  # Security responds first
        "coordinated_departments": ["SEC", "FD", "HK"],
        "escalation_path": "SEC → FD → HK",
        "expected_actions": [
            "Security agent arrives at room (2 min)",
            "Front desk agent calls emergency services (1 min)",
            "Housekeeping agent prepares room for medical access (3 min)",
            "Ambulance dispatch coordination"
        ]
    }
}
```

### Performance Stress Test

```python
STRESS_TEST_CONFIG = {
    "concurrent_users": 100,
    "duration_minutes": 5,
    "requests_per_user": 10,
    "total_requests": 1000,
    "expected_performance": {
        "average_response_time_ms": "< 3000",
        "success_rate": "> 99%",
        "system_load": "< 80%",
        "memory_usage": "< 512MB"
    }
}
```

## Expected Results

### Success Metrics

```python
INTEGRATION_SUCCESS_METRICS = {
    "end_to_end_success": "> 98%",
    "workflow_execution_success": "> 95%",
    "agent_selection_accuracy": "> 90%",
    "department_coordination_success": "> 95%",
    "error_recovery_success": "> 90%",
    "performance_stability": "< 5% variance in response times"
}
```

### Integration Validation

```python
INTEGRATION_TESTS = {
    "neo4j_persistence": "State saved and retrieved correctly",
    "redis_caching": "Session data cached with TTL",
    "agent_manager_compatibility": "Works with unified agent manager",
    "workflow_integration": "Dynamic workflows execute successfully",
    "skills_manager_integration": "Agent skills validated and assigned",
    "graceful_degradation": "System functions with partial failures"
}
```

## Test Execution

### Command Line

```bash
# Run complete integration tests
pytest tests/integration/test_full_workflow_integration.py -v

# Run multi-department coordination tests
pytest tests/integration/test_multi_department_coordination.py -v

# Run performance tests
pytest tests/integration/test_integration_performance.py -v -s

# Run system health tests
pytest tests/integration/test_system_health.py -v

# Run with coverage
pytest tests/integration/ --cov=api.chat --cov-report=html

# Run specific integration test
pytest tests/integration/test_integration.py::test_workflow_state_persistence -v
```

### Data Consistency Tests

```python
CONSISTENCY_TESTS = {
    "thread_isolation": "Each thread has isolated state",
    "conversation_continuity": "Messages maintain proper context",
    "agent_state_tracking": "Agent status updates propagate correctly",
    "business_outcome_accuracy": "Task results match business logic",
    "data_integrity": "No data corruption in state transitions"
}
```

## Monitoring and Validation

```python
MONITORING_CHECKS = {
    "real_time_metrics": "Response times, success rates, error distributions",
    "component_health": "All integrated systems report healthy status",
    "performance_benchmarks": "Historical performance tracking",
    "alert_thresholds": "Automated alerts for degradation",
    "log_analysis": "Automated error pattern detection"
}
```

---

*These integration tests ensure the Lean Chat API works seamlessly with all existing systems and can handle complex multi-department scenarios while maintaining performance and reliability.*