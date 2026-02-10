# Test Cases for /api/chat/message Endpoint

## Test Categories

### 1. Basic Message Processing
- **Valid chat requests** with department hints
- **Auto-department detection** from message content
- **Message validation** (length, content, language)
- **Thread management** (new and existing threads)

### 2. Department-Specific Routing
- **Front Desk (FD)**: Booking, check-in, check-out requests
- **Housekeeping (HK)**: Room cleaning, amenities, maintenance requests
- **Maintenance (MT)**: Repairs, HVAC, electrical issues
- **Food & Beverage (FB)**: Restaurant, bar, room service
- **Security (SEC)**: Safety, emergencies, lost items

### 3. Agent Selection Logic
- **Available agents**: When agents are ready in target department
- **No available agents**: Fallback behavior and suggestions
- **Skill-based matching**: Agent selection based on required skills
- **Workload balancing**: Consideration of current agent load

### 4. Priority Handling
- **Emergency requests** (priority 1): Immediate agent assignment
- **Urgent requests** (priority 4): High-priority routing
- **Normal requests** (priority 2): Standard processing
- **Low priority** (priority 5): Background processing

### 5. Workflow Integration
- **Workflow execution enabled**: Full dynamic workflow processing
- **Workflow disabled**: Simple agent response only
- **Business outcomes**: Booking references, task IDs, notifications

### 6. Error Handling
- **Invalid department codes**: 400 error responses
- **System errors**: 500 error responses with recovery suggestions
- **Timeout errors**: Request timeout handling
- **Validation errors**: Invalid input handling

### 7. Edge Cases
- **Empty messages**: Validation and error responses
- **Very long messages**: Handling and truncation
- **Special characters**: Input sanitization and encoding
- **Unicode handling**: International character support
- **Concurrent requests**: Thread safety and race conditions

### 8. Security Tests
- **Input injection**: SQL injection and script attempts
- **XSS attempts**: Malicious content detection
- **Rate limiting**: Excessive request detection
- **Authentication**: Valid vs invalid user IDs
- **Authorization**: Department access permissions

### 9. Performance Tests
- **Response time**: Under 2 seconds for normal requests
- **Concurrent load**: 100+ simultaneous requests
- **Memory usage**: Leak detection and efficiency
- **Database load**: Query performance under load

### 10. Integration Tests
- **Agent manager integration**: Compatibility with existing systems
- **Skills manager integration**: Skill validation and assignment
- **Dynamic workflow integration**: Seamless workflow execution
- **Neo4j integration**: State persistence and retrieval
- **Redis caching**: Session management and performance

## Test Data

### Sample Agent Profiles

```json
{
    "agent_fd_001": {
        "id": "agent_fd_001",
        "name": "Alice Johnson", 
        "department": "FD",
        "skills": ["hotel_checkin", "hotel_checkout", "reservation_management", "guest_communications"],
        "status": "ready",
        "efficiency_score": 9.2,
        "current_tasks": 1,
        "max_capacity": 5
    },
    "agent_hk_001": {
        "id": "agent_hk_001", 
        "name": "Bob Chen",
        "department": "HK",
        "skills": ["room_management", "property_access", "amenity_management", "guest_communications"],
        "status": "ready",
        "efficiency_score": 8.7,
        "current_tasks": 2,
        "max_capacity": 5
    },
    "agent_mt_001": {
        "id": "agent_mt_001",
        "name": "Charlie Rodriguez", 
        "department": "MT",
        "skills": ["apartment_maintenance", "property_access", "predictive_maintenance", "emergency_response"],
        "status": "busy",
        "efficiency_score": 7.8,
        "current_tasks": 3,
        "max_capacity": 4
    }
}
```

### Sample Context Data

```json
{
    "room_302": {
        "room_number": "302",
        "floor": "3", 
        "type": "standard",
        "status": "occupied",
        "guest": "john_doe",
        "amenities": ["tv", "minibar", "safe"]
    },
    "booking_12345": {
        "reference": "BK123456",
        "guest_name": "John Doe",
        "room_type": "deluxe",
        "check_in": "2026-02-15T15:00:00Z",
        "check_out": "2026-02-17T11:00:00Z",
        "status": "confirmed"
    }
}
```

## Test Execution Framework

### Test Configuration

```python
# Test settings
TEST_CONFIG = {
    "base_url": "http://localhost:8000",
    "timeout_seconds": 30,
    "retry_attempts": 3,
    "concurrent_users": 10,
    "test_data_file": "test_data/chat_samples.json",
    "mock_external_systems": True,
    "enable_logging": True,
    "performance_thresholds": {
        "max_response_time_ms": 5000,
        "min_success_rate": 0.95,
        "max_error_rate": 0.05
    }
}
```

### Expected Results

```python
# Success criteria
SUCCESS_METRICS = {
    "response_time_p95": "< 2000ms",
    "success_rate": "> 98%",
    "agent_selection_accuracy": "> 90%", 
    "workflow_execution_success": "> 95%",
    "error_recovery_success": "> 90%"
}
```

## Running Tests

### Command Line

```bash
# Run all chat message tests
pytest tests/chat/test_message_endpoint.py -v

# Run specific test category
pytest tests/chat/test_message_endpoint.py::test_department_routing -v
pytest tests/chat/test_message_endpoint.py::test_agent_selection -v

# Run with coverage report
pytest tests/chat/ --cov=api.chat --cov-report=html

# Run performance tests
pytest tests/chat/test_message_endpoint.py::test_performance_concurrent_load -v -s

# Run security tests
pytest tests/chat/test_message_endpoint.py::test_security_input_validation -v
```

### Continuous Integration

```bash
# Automated test execution
python tests/run_chat_tests.py --parallel --generate-report

# Integration with existing test suite
pytest tests/integration/test_chat_workflow_integration.py -v
```

## Test Reports

### Metrics Collection

- **Response time percentiles** (P50, P95, P99)
- **Success rate by department**
- **Agent selection efficiency**
- **Workflow execution success rate**
- **Error distribution by type**
- **Performance under load**

### Test Data Management

- **Isolation**: Each test runs with clean state
- **Reproducibility**: Deterministic test data
- **Cleanup**: Automatic resource cleanup after tests
- **Versioning**: Test data versioning and change tracking

---

*This test suite ensures the Lean Chat API meets all functional, performance, and security requirements before production deployment.*