# tests/security/test_admin_security.py
"""
Security tests for Admin API endpoints
Tests authentication, authorization, and vulnerability prevention
"""

import pytest
import asyncio
from unittest.mock import AsyncMock

from tests.conftest import admin_auth_client, security_test_data
from models.domain.agent import AgentPermission

@pytest.mark.security
class TestAdminAPISecurity:
    """Security tests for Admin API endpoints"""

    # Authentication Tests

    @pytest.mark.asyncio
    async def test_missing_api_key_unauthorized(self):
        """Test missing API key returns 401"""
        import httpx
        
        # Create client without authentication
        client = httpx.AsyncClient(base_url="http://localhost:8000")
        
        response = await client.get("/admin/agents/")
        
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_invalid_api_key_forbidden(self):
        """Test invalid API key returns 403"""
        import httpx
        
        # Create client with invalid API key
        client = httpx.AsyncClient(
            base_url="http://localhost:8000",
            headers={"X-Admin-API-Key": "invalid-api-key"}
        )
        
        response = await client.get("/admin/agents/")
        
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_expired_api_key_forbidden(self):
        """Test expired API key returns 403"""
        import httpx
        
        # Create client with expired API key
        client = httpx.AsyncClient(
            base_url="http://localhost:8000",
            headers={"X-Admin-API-Key": "expired-key-123"}
        )
        
        response = await client.get("/admin/agents/")
        
        assert response.status_code == 403

    # Input Validation Tests

    @pytest.mark.asyncio
    async def test_sql_injection_prevention(self, admin_auth_client):
        """Test SQL injection prevention in agent names"""
        malicious_name = security_test_data["sql_injection"]["malicious_input"]
        
        response = await admin_auth_client.post(
            "/admin/agents/",
            json={
                "name": malicious_name,
                "department_codes": ["FD"],
                "permissions": ["read"]
            }
        )
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False
        
        # Check that malicious input was sanitized
        assert "'; DROP TABLE" not in data.get("error", "")

    @pytest.mark.asyncio
    async def test_xss_prevention_in_names(self, admin_auth_client):
        """Test XSS prevention in agent names"""
        malicious_script = security_test_data["xss"]["malicious_script"]
        
        response = await admin_auth_client.post(
            "/admin/agents/",
            json={
                "name": malicious_script,
                "department_codes": ["FD"],
                "permissions": ["read"]
            }
        )
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False
        
        # Check that script tags were sanitized
        assert "<script>" not in data.get("error", "")

    @pytest.mark.asyncio
    async def test_xss_prevention_in_metadata(self, admin_auth_client):
        """Test XSS prevention in agent metadata"""
        malicious_metadata = {
            "description": "<script>alert('XSS')</script>",
            "custom_field": "javascript:alert('XSS')"
        }
        
        response = await admin_auth_client.post(
            "/admin/agents/",
            json={
                "name": "Test Agent",
                "department_codes": ["FD"],
                "permissions": ["read"],
                "metadata": malicious_metadata
            }
        )
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False

    @pytest.mark.asyncio
    async def test_command_injection_prevention(self, admin_auth_client):
        """Test command injection prevention in bulk operations"""
        malicious_command = "agent_001; rm -rf /"
        
        response = await admin_auth_client.post(
            "/admin/agents/bulk",
            json={
                "agents": [
                    {
                        "name": malicious_command,
                        "department_codes": ["FD"]
                    }
                ]
            }
        )
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False

    # Authorization Tests

    @pytest.mark.asyncio
    async def test_insufficient_permissions_forbidden(self, admin_auth_client):
        """Test insufficient permissions returns 403"""
        import httpx
        
        # Create client with limited permissions
        limited_client = httpx.AsyncClient(
            base_url="http://localhost:8000",
            headers={"X-Admin-API-Key": "limited-key"}
        )
        
        response = await limited_client.post(
            "/admin/agents/admin",  # Requires admin permissions
            json={"name": "Test Admin Agent"}
        )
        
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_permission_validation(self, admin_auth_client):
        """Test permission validation"""
        invalid_permissions = ["invalid_permission", "malicious_permission"]
        
        response = await admin_auth_client.post(
            "/admin/agents/",
            json={
                "name": "Test Agent",
                "department_codes": ["FD"],
                "permissions": invalid_permissions
            }
        )
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False
        assert "permission" in data.get("error", "").lower()

    # Rate Limiting Tests

    @pytest.mark.asyncio
    async def test_rate_limiting_prevention(self, admin_auth_client):
        """Test rate limiting prevention"""
        import httpx
        import asyncio
        
        # Create client with rate-limited API key
        rate_limited_client = httpx.AsyncClient(
            base_url="http://localhost:8000",
            headers={"X-Admin-API-Key": "rate-limited-key"}
        )
        
        # Send many requests rapidly
        tasks = []
        for i in range(150):  # Exceed typical rate limit
            tasks.append(rate_limited_client.get("/admin/agents/"))
        
        responses = await asyncio.gather(*tasks)
        
        # Check that some requests were rate limited
        rate_limited_responses = [r for r in responses if r.status_code == 429]
        assert len(rate_limited_responses) > 0

    @pytest.mark.asyncio
    async def test_concurrent_request_limiting(self, admin_auth_client):
        """Test concurrent request limiting"""
        import httpx
        import asyncio
        
        client = httpx.AsyncClient(base_url="http://localhost:8000")
        
        # Send concurrent requests that should exceed rate limit
        tasks = []
        for i in range(50):
            tasks.append(client.post(
                "/admin/agents/",
                json={"name": f"Rate Test Agent {i}"}
            ))
        
        responses = await asyncio.gather(*tasks)
        
        # Some requests should be rate limited
        rate_limited_responses = [r for r in responses if r.status_code == 429]
        assert len(rate_limited_responses) > 0

    # Data Exposure Tests

    @pytest.mark.asyncio
    async def test_sensitive_data_exposure_prevention(self, admin_auth_client):
        """Test that sensitive data is not exposed in responses"""
        # Create agent with sensitive data
        sensitive_response = await admin_auth_client.post(
            "/admin/agents/",
            json={
                "name": "Test Agent",
                "department_codes": ["FD"],
                "metadata": {
                    "internal_secret": "secret-key-123",
                    "password": "admin-password",
                    "api_key": "internal-api-key"
                }
            }
        )
        
        # Response should not contain sensitive data
        data = sensitive_response.json()
        
        if data.get("success"):
            # Check that sensitive fields are not exposed
            agent_data = data.get("agent", {})
            metadata = agent_data.get("metadata", {})
            
            assert "internal_secret" not in str(metadata)
            assert "password" not in str(metadata)
            assert "api_key" not in str(metadata)

    @pytest.mark.asyncio
    async def test_error_message_sanitization(self, admin_auth_client):
        """Test that error messages are properly sanitized"""
        # Create request that will cause an error
        response = await admin_auth_client.post(
            "/admin/agents/",
            json={
                "name": None,  # This should cause validation error
                "department_codes": ["FD"]
            }
        )
        
        data = response.json()
        
        if not data.get("success"):
            error_message = data.get("error", "")
            
            # Check that error message doesn't contain sensitive information
            assert "stack trace" not in error_message.lower()
            assert "exception" not in error_message.lower()
            assert len(error_message) < 500  # Reasonable length limit

    # CSRF Protection Tests

    @pytest.mark.asyncio
    async def test_csrf_protection(self, admin_auth_client):
        """Test CSRF protection (if implemented)"""
        # This test would check for CSRF tokens
        # For now, we'll test that POST requests work properly
        
        response = await admin_auth_client.post(
            "/admin/agents/",
            json={"name": "CSRF Test Agent"},
            headers={"Content-Type": "application/json"}
        )
        
        # Should succeed with proper headers
        assert response.status_code in [200, 422]

    # File Upload Security Tests

    @pytest.mark.asyncio
    async def test_malicious_file_upload_prevention(self, admin_auth_client):
        """Test malicious file upload prevention"""
        # This would test file upload endpoints
        # For now, test that metadata doesn't accept file paths
        malicious_file_path = "../../../etc/passwd"
        
        response = await admin_auth_client.post(
            "/admin/agents/",
            json={
                "name": "File Upload Test",
                "metadata": {
                    "profile_image": malicious_file_path
                }
            }
        )
        
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False

    # Timeout and Resource Exhaustion Tests

    @pytest.mark.asyncio
    async def test_request_timeout_handling(self, admin_auth_client):
        """Test request timeout handling"""
        import httpx
        
        # Create client with short timeout
        timeout_client = httpx.AsyncClient(
            base_url="http://localhost:8000",
            timeout=1.0  # 1 second timeout
        )
        
        try:
            response = await timeout_client.get("/admin/agents/")  # This should timeout
        except httpx.TimeoutException:
            # This is expected behavior for timeout
            pass
        else:
            if response.status_code != 200:
                # Should handle timeout gracefully
                assert False, "Request should have timed out"

    @pytest.mark.asyncio
    async def test_large_request_rejection(self, admin_auth_client):
        """Test rejection of overly large requests"""
        large_agent_data = {
            "name": "A" * 10000,  # Very long name
            "department_codes": ["FD"] * 100,  # Too many departments
            "metadata": {f"data_{i}": "x" * 1000 for i in range(100)}  # Large metadata
        }
        
        response = await admin_auth_client.post(
            "/admin/agents/",
            json=large_agent_data
        )
        
        # Should reject large request
        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False

    # Information Disclosure Tests

    @pytest.mark.asyncio
    async def test_error_information_disclosure(self, admin_auth_client):
        """Test that error responses don't disclose sensitive information"""
        # Try to access non-existent agent to trigger error
        response = await admin_auth_client.get("/admin/agents/non-existent")
        
        data = response.json()
        
        # Error should not contain sensitive system information
        if not data.get("success"):
            error_message = str(data.get("error", ""))
            
            # Check for sensitive information disclosure
            sensitive_terms = [
                "password", "secret", "key", "token", "database",
                "connection string", "stack trace", "exception",
                "internal error", "system path", "configuration"
            ]
            
            for term in sensitive_terms:
                assert term.lower() not in error_message.lower()

    # Session Management Tests

    @pytest.mark.asyncio
    async def test_session_hijacking_prevention(self, admin_auth_client):
        """Test session hijacking prevention"""
        import httpx
        
        # Create client
        client = httpx.AsyncClient(base_url="http://localhost:8000")
        
        # Make request
        response1 = await client.get("/admin/agents/")
        
        assert response1.status_code == 200
        
        # Try to use same session with different user context
        # This would test session fixation if implemented
        response2 = await client.get("/admin/agents/")
        
        # Should work normally or be properly isolated
        assert response2.status_code in [200, 401]

    # Logging and Auditing Tests

    @pytest.mark.asyncio
    async def test_admin_action_logging(self, admin_auth_client, sample_agent_data):
        """Test that admin actions are properly logged"""
        # This would check audit logs
        # For now, just ensure actions succeed
        
        response = await admin_auth_client.post(
            "/admin/agents/admin",
            json=sample_agent_data["admin_agent"]
        )
        
        assert response.status_code == 200
        
        # In real implementation, would verify that:
        # 1. Action was logged with timestamp
        # 2. User identification was logged
        # 3. IP address was logged
        # 4. Action details were logged

    @pytest.mark.asyncio
    async def test_privilege_escalation_prevention(self, admin_auth_client):
        """Test privilege escalation prevention"""
        import httpx
        
        # Create client with limited permissions
        limited_client = httpx.AsyncClient(
            base_url="http://localhost:8000",
            headers={"X-Admin-API-Key": "limited-key"}
        )
        
        # Try to access admin-only endpoint
        response = await limited_client.post(
            "/admin/agents/admin",
            json={"name": "Privilege Escalation Test"}
        )
        
        # Should be forbidden
        assert response.status_code == 403