# tests/conftest.py
"""
Pytest configuration and shared fixtures for Hotel AI Management System tests
Provides database setup, mock services, and test utilities
"""

import pytest
import asyncio
import tempfile
import os
from typing import Dict, Any, Generator, Optional
from datetime import datetime
import json

from httpx import AsyncClient
from neo4j import GraphDatabase
import redis

# Test configuration
TEST_CONFIG = {
    "base_url": "http://localhost:8000",
    "admin_api_key": "test-admin-key-12345",
    "timeout": 30,
    "neo4j_uri": "bolt://localhost:7687",
    "neo4j_user": "neo4j",
    "neo4j_password": "test-password",
    "redis_url": "redis://localhost:6379/0"
}

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def test_database():
    """Test database fixture with temporary Neo4j database"""
    # Create temporary database name
    test_db_name = f"test_hotel_ai_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    
    # Connect to Neo4j
    driver = GraphDatabase.driver(
        TEST_CONFIG["neo4j_uri"],
        auth=(TEST_CONFIG["neo4j_user"], TEST_CONFIG["neo4j_password"])
    )
    
    session = driver.session()
    
    try:
        # Create test database
        session.run(f"CREATE DATABASE {test_db_name}")
        session.run(f"USE {test_db_name}")
        
        yield {
            "session": session,
            "driver": driver,
            "database_name": test_db_name
        }
    finally:
        # Cleanup
        try:
            session.run(f"DROP DATABASE IF EXISTS {test_db_name}")
        except Exception:
            pass
        session.close()
        driver.close()

@pytest.fixture(scope="session")
async def test_redis():
    """Test Redis fixture with temporary database"""
    import redis.asyncio as redis
    
    # Connect to Redis
    redis_client = redis.from_url(TEST_CONFIG["redis_url"])
    
    # Use test database
    test_db = redis.Redis(db=15)  # Use database 15 for testing
    
    try:
        yield {
            "redis": redis_client,
            "test_db": test_db
        }
    finally:
        # Cleanup test database
        await test_db.flushdb()
        await redis_client.close()

@pytest.fixture
async def mock_services():
    """Mock external services for testing"""
    # Mock event bus
    class MockEventBus:
        def __init__(self):
            self.events = []
        
        async def publish_agent_created(self, **kwargs):
            self.events.append({
                "type": "agent_created",
                "data": kwargs,
                "timestamp": datetime.utcnow()
            })
        
        async def start(self):
            pass
        
        async def stop(self):
            pass
    
    # Mock neo4j manager
    class MockNeo4jManager:
        def __init__(self):
            self.data = {}
        
        async def get_session(self):
            return MockSession()
        
        async def initialize(self):
            pass
        
        async def close(self):
            pass
    
    # Mock session
    class MockSession:
        def __init__(self):
            self.queries = []
        
        async def run(self, query, **kwargs):
            self.queries.append({
                "query": query,
                "params": kwargs,
                "timestamp": datetime.utcnow()
            })
            # Return mock data
            return MockResult()
        
        async def __aenter__(self):
            return self
        
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass
    
    class MockResult:
        def __init__(self):
            self.data = {"id": "test-agent-123", "name": "Test Agent"}
        
        async def single(self):
            return {"data": self.data}
        
        def __aiter__(self):
            return iter([self])
    
    return {
        "event_bus": MockEventBus(),
        "neo4j_manager": MockNeo4jManager()
    }

@pytest.fixture
async def auth_client():
    """HTTP client for testing APIs"""
    async with AsyncClient(base_url=TEST_CONFIG["base_url"]) as client:
        yield client

@pytest.fixture
async def admin_auth_client():
    """Admin authenticated HTTP client"""
    headers = {"X-Admin-API-Key": TEST_CONFIG["admin_api_key"]}
    async with AsyncClient(
        base_url=TEST_CONFIG["base_url"],
        headers=headers,
        timeout=TEST_CONFIG["timeout"]
    ) as client:
        yield client

@pytest.fixture
def sample_agent_data():
    """Sample agent data for testing"""
    return {
        "basic_agent": {
            "name": "Test Front Desk Agent",
            "department_codes": ["FD"],
            "permissions": ["read", "write"],
            "skills": ["hotel_checkin", "guest_communications"]
        },
        "admin_agent": {
            "name": "Test System Administrator",
            "department_codes": ["admin", "management"],
            "permissions": ["read", "write", "delete", "admin"],
            "email": "admin@test.com",
            "metadata": {
                "agent_type": "admin",
                "access_level": "super_admin",
                "emergency_override": True
            }
        },
        "staff_agent": {
            "name": "Test Staff Agent",
            "department_codes": ["FD"],
            "permissions": ["read", "write"],
            "staff_details": {
                "employee_id": "EMP001",
                "role": "agent",
                "email": "staff@test.com",
                "phone": "+1-555-0123",
                "department": "front_desk"
            }
        }
    }

@pytest.fixture
def sample_bulk_agent_data():
    """Sample bulk agent data for testing"""
    return [
        {
            "name": f"Test Agent {i}",
            "department_codes": ["FD"],
            "permissions": ["read", "write"]
        }
        for i in range(1, 4)
    ]

@pytest.fixture
def sample_swap_data():
    """Sample agent swap data for testing"""
    return {
        "agent_swap": {
            "source_agent_id": "agent-001",
            "target_agent_id": "agent-002",
            "swap_type": "capabilities",
            "reason": "Performance optimization",
            "duration_minutes": 60,
            "preserve_context": True
        },
        "capability_exchange": {
            "agent_id": "agent-001",
            "capabilities_to_add": ["advanced_analytics", "predictive_modeling"],
            "capabilities_to_remove": ["basic_reporting"],
            "temporary": False,
            "duration_hours": 24
        },
        "handoff": {
            "source_agent_id": "agent-001",
            "target_agent_id": "agent-003",
            "conversation_id": "conv-123",
            "handoff_reason": "Escalation to specialist",
            "transfer_context": True
        }
    }

@pytest.fixture
def sample_tool_data():
    """Sample tool data for testing"""
    return {
        "basic_tool": {
            "name": "room_availability_checker",
            "description": "Check room availability",
            "category": "hotel_operations",
            "property_types": ["hotel"],
            "parameters": {
                "room_type": "string",
                "checkin_date": "date",
                "checkout_date": "date"
            },
            "version": "1.0.0"
        },
        "advanced_tool": {
            "name": "predictive_analytics",
            "description": "Advanced analytics with ML predictions",
            "category": "analytics",
            "property_types": ["hotel", "apartment"],
            "parameters": {
                "data_source": "string",
                "model_type": "string",
                "prediction_horizon": "integer"
            },
            "version": "2.1.0",
            "dependencies": ["numpy", "pandas", "scikit-learn"]
        }
    }

@pytest.fixture
def performance_metrics():
    """Performance metrics fixture for benchmarking"""
    return {
        "targets": {
            "api_response_time": 200,  # milliseconds
            "database_query_time": 50,  # milliseconds
            "memory_usage": 512,  # MB
            "cpu_usage": 70  # percentage
        },
        "thresholds": {
            "api_response_time_warning": 500,
            "api_response_time_critical": 1000,
            "database_query_time_warning": 100,
            "database_query_time_critical": 500,
            "memory_usage_warning": 1024,
            "memory_usage_critical": 2048
        }
    }

@pytest.fixture
def security_test_data():
    """Security test data for vulnerability testing"""
    return {
        "sql_injection": {
            "malicious_input": "'; DROP TABLE agents; --",
            "sanitized_input": "admin"
        },
        "xss": {
            "malicious_script": "<script>alert('XSS')</script>",
            "sanitized_input": "&lt;script&gt;alert(&#39;XSS&#39;)&lt;/script&gt;"
        },
        "authentication": {
            "valid_api_key": TEST_CONFIG["admin_api_key"],
            "invalid_api_key": "invalid-key",
            "expired_token": "expired-token-123"
        },
        "rate_limiting": {
            "legitimate_requests": [f"request-{i}" for i in range(50)],
            "excessive_requests": [f"request-{i}" for i in range(200)]
        }
    }

@pytest.fixture
def temp_config_file():
    """Temporary configuration file for testing"""
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    
    config = {
        "ENVIRONMENT": "testing",
        "DEBUG": "true",
        "DATABASE_URL": "bolt://localhost:7687",
        "REDIS_URL": "redis://localhost:6379/0",
        "ADMIN_API_KEY": "test-admin-key-12345",
        "LOG_LEVEL": "DEBUG"
    }
    
    json.dump(config, temp_file)
    temp_file.close()
    
    return temp_file.name

# Test markers registration
def pytest_configure(config):
    """Custom pytest configuration"""
    config.addinivalue_line(
        "markers",
        "unit: mark test as unit test"
    )
    config.addinivalue_line(
        "markers",
        "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers",
        "security: mark test as security test"
    )
    config.addinivalue_line(
        "markers",
        "performance: mark test as performance test"
    )
    config.addinivalue_line(
        "markers",
        "load: mark test as load test"
    )

# Utility functions
async def wait_for_condition(condition_func, timeout: float = 10.0, interval: float = 0.1):
    """Wait for a condition to become true"""
    start_time = datetime.utcnow()
    
    while (datetime.utcnow() - start_time).total_seconds() < timeout:
        if await condition_func():
            return True
        await asyncio.sleep(interval)
    
    return False

def assert_valid_uuid(uuid_string: str):
    """Assert that a string is a valid UUID"""
    import uuid
    try:
        uuid.UUID(uuid_string)
    except ValueError:
        pytest.fail(f"Expected valid UUID, got: {uuid_string}")

def assert_api_response_structure(response: Dict[str, Any], expected_keys: list = None):
    """Assert proper API response structure"""
    assert "success" in response, "Response missing 'success' field"
    assert isinstance(response["success"], bool), "Response 'success' must be boolean"
    
    if expected_keys:
        for key in expected_keys:
            assert key in response, f"Response missing expected key: {key}"

def assert_error_response(response: Dict[str, Any], expected_status_code: int = None):
    """Assert proper error response structure"""
    assert response["success"] is False, "Error response should have success=false"
    assert "error" in response, "Error response should have 'error' field"
    
    if expected_status_code:
        assert "status_code" in response, f"Error response should have status_code"
        assert response["status_code"] == expected_status_code

# Environment cleanup
@pytest.fixture(autouse=True)
def cleanup_test_environment():
    """Automatically clean up test environment after each test"""
    yield
    # Add any cleanup logic here
    pass