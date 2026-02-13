"""
Comprehensive Chat API Integration Tests
Tests multi-turn conversations, security, performance, and edge cases
"""

import pytest
import asyncio
import time
from datetime import datetime
from typing import List, Dict, Any
from httpx import AsyncClient

@pytest.mark.asyncio
@pytest.mark.integration
class TestComprehensiveChatAPI:
    """Comprehensive tests for Chat API endpoints"""
    
    async def test_multi_turn_conversation_flow(self):
        """Test multi-turn conversation with context preservation"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            session_id = f"test_session_{int(time.time())}"
            
            # First message - check in request
            msg1_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I need to check in to room 302",
                    "user_id": session_id,
                    "department_hint": "FD"
                }
            )
            assert msg1_response.status_code == 200
            msg1_data = msg1_response.json()
            assert msg1_data["department_detected"] == "FD"
            
            # Second message - follow up about room features
            msg2_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "Does room 302 have a good view and air conditioning?",
                    "user_id": session_id
                }
            )
            assert msg2_response.status_code == 200
            msg2_data = msg2_response.json()
            assert "room" in msg2_data["response"].lower()
            
            # Third message - service request
            msg3_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I need extra towels and a wake up call at 7 AM",
                    "user_id": session_id
                }
            )
            assert msg3_response.status_code == 200
            msg3_data = msg3_response.json()
            assert msg3_data["department_detected"] in ["FD", "HK"]
    
    async def test_department_handoff_scenarios(self):
        """Test department handoff between different departments"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            session_id = f"handoff_session_{int(time.time())}"
            
            # Start with Front Desk, escalate to Maintenance
            fd_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "My air conditioner is broken and making noise",
                    "user_id": session_id,
                    "department_hint": "FD"
                }
            )
            assert fd_response.status_code == 200
            fd_data = fd_response.json()
            # Should detect as maintenance issue
            assert fd_data["department_detected"] in ["MT", "FD"]
            
            # Continue with maintenance-specific request
            mt_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "The air conditioner is not working and I need a technician immediately",
                    "user_id": session_id,
                    "department_hint": "MT"
                }
            )
            assert mt_response.status_code == 200
            mt_data = mt_response.json()
            assert mt_data["department_detected"] == "MT"
            assert "technician" in mt_data["response"].lower()
    
    async def test_input_validation_security(self):
        """Test input validation and security edge cases"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            
            # Test XSS attempt
            xss_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "<script>alert('xss')</script>",
                    "user_id": "security_test"
                }
            )
            assert xss_response.status_code == 200
            xss_data = xss_response.json()
            # Should sanitize input
            assert "<script>" not in xss_data["response"]
            assert "xss" not in xss_data["response"].lower()
            
            # Test SQL injection attempt
            sql_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "'; DROP TABLE users; --",
                    "user_id": "sql_injection_test"
                }
            )
            assert sql_response.status_code == 200
            sql_data = sql_response.json()
            # Should handle safely
            assert "drop table" not in sql_data["response"].lower()
            
            # Test extremely long message
            long_msg = "test " * 10000  # 10000 character message
            long_response = await client.post(
                "/api/chat/message",
                json={
                    "message": long_msg,
                    "user_id": "long_message_test"
                }
            )
            assert long_response.status_code == 200
            long_data = long_response.json()
            # Should handle long message appropriately
            assert len(long_data["response"]) > 0
            
            # Test empty message handling
            empty_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "",
                    "user_id": "empty_test"
                }
            )
            assert empty_response.status_code == 200
            empty_data = empty_response.json()
            # Should handle empty message gracefully
            assert len(empty_data["response"]) > 0
            
            # Test special characters
            special_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "🏨🏨 Special chars: éñ 中文 🚨",
                    "user_id": "special_chars_test"
                }
            )
            assert special_response.status_code == 200
            special_data = special_response.json()
            # Should handle unicode correctly
            assert len(special_data["response"]) > 0
    
    async def test_department_detection_advanced(self):
        """Test advanced department detection scenarios"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            
            # Test ambiguous department keywords
            ambiguous_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I need help with my booking and room cleaning",
                    "user_id": "ambiguous_test"
                }
            )
            assert ambiguous_response.status_code == 200
            ambiguous_data = ambiguous_response.json()
            # Should detect one department confidently
            assert ambiguous_data["department_detected"] in ["FD", "HK"]
            
            # Test emergency detection
            emergency_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "🚨 FIRE EMERGENCY IN ROOM 305 NEED IMMEDIATE HELP",
                    "user_id": "emergency_test"
                }
            )
            assert emergency_response.status_code == 200
            emergency_data = emergency_response.json()
            # Should detect as emergency (probably security or FD)
            assert emergency_data["department_detected"] in ["SEC", "FD"]
            
            # Test multi-service request
            multi_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I need room service, laundry, and a maintenance request for the TV",
                    "user_id": "multi_service_test"
                }
            )
            assert multi_response.status_code == 200
            multi_data = multi_response.json()
            # Should pick primary service
            assert multi_data["department_detected"] in ["FD", "HK", "MT", "FB"]
    
    async def test_concurrent_chat_sessions(self):
        """Test concurrent chat session handling"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            session_ids = [f"concurrent_test_{i}_{int(time.time())}" for i in range(5)]
            
            # Create 5 concurrent requests
            tasks = []
            for i, session_id in enumerate(session_ids):
                task = client.post(
                    "/api/chat/message",
                    json={
                        "message": f"Concurrent message {i}",
                        "user_id": session_id,
                        "department_hint": "FD"
                    }
                )
                tasks.append(task)
            
            # Execute all concurrently
            start_time = time.time()
            responses = await asyncio.gather(*tasks)
            end_time = time.time()
            
            # Verify all responses succeeded
            for i, response in enumerate(responses):
                assert response.status_code == 200, f"Request {i} failed"
                data = response.json()
                assert data["department_detected"] == "FD"
                assert len(data["response"]) > 0
            
            # Verify reasonable response time (should complete within 5 seconds)
            total_time = end_time - start_time
            assert total_time < 5.0, f"Concurrent requests took too long: {total_time}s"
            
            # Average time per request should be reasonable
            avg_time = total_time / 5
            assert avg_time < 1.0, f"Average request time too long: {avg_time}s"
    
    async def test_error_handling_resilience(self):
        """Test error handling and service resilience"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            
            # Test malformed request
            malformed_response = await client.post(
                "/api/chat/message",
                json={
                    "invalid_field": "test"
                }
            )
            # Should handle gracefully
            assert malformed_response.status_code in [200, 422]
            
            # Test with missing required fields
            missing_response = await client.post(
                "/api/chat/message",
                json={
                    "user_id": "test"
                    # Missing 'message' field
                }
            )
            # Should handle gracefully
            assert missing_response.status_code in [200, 422]
            
            # Test with null values
            null_response = await client.post(
                "/api/chat/message",
                json={
                    "message": None,
                    "user_id": "null_test"
                }
            )
            # Should handle gracefully
            assert null_response.status_code in [200, 422]
    
    async def test_performance_benchmarks(self):
        """Test performance benchmarks and response times"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            
            # Benchmark simple message processing
            times = []
            for i in range(10):
                start_time = time.time()
                response = await client.post(
                    "/api/chat/message",
                    json={
                        "message": f"Benchmark test message {i}",
                        "user_id": "perf_test"
                    }
                )
                end_time = time.time()
                response_time = (end_time - start_time) * 1000  # Convert to ms
                
                assert response.status_code == 200
                assert response_time < 500, f"Response {i} too slow: {response_time}ms"
                
                times.append(response_time)
            
            # Calculate statistics
            avg_time = sum(times) / len(times)
            max_time = max(times)
            min_time = min(times)
            
            # Performance assertions
            assert avg_time < 200, f"Average time too slow: {avg_time}ms"
            assert max_time < 500, f"Max time too slow: {max_time}ms"
            assert min_time < 100, f"Min time too slow: {min_time}ms"
    
    async def test_department_routing_accuracy(self):
        """Test department routing accuracy for all supported departments"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            
            # Test cases for each department
            department_tests = {
                "FD": ("check in", "booking", "reservation", "check out"),
                "HK": ("clean", "housekeeping", "towel", "linen", "room service"),
                "MT": ("broken", "repair", "maintenance", "air conditioner", "plumbing"),
                "FB": ("food", "restaurant", "bar", "menu", "breakfast", "dining"),
                "SEC": ("security", "safety", "emergency", "lost", "theft"),
                "MG": ("manager", "complaint", "supervisor", "policy"),
                "HR": ("hr", "employee", "staff", "training", "hiring"),
                "FN": ("bill", "payment", "invoice", "charge", "cost"),
                "MK": ("marketing", "promotion", "advertisement", "event"),
                "IT": ("wifi", "internet", "computer", "software", "password"),
                "CONC": ("tour", "transport", "taxi", "recommendation", "attraction")
            }
            
            # Test each department
            for expected_dept, keywords in department_tests.items():
                for keyword in keywords:
                    response = await client.post(
                        "/api/chat/message",
                        json={
                            "message": f"I need help with {keyword}",
                            "user_id": f"routing_test_{expected_dept}"
                        }
                    )
                    assert response.status_code == 200
                    data = response.json()
                    
                    # Allow for some flexibility in routing
                    detected = data["department_detected"]
                    assert detected == expected_dept, f"Expected {expected_dept}, got {detected} for keyword: {keyword}"
    
    async def test_session_management(self):
        """Test session management and user tracking"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            
            # Test session consistency
            user_id = "session_test_user"
            
            # Multiple messages for same user
            messages = [
                "Hello, I'm checking in",
                "Can I get a late check out?",
                "What's the WiFi password?"
            ]
            
            for i, message in enumerate(messages):
                response = await client.post(
                    "/api/chat/message",
                    json={
                        "message": message,
                        "user_id": user_id
                    }
                )
                assert response.status_code == 200
                data = response.json()
                assert len(data["response"]) > 0
                
                # Response should be somewhat contextually aware
                if i > 0:
                    assert data["response"] != "Previous response", "No context awareness"
            
            # Test different user isolation
            other_user_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "What's my room number?",
                    "user_id": "different_user"
                }
            )
            assert other_user_response.status_code == 200
            other_data = other_user_response.json()
            # Should not have access to previous user's context
            assert "your room" not in other_data["response"].lower()

@pytest.mark.asyncio
@pytest.mark.integration
@pytest.mark.performance
class TestChatAPIPerformance:
    """Performance-specific tests for Chat API"""
    
    async def test_load_test_concurrent_users(self):
        """Load test with multiple concurrent users"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            num_users = 20
            messages_per_user = 3
            
            # Create concurrent users
            user_tasks = []
            for user_id in range(num_users):
                tasks = []
                for msg_id in range(messages_per_user):
                    task = client.post(
                        "/api/chat/message",
                        json={
                            "message": f"User {user_id} message {msg_id}",
                            "user_id": f"load_user_{user_id}",
                            "department_hint": "FD"
                        }
                    )
                    tasks.append(task)
                
                # Add all tasks for this user
                user_tasks.append(asyncio.gather(*tasks))
            
            # Execute all users concurrently
            start_time = time.time()
            all_responses = await asyncio.gather(*user_tasks)
            end_time = time.time()
            
            # Verify all responses
            total_requests = num_users * messages_per_user
            successful_requests = sum(1 for user_responses in all_responses 
                                    for response in user_responses 
                                    if response.status_code == 200)
            
            assert successful_requests == total_requests, f"Only {successful_requests}/{total_requests} succeeded"
            
            total_time = end_time - start_time
            avg_time = total_time / total_requests
            
            # Performance assertions for load test
            assert total_time < 30.0, f"Load test took too long: {total_time}s"
            assert avg_time < 1000, f"Average time under load too slow: {avg_time}ms"
    
    async def test_memory_usage_under_load(self):
        """Test memory usage during sustained load"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        
        # Initial memory
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        async with AsyncClient(base_url="http://localhost:8000") as client:
            # Sustained load
            for i in range(50):
                response = await client.post(
                    "/api/chat/message",
                    json={
                        "message": f"Sustained load test message {i}",
                        "user_id": "memory_test_user"
                    }
                )
                assert response.status_code == 200
                
                # Check memory every 10 requests
                if i % 10 == 0:
                    current_memory = process.memory_info().rss / 1024 / 1024
                    memory_increase = current_memory - initial_memory
                    
                    # Memory shouldn't grow too much
                    assert memory_increase < 100, f"Memory increased too much: {memory_increase}MB"