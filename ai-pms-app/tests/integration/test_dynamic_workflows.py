"""
Dynamic Workflow Integration Tests
Tests hotel workflow scenarios, state management, and LLM integration
"""

import pytest
import asyncio
import json
import time
from datetime import datetime
from httpx import AsyncClient

@pytest.mark.asyncio
@pytest.mark.integration
class TestDynamicWorkflows:
    """Integration tests for dynamic workflow system"""
    
    async def test_guest_checkin_workflow(self):
        """Test complete guest check-in workflow"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            session_id = f"checkin_workflow_{int(time.time())}"
            
            # Step 1: Initial check-in request
            checkin_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I need to check in, my name is John Doe, reservation #12345",
                    "user_id": session_id,
                    "department_hint": "FD"
                }
            )
            assert checkin_response.status_code == 200
            checkin_data = checkin_response.json()
            assert checkin_data["department_detected"] == "FD"
            assert "check" in checkin_data["response"].lower() or "reservation" in checkin_data["response"].lower()
            
            # Step 2: Room assignment request
            room_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "What room number has been assigned to me?",
                    "user_id": session_id
                }
            )
            assert room_response.status_code == 200
            room_data = room_response.json()
            assert "room" in room_data["response"].lower()
            
            # Step 3: Access card/confirmation
            access_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I need my room access card and directions to the room",
                    "user_id": session_id
                }
            )
            assert access_response.status_code == 200
            access_data = access_response.json()
            assert "card" in access_data["response"].lower() or "direction" in access_data["response"].lower()
            
            # Step 4: Welcome and services information
            welcome_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "Thank you! What services are available and what's the WiFi password?",
                    "user_id": session_id
                }
            )
            assert welcome_response.status_code == 200
            welcome_data = welcome_response.json()
            assert "welcome" in welcome_data["response"].lower() or "wifi" in welcome_data["response"].lower()
    
    async def test_maintenance_request_workflow(self):
        """Test maintenance request workflow with escalation"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            session_id = f"maintenance_workflow_{int(time.time())}"
            
            # Step 1: Initial maintenance request
            maintenance_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "The air conditioner in room 404 is not working and making noise",
                    "user_id": session_id,
                    "department_hint": "MT"
                }
            )
            assert maintenance_response.status_code == 200
            maintenance_data = maintenance_response.json()
            assert maintenance_data["department_detected"] == "MT"
            assert "maintenance" in maintenance_data["response"].lower() or "technician" in maintenance_data["response"].lower()
            
            # Step 2: Problem escalation (still not working)
            escalate_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I reported this issue 2 hours ago and it's still not fixed. This is urgent!",
                    "user_id": session_id
                }
            )
            assert escalate_response.status_code == 200
            escalate_data = escalate_response.json()
            assert "urgent" in escalate_data["response"].lower() or "escalate" in escalate_data["response"].lower()
            
            # Step 3: Request status update
            status_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "Can you provide an update on when the technician will arrive?",
                    "user_id": session_id
                }
            )
            assert status_response.status_code == 200
            status_data = status_response.json()
            assert "update" in status_data["response"].lower() or "technician" in status_data["response"].lower()
            
            # Step 4: Resolution confirmation
            resolution_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "Thank you! The technician fixed the air conditioner. Can I get a confirmation number?",
                    "user_id": session_id
                }
            )
            assert resolution_response.status_code == 200
            resolution_data = resolution_response.json()
            assert "confirmation" in resolution_data["response"].lower() or "fixed" in resolution_data["response"].lower()
    
    async def test_room_service_workflow(self):
        """Test room service workflow from order to delivery"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            session_id = f"room_service_workflow_{int(time.time())}"
            
            # Step 1: Initial room service request
            service_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I'd like to order room service: a Caesar salad and a glass of red wine",
                    "user_id": session_id,
                    "department_hint": "FB"
                }
            )
            assert service_response.status_code == 200
            service_data = service_response.json()
            assert service_data["department_detected"] == "FB"
            assert "order" in service_data["response"].lower() or "menu" in service_data["response"].lower()
            
            # Step 2: Order confirmation
            confirm_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "That sounds perfect. Can you confirm my order and tell me the total?",
                    "user_id": session_id
                }
            )
            assert confirm_response.status_code == 200
            confirm_data = confirm_response.json()
            assert "confirm" in confirm_data["response"].lower() or "total" in confirm_data["response"].lower()
            
            # Step 3: Special requests
            special_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "Can I have extra napkins and low-fat dressing for the salad?",
                    "user_id": session_id
                }
            )
            assert special_response.status_code == 200
            special_data = special_response.json()
            assert len(special_data["response"]) > 10
            
            # Step 4: Delivery time and follow-up
            delivery_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "What time should I expect delivery and can I track it?",
                    "user_id": session_id
                }
            )
            assert delivery_response.status_code == 200
            delivery_data = delivery_response.json()
            assert "time" in delivery_data["response"].lower() or "delivery" in delivery_data["response"].lower()
    
    async def test_complaint_handling_workflow(self):
        """Test complaint handling workflow with escalation"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            session_id = f"complaint_workflow_{int(time.time())}"
            
            # Step 1: Initial complaint
            complaint_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I'm very upset about the noise from the room above mine starting at 2 AM",
                    "user_id": session_id,
                    "department_hint": "FD"
                }
            )
            assert complaint_response.status_code == 200
            complaint_data = complaint_response.json()
            assert complaint_data["department_detected"] in ["FD", "SEC"]
            
            # Step 2: Request manager escalation
            escalate_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I've already called about this twice tonight and nothing has been done. I want to speak to a manager immediately",
                    "user_id": session_id
                }
            )
            assert escalate_response.status_code == 200
            escalate_data = escalate_response.json()
            assert "manager" in escalate_data["response"].lower() or "escalate" in escalate_data["response"].lower()
            
            # Step 3: Resolution request
            resolution_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I'd like a room change and compensation for the disturbance",
                    "user_id": session_id
                }
            )
            assert resolution_response.status_code == 200
            resolution_data = resolution_response.json()
            assert "compensat" in resolution_data["response"].lower() or "room change" in resolution_data["response"].lower()
    
    async def test_checkout_workflow(self):
        """Test guest checkout workflow"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            session_id = f"checkout_workflow_{int(time.time())}"
            
            # Step 1: Checkout request
            checkout_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I'd like to check out from room 404",
                    "user_id": session_id,
                    "department_hint": "FD"
                }
            )
            assert checkout_response.status_code == 200
            checkout_data = checkout_response.json()
            assert checkout_data["department_detected"] == "FD"
            assert "check" in checkout_data["response"].lower() or "check out" in checkout_data["response"].lower()
            
            # Step 2: Bill inquiry
            bill_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "Can you provide me with my final bill and any additional charges?",
                    "user_id": session_id
                }
            )
            assert bill_response.status_code == 200
            bill_data = bill_response.json()
            assert "bill" in bill_data["response"].lower() or "charge" in bill_data["response"].lower()
            
            # Step 3: Payment processing
            payment_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "I'd like to pay by credit card. What do I need to do?",
                    "user_id": session_id
                }
            )
            assert payment_response.status_code == 200
            payment_data = payment_response.json()
            assert "payment" in payment_data["response"].lower() or "card" in payment_data["response"].lower()
            
            # Step 4: Departure confirmation
            departure_response = await client.post(
                "/api/chat/message",
                json={
                    "message": "Thank you for everything. Is there a taxi available to the airport?",
                    "user_id": session_id
                }
            )
            assert departure_response.status_code == 200
            departure_data = departure_response.json()
            assert "taxi" in departure_data["response"].lower() or "departure" in departure_data["response"].lower()

@pytest.mark.asyncio
@pytest.mark.integration
@pytest.mark.performance
class TestWorkflowPerformance:
    """Performance tests for workflow system"""
    
    async def test_concurrent_workflows(self):
        """Test multiple workflows running simultaneously"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            
            # Create concurrent workflow sessions
            workflows = [
                {
                    "name": "checkin",
                    "messages": [
                        "I need to check in",
                        "What's my room number?",
                        "Where's the elevator?"
                    ]
                },
                {
                    "name": "maintenance",
                    "messages": [
                        "My TV is not working",
                        "Can you send a technician?",
                        "When will this be fixed?"
                    ]
                },
                {
                    "name": "room_service",
                    "messages": [
                        "I want to order room service",
                        "Do you have vegetarian options?",
                        "How long will delivery take?"
                    ]
                }
            ]
            
            # Execute all workflows concurrently
            tasks = []
            start_time = time.time()
            
            for i, workflow in enumerate(workflows):
                session_id = f"concurrent_workflow_{workflow['name']}_{int(time.time())}"
                
                for message in workflow["messages"]:
                    task = client.post(
                        "/api/chat/message",
                        json={
                            "message": message,
                            "user_id": session_id
                        }
                    )
                    tasks.append(task)
            
            # Run all workflow messages concurrently
            responses = await asyncio.gather(*tasks)
            end_time = time.time()
            
            # Verify all responses succeeded
            successful_responses = sum(1 for response in responses if response.status_code == 200)
            total_messages = len(responses)
            
            assert successful_responses == total_messages, f"Only {successful_responses}/{total_messages} workflow messages succeeded"
            
            total_time = end_time - start_time
            avg_time = total_time / total_messages
            
            # Performance assertions for concurrent workflows
            assert total_time < 10.0, f"Concurrent workflows took too long: {total_time}s"
            assert avg_time < 2000, f"Average workflow message time too slow: {avg_time}ms"
    
    async def test_workflow_state_persistence(self):
        """Test workflow state persistence across multiple steps"""
        async with AsyncClient(base_url="http://localhost:8000") as client:
            session_id = f"state_workflow_{int(time.time())}"
            
            # Execute multi-step workflow with state references
            workflow_steps = [
                "I'm checking in to room 205 under name Alice Smith",
                "Can I get a late check out until 2 PM tomorrow?",
                "I need an extra blanket and a 6 AM wake up call",
                "What's the breakfast menu and hours?",
                "Can you book a restaurant table for 2 people at 7 PM?"
                "I forgot my phone charger in the room, can someone check?",
                "Where is the fitness center and what are the hours?",
                "Can I get a copy of my bill sent to my email?",
                "I need a taxi to the airport at 3 PM tomorrow"
            ]
            
            responses = []
            for i, message in enumerate(workflow_steps):
                start_time = time.time()
                response = await client.post(
                    "/api/chat/message",
                    json={
                        "message": message,
                        "user_id": session_id
                    }
                )
                end_time = time.time()
                
                assert response.status_code == 200
                data = response.json()
                
                response_time = (end_time - start_time) * 1000
                responses.append({
                    "step": i + 1,
                    "message": message,
                    "response_time": response_time,
                    "department": data.get("department_detected"),
                    "response_length": len(data.get("response", ""))
                })
                
                # Performance should be consistent
                assert response_time < 500, f"Step {i+1} too slow: {response_time}ms"
            
            # Analyze workflow performance
            avg_response_time = sum(r["response_time"] for r in responses) / len(responses)
            max_response_time = max(r["response_time"] for r in responses)
            
            assert avg_response_time < 300, f"Average workflow time too slow: {avg_response_time}ms"
            assert max_response_time < 800, f"Max workflow time too slow: {max_response_time}ms"
            
            # Verify workflow consistency (same user gets consistent handling)
            departments = set(r["department"] for r in responses)
            assert len(departments) <= 3, f"Too many different departments: {departments}"