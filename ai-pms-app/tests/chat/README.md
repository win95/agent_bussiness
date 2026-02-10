# Lean Chat API Test Suite

This directory contains comprehensive test cases for all Lean Chat API endpoints.
Each test file covers specific functionality and edge cases.

## Test Structure

- **integration/**: Integration tests for complete workflows
- **unit/**: Individual component tests
- **examples/**: Example requests and responses for documentation
- **performance/**: Load and performance testing
- **security/**: Security and validation tests

## Running Tests

```bash
# Install test dependencies
pip install pytest httpx pytest-asyncio

# Run all tests
pytest tests/ -v

# Run specific test categories
pytest tests/integration/ -v              # Complete workflow tests
pytest tests/unit/chat_service/ -v        # Chat service tests  
pytest tests/unit/department_codes/ -v      # Department mapping tests
pytest tests/unit/agent_selection/ -v       # Agent selection tests
pytest tests/performance/ -v               # Performance tests
pytest tests/security/ -v                  # Security tests

# Run with coverage
pytest tests/ --cov=api.chat --cov-report=html
```

## Test Environment Setup

Create a `.env.test` file for testing:

```bash
# Test Configuration
DEBUG=true
LOG_LEVEL=DEBUG
TEST_DATABASE_URL=neo4j://localhost:7687
TEST_REDIS_URL=redis://localhost:6379/0
LLM_PROVIDER=mock
ENABLE_WORKFLOW_EXECUTION=true
```

## Mock Data

The test suite includes comprehensive mock data for:

- **Agent Profiles**: Multiple agents per department with different skill levels
- **Hotel Context**: Room information, guest data, booking references
- **Workflow States**: Various workflow execution scenarios
- **Error Scenarios**: Different failure modes and recovery paths