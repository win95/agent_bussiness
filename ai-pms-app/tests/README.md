# Lean Chat API Test Suite

## Overview

This comprehensive test suite covers all aspects of the Lean Chat API implementation including functional testing, performance analysis, security validation, and integration testing.

## Test Suite Structure

```
tests/
├── README.md                           # This file
├── chat/
│   ├── test_message_endpoint.py      # Core message processing tests
│   ├── test_thread_management.py     # Threading and session tests
│   └── test_error_handling.py       # Error scenarios
├── department/
│   ├── test_department_codes.py      # Department code mapping tests
│   └── test_agent_selection.py      # Agent selection algorithm tests
├── agent_selection/
│   ├── test_agent_selector.py          # Core selection logic tests
│   ├── test_scoring_algorithm.py       # Multi-factor scoring tests
│   └── test_performance.py            # Selection performance tests
├── integration/
│   ├── test_full_workflow_integration.py # End-to-end integration tests
│   ├── test_multi_department_coordination.py # Cross-department coordination
│   ├── test_system_health.py        # System health monitoring
│   └── test_performance.py            # Integration performance tests
├── performance/
│   ├── test_performance_suite.py      # Main performance testing framework
│   ├── test_memory_leak_detection.py # Memory leak detection
│   └── test_load_testing.py          # Load and stress testing
├── security/
│   ├── test_security_suite.py          # Complete security test suite
│   ├── test_authentication.py        # Auth and authZ tests
│   ├── test_input_validation.py      # Input sanitization tests
│   ├── test_xss_prevention.py       # XSS and content security tests
│   └── test_rate_limiting.py        # Rate limiting and abuse tests
└── utils/
    ├── test_data_generator.py          # Generate test data
    ├── mock_servers.py               # Mock external systems
    └── test_client.py                # HTTP client for testing
```

## Running Tests

### Quick Start

```bash
# Install test dependencies
pip install pytest httpx pytest-asyncio pytest-xdist

# Run all tests
pytest tests/ -v

# Run specific test category
pytest tests/chat/ -v
pytest tests/security/ -v

# Run with coverage report
pytest tests/ --cov=api.chat --cov-report=html

# Run performance tests
pytest tests/performance/ --benchmark

# Run security tests
pytest tests/security/ --security-scan

# Run integration tests
pytest tests/integration/ -v

# Generate comprehensive report
python tests/generate_test_report.py --format=html --output=test_results.html
```

### Test Configuration

Create a `tests/.env` file:

```bash
# Test Configuration
TEST_BASE_URL=http://localhost:8000
TEST_TIMEOUT_SECONDS=30
TEST_CONCURRENT_USERS=50
TEST_RETRY_ATTEMPTS=3
ENABLE_PERFORMANCE_TESTS=true
ENABLE_SECURITY_TESTS=true
ENABLE_INTEGRATION_TESTS=true
MOCK_EXTERNAL_SYSTEMS=true
DETAILED_LOGGING=true
```

## Expected Results

### Success Criteria

```python
ALL_TESTS_PASSING = {
    "functional_tests": "> 98%",
    "performance_tests": "P95 < 2s, P99 < 5s",
    "security_tests": "100% vulnerability prevention",
    "integration_tests": "> 95%",
    "no_critical_vulnerabilities": True,
    "performance_within_targets": True,
    "system_reliability": "> 99.9%"
}
```

## Test Reports

### Generated Reports

- **HTML Coverage Report**: `tests/reports/coverage/index.html`
- **Performance Report**: `tests/reports/performance/benchmark_results.json`
- **Security Report**: `tests/reports/security/security_scan_results.json`
- **Integration Report**: `tests/reports/integration/system_integration.json`

## Continuous Integration

### CI/CD Pipeline

```yaml
# GitHub Actions example
name: Lean Chat API Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: pip install pytest httpx pytest-asyncio
      - name: Run tests
        run: pytest tests/ -v --cov=api.chat --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

*This test suite ensures comprehensive validation of the Lean Chat API before production deployment.*