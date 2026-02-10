# Performance Test Suite for Lean Chat API

## Test Categories

### 1. Response Time Performance
- **Single request latency**: < 2 seconds for normal requests
- **Concurrent request handling**: Linear scaling up to 100 concurrent users
- **P95 and P99 latency**: 95th and 99th percentile measurements
- **Throughput testing**: Requests per second under increasing load
- **Resource utilization**: CPU, memory, database connections during load

### 2. Agent Selection Performance
- **Selection algorithm efficiency**: Time to select best agent
- **Large dataset performance**: Agent selection from 1000+ available agents
- **Multi-factor scoring performance**: Complex scoring algorithm efficiency
- **Memory efficiency**: Agent pool memory usage during selection
- **Concurrent selection safety**: Thread safety in high-load scenarios

### 3. Workflow Integration Performance
- **Workflow execution latency**: Time to complete workflow steps
- **State persistence performance**: Neo4j state save/retrieve operations
- **Business outcome tracking**: Task creation and completion metrics
- **Error handling performance**: Failure recovery and retry performance

### 4. System Resource Performance
- **Database performance**: Query execution times under load
- **Cache performance**: Redis session and performance data operations
- **Network performance**: API endpoint response times
- **Memory usage**: Application memory consumption during tests
- **CPU efficiency**: Processor utilization during load tests

### 5. Scalability Testing
- **Load testing**: Gradual increase from 10 to 1000 concurrent users
- **Stress testing**: System limits and breaking points
- **Endurance testing**: Sustained load over extended periods
- **Recovery testing**: System behavior after failure recovery
- **Backoff handling**: Exponential backoff under high load

## Performance Benchmarks

### Target Metrics

```python
PERFORMANCE_TARGETS = {
    "response_time_p50": "< 2000ms",
    "response_time_p95": "< 3000ms", 
    "response_time_p99": "< 5000ms",
    "throughput_rps": "> 100",
    "concurrent_users": "> 100",
    "success_rate": "> 98%",
    "error_rate": "< 1%",
    "memory_usage_mb": "< 100",
    "cpu_utilization": "< 70%",
    "database_connections": "< 20"
}
```

### Test Data Configuration

```python
PERFORMANCE_TEST_CONFIG = {
    "load_test": {
        "duration_seconds": 300,
        "ramp_up_time": 30,
        "concurrent_users": [10, 50, 100, 200, 500, 1000],
        "requests_per_second_per_user": [1, 2, 5, 10],
        "test_data": "comprehensive_chat_scenarios.json"
    },
    "stress_test": {
        "duration_seconds": 600,
        "max_concurrent_users": 2000,
        "sustained_load": 1500,
        "burst_patterns": ["constant", "spikes", "random"],
        "failure_injection_rate": "5%"
    },
    "endurance_test": {
        "duration_hours": 2,
        "constant_load": 80,
        "monitoring_interval": 30,  # seconds
        "graceful_degradation": True
    }
}
```

### Expected Performance Characteristics

```python
PERFORMANCE_EXPECTATIONS = {
    "scaling_behavior": "Linear scaling up to resource limits",
    "response_time_growth": "Logarithmic growth with increased load",
    "throughput_plateau": "System reaches maximum throughput at saturation point",
    "resource_efficiency": "High utilization with minimal waste",
    "graceful_degradation": "Maintains core functionality under overload",
    "recovery_time": "< 30 seconds after failure resolution"
}
```

## Test Execution

### Command Line

```bash
# Run all performance tests
pytest tests/performance/test_performance_suite.py -v -s

# Run specific performance test
pytest tests/performance/test_performance_suite.py::test_concurrent_load -v
pytest tests/performance/test_performance_suite.py::test_response_time_latency -v
pytest tests/performance/test_performance_suite.py::test_agent_selection_performance -v

# Run with detailed profiling
pytest tests/performance/test_performance_suite.py::test_performance_profiling -v --profile-memory

# Run with load testing framework
pytest tests/performance/test_performance_suite.py::test_load_testing -v --load-levels=light,medium,heavy

# Generate performance report
pytest tests/performance/test_performance_suite.py --generate-report --format=html

# Run memory leak detection
pytest tests/performance/test_memory_leak_detection.py -v --allocation-threshold=1MB
```

### Load Testing Patterns

```python
LOAD_PATTERNS = {
    "gradual_ramp": "Slowly increase load over time",
    "sudden_spike": "Instant jump to high load", 
    "consistent_load": "Steady state load over duration",
    "burst_traffic": "Periodic spikes and valleys",
    "mixed_load": "Combination of different request types",
    "real_world_simulation": "Simulate actual usage patterns"
}
```

### Monitoring During Tests

```python
MONITORING_METRICS = {
    "real_time_response_times": "Track each request response time",
    "system_resources": "CPU, memory, disk, network usage",
    "error_rates": "Track error rates by type and time",
    "agent_utilization": "Agent busy/available status over time",
    "database_performance": "Query times and connection pool status",
    "queue_depths": "Request queue lengths and processing times",
    "garbage_collection": "Python GC impact on performance"
}
```

---

*This performance test suite ensures the Lean Chat API can handle enterprise-level loads while maintaining response times and reliability standards.*