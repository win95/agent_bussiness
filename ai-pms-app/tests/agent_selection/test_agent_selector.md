# Test Cases for Agent Selection Algorithm

## Test Categories

### 1. Skill Matching Algorithm
- **Perfect skill matches**: Agent has all required skills
- **Partial skill matches**: Agent has some required skills
- **No skill matches**: Agent lacks required skills
- **Skill level scoring**: Higher skill levels get higher scores

### 2. Workload Balancing
- **Zero load**: No current tasks (highest score)
- **Light load**: 1-2 tasks (high score)
- **Medium load**: 3 tasks (medium score)
- **Heavy load**: 4+ tasks (low score)
- **Capacity limits**: Respect agent max capacity

### 3. Performance-Based Scoring
- **High performers**: Efficiency score > 8.0
- **Average performers**: Efficiency score 6.0-8.0
- **Low performers**: Efficiency score < 6.0
- **Performance weighting**: 20 points in total score

### 4. Priority Alignment
- **Emergency requests**: Should match high-priority departments
- **High requests**: Should match capable departments
- **Normal requests**: Should match available departments
- **Low requests**: Can match any available department

### 5. Multi-Factor Scoring
- **Maximum score**: 100 points total
- **Scoring breakdown**: Skills (40) + Workload (25) + Performance (20) + Priority (15)
- **Complexity bonus**: +5 points for simple requests with skilled agents
- **Score normalization**: 0-100 scale for comparison

## Test Data

### Sample Agent Pool

```python
AGENT_POOL = [
    {
        "id": "agent_fd_001",
        "name": "Alice Johnson",
        "department": "FD",
        "skills": ["hotel_checkin", "hotel_checkout", "reservation_management"],
        "status": "ready",
        "current_tasks": 0,
        "efficiency_score": 9.5,
        "max_capacity": 5
    },
    {
        "id": "agent_hk_001",
        "name": "Bob Chen",
        "department": "HK", 
        "skills": ["room_management", "property_access"],
        "status": "ready",
        "current_tasks": 2,
        "efficiency_score": 8.2,
        "max_capacity": 5
    },
    {
        "id": "agent_mt_001",
        "name": "Charlie Davis",
        "department": "MT",
        "skills": ["apartment_maintenance", "emergency_response"],
        "status": "busy",
        "current_tasks": 4,
        "efficiency_score": 7.1,
        "max_capacity": 4
    },
    {
        "id": "agent_fb_001",
        "name": "Diana Martinez",
        "department": "FB",
        "skills": ["food_service", "menu_knowledge"],
        "status": "ready",
        "current_tasks": 1,
        "efficiency_score": 8.8,
        "max_capacity": 3
    }
]
```

### Sample Request Scenarios

```python
REQUEST_SCENARIOS = [
    {
        "name": "Housekeeping room cleaning",
        "message": "Room 305 needs cleaning",
        "department_hint": "HK",
        "required_skills": ["room_management"],
        "message_complexity": 0.2,  # Simple
        "priority": "2"
    },
    {
        "name": "Maintenance HVAC emergency", 
        "message": "Air conditioner broken in room 402, guest is hot",
        "department_hint": "MT",
        "required_skills": ["apartment_maintenance", "emergency_response"],
        "message_complexity": 0.8,  # Complex
        "priority": "1"  # Emergency
    },
    {
        "name": "Front desk check-in",
        "message": "Guest needs to check in with reservation under Johnson",
        "department_hint": "FD",
        "required_skills": ["hotel_checkin", "reservation_management"],
        "message_complexity": 0.4,  # Moderate
        "priority": "2"
    },
    {
        "name": "Food service inquiry",
        "message": "What's on the menu tonight?",
        "department_hint": "FB",
        "required_skills": ["food_service", "menu_knowledge"],
        "message_complexity": 0.3,  # Simple
        "priority": "2"
    }
]
```

## Expected Results

### Perfect Score Breakdown

```python
PERFECT_SCORE_EXAMPLE = {
    "alice_hk_cleaning": {
        "skill_score": 40,  # Perfect match: 1/1 skills × 40
        "workload_score": 25,  # Zero load: 0 tasks × 25
        "performance_score": 19,  # High performer: 9.5 × 2
        "priority_score": 10,  # Normal request matches normal department (4)
        "total_score": 94,
        "expected_rank": 1
    },
    "charlie_maintenance_emergency": {
        "skill_score": 40,  # Perfect match: 1/1 skills × 40
        "workload_score": 0,   # Heavy load: 4 tasks × 0 (at capacity, but emergency)
        "performance_score": 14,  # Average performer: 7.1 × 2
        "priority_score": 15,  # Emergency request matches maintenance department (3)
        "complexity_bonus": 5,  # Complex request with skilled agent
        "total_score": 74,
        "expected_rank": 2
    }
}
```

### Selection Validation Criteria

```python
SELECTION_CRITERIA = {
    "emergency_routing": "Emergency requests always routed to MT/FD/SEC",
    "skill_priority": "Skill matching is highest priority factor",
    "load_balance": "Prevent agent overload across departments",
    "performance_consideration": "High performers preferred for equal skill matches",
    "fallback_logic": "When no perfect match, choose highest available",
    "max_score_threshold": "Minimum score of 40 for agent selection"
}
```

## Edge Cases

### No Available Agents

```python
NO_AGENTS_SCENARIOS = [
    {
        "department": "MT",
        "available_agents": [],
        "expected_behavior": "Return escalation suggestions",
        "fallback_departments": ["FD", "HK"],  # Can handle basic requests
    },
    {
        "department": "FD", 
        "available_agents": ["offline"],
        "expected_behavior": "Return human agent escalation",
        "suggested_wait_time": "5-10 minutes"
    }
]
```

### Performance Tests

```python
PERFORMANCE_TESTS = {
    "large_dataset": "1000 agent selections in < 1 second",
    "concurrent_selection": "100 selections from 10 users simultaneously",
    "memory_efficiency": "< 10MB memory usage for agent pool",
    "scoring_accuracy": "95% of selections match expected agent"
}
```

## Test Execution

### Command Line

```bash
# Run all agent selection tests
pytest tests/agent_selection/test_agent_selector.py -v

# Run specific algorithm tests
pytest tests/agent_selection/test_agent_selector.py::test_skill_scoring -v
pytest tests/agent_selection/test_agent_selector.py::test_workload_balancing -v
pytest tests/agent_selection/test_agent_selector.py::test_priority_alignment -v

# Run performance tests
pytest tests/agent_selection/test_agent_selector.py::test_performance_large_dataset -v -s

# Run with coverage
pytest tests/agent_selection/ --cov=api.chat.chat_service --cov-report=html
```

### Integration Tests

```python
# Test with mock agent manager
def test_with_mock_agents():
    from unittest.mock import Mock
    from api.chat.chat_service import lean_chat_service
    
    # Mock agent manager responses
    with Mock() as mock_manager:
        lean_chat_service.agent_manager = mock_manager
        # Test selection logic
        result = lean_chat_service.process_chat_message(test_request)
        assert result.responding_agent is not None
```

---

*This comprehensive test suite ensures the agent selection algorithm is fair, efficient, and always selects the best available agent based on multiple factors.*