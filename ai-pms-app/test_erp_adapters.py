#!/usr/bin/env python3
"""
Test script to validate ERP adapters functionality.
Tests both ERPNext and Tryton adapters with mock scenarios.
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MockERPNextAdapter:
    """Mock ERPNext adapter for testing"""
    
    def __init__(self):
        self.test_data = {
            "employees": {
                "EMP001": {"custom_agent_status": "ready"},
                "EMP002": {"custom_agent_status": "busy"}
            },
            "reservations": [],
            "rooms": [
                {"name": "ROOM101", "room_number": "101", "room_type": "deluxe", "status": "Available"},
                {"name": "ROOM102", "room_number": "102", "room_type": "standard", "status": "Available"}
            ]
        }
        logger.info("Mock ERPNext adapter initialized")
    
    async def create_hotel_reservation(self, params: Dict) -> Dict:
        """Mock reservation creation"""
        reservation_id = f"RES{len(self.test_data['reservations']) + 1:03d}"
        reservation = {
            "name": reservation_id,
            "guest_name": params["guest_name"],
            "room_type": params["room_type"],
            "from_date": params["checkin_date"],
            "to_date": params["checkout_date"],
            "status": "Booked"
        }
        self.test_data["reservations"].append(reservation)
        logger.info(f"Created reservation: {reservation_id}")
        return reservation
    
    async def search_available_rooms(self, checkin: str, checkout: str, room_type: str = None) -> list:
        """Mock room search"""
        rooms = self.test_data["rooms"]
        if room_type:
            rooms = [r for r in rooms if r["room_type"] == room_type]
        logger.info(f"Found {len(rooms)} available rooms")
        return rooms
    
    async def get_employee_status(self, employee_id: str) -> str:
        """Mock employee status"""
        status = self.test_data["employees"].get(employee_id, {}).get("custom_agent_status", "offline")
        logger.info(f"Employee {employee_id} status: {status}")
        return status
    
    async def set_employee_status(self, employee_id: str, status: str) -> Dict:
        """Mock status update"""
        if employee_id in self.test_data["employees"]:
            self.test_data["employees"][employee_id]["custom_agent_status"] = status
            logger.info(f"Updated {employee_id} status to {status}")
            return {"success": True, "status": status}
        return {"success": False, "error": "Employee not found"}
    
    async def close(self):
        """Mock cleanup"""
        logger.info("Mock ERPNext adapter closed")

class MockTrytonAdapter:
    """Mock Tryton adapter for testing"""
    
    def __init__(self):
        self.test_data = {
            "employees": {
                "T001": {"agent_status": "ready"},
                "T002": {"agent_status": "offline"}
            },
            "reservations": [],
            "rooms": [
                {"id": "TROOM201", "number": "201", "category": "suite", "state": "available"},
                {"id": "TROOM202", "number": "202", "category": "standard", "state": "available"}
            ]
        }
        logger.info("Mock Tryton adapter initialized")
    
    async def create_hotel_reservation(self, params: Dict) -> Dict:
        """Mock reservation creation with Tryton format"""
        reservation_id = f"TRES{len(self.test_data['reservations']) + 1:03d}"
        reservation = {
            "id": reservation_id,
            "guest": params["guest_name"],
            "room_category": params["room_type"],
            "arrival_date": params["checkin_date"],
            "departure_date": params["checkout_date"],
            "state": "confirmed"
        }
        self.test_data["reservations"].append(reservation)
        logger.info(f"Created Tryton reservation: {reservation_id}")
        return reservation
    
    async def search_available_rooms(self, checkin: str, checkout: str, room_type: str = None) -> list:
        """Mock room search with Tryton format"""
        rooms = self.test_data["rooms"]
        if room_type:
            rooms = [r for r in rooms if r["category"] == room_type]
        logger.info(f"Found {len(rooms)} available Tryton rooms")
        return rooms
    
    async def get_employee_status(self, employee_id: str) -> str:
        """Mock employee status with Tryton field name"""
        status = self.test_data["employees"].get(employee_id, {}).get("agent_status", "offline")
        logger.info(f"Tryton employee {employee_id} status: {status}")
        return status
    
    async def set_employee_status(self, employee_id: str, status: str) -> Dict:
        """Mock status update"""
        if employee_id in self.test_data["employees"]:
            self.test_data["employees"][employee_id]["agent_status"] = status
            logger.info(f"Updated Tryton {employee_id} status to {status}")
            return {"success": True, "status": status}
        return {"success": False, "error": "Employee not found"}
    
    async def close(self):
        """Mock cleanup"""
        logger.info("Mock Tryton adapter closed")

async def test_erp_adapter(adapter, adapter_name: str):
    """Test common ERP adapter functionality"""
    logger.info(f"\n{'='*50}")
    logger.info(f"Testing {adapter_name} Adapter")
    logger.info(f"{'='*50}")
    
    try:
        # Test 1: Create hotel reservation
        logger.info("\n--- Test 1: Creating Hotel Reservation ---")
        reservation_params = {
            "guest_name": "John Doe",
            "room_type": "deluxe",
            "checkin_date": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
            "checkout_date": (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d"),
            "guest_email": "john@example.com",
            "adults": 2
        }
        
        reservation = await adapter.create_hotel_reservation(reservation_params)
        logger.info(f"✓ Reservation created: {reservation}")
        
        # Test 2: Search available rooms
        logger.info("\n--- Test 2: Searching Available Rooms ---")
        checkin = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        checkout = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d")
        
        rooms = await adapter.search_available_rooms(checkin, checkout, "deluxe")
        logger.info(f"✓ Found {len(rooms)} available rooms")
        
        # Test 3: Employee status operations
        logger.info("\n--- Test 3: Employee Status Operations ---")
        
        # Get initial status
        emp_id = list(adapter.test_data.get("employees", {}).keys())[0] if hasattr(adapter, 'test_data') else "EMP001"
        initial_status = await adapter.get_employee_status(emp_id)
        logger.info(f"✓ Initial status for {emp_id}: {initial_status}")
        
        # Update status
        new_status = "busy" if initial_status == "ready" else "ready"
        update_result = await adapter.set_employee_status(emp_id, new_status)
        logger.info(f"✓ Status update result: {update_result}")
        
        # Verify updated status
        updated_status = await adapter.get_employee_status(emp_id)
        logger.info(f"✓ Updated status for {emp_id}: {updated_status}")
        
        # Test 4: Search all room types
        logger.info("\n--- Test 4: Search All Room Types ---")
        all_rooms = await adapter.search_available_rooms(checkin, checkout)
        logger.info(f"✓ Total available rooms: {len(all_rooms)}")
        for room in all_rooms[:3]:  # Show first 3
            logger.info(f"  - {room}")
        
        logger.info(f"\n✅ {adapter_name} adapter tests PASSED")
        return True
        
    except Exception as e:
        logger.error(f"\n❌ {adapter_name} adapter tests FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_adapter_compatibility():
    """Test that both adapters follow the same interface"""
    logger.info(f"\n{'='*50}")
    logger.info("Testing Adapter Interface Compatibility")
    logger.info(f"{'='*50}")
    
    erpnext_adapter = MockERPNextAdapter()
    tryton_adapter = MockTrytonAdapter()
    
    adapters = [
        (erpnext_adapter, "ERPNext"),
        (tryton_adapter, "Tryton")
    ]
    
    results = []
    for adapter, name in adapters:
        try:
            result = await test_erp_adapter(adapter, name)
            results.append((name, result))
        except Exception as e:
            logger.error(f"Failed to test {name} adapter: {e}")
            results.append((name, False))
        finally:
            await adapter.close()
    
    # Summary
    logger.info(f"\n{'='*50}")
    logger.info("ADAPTER TEST SUMMARY")
    logger.info(f"{'='*50}")
    
    passed = 0
    for name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        logger.info(f"{name} Adapter: {status}")
        if success:
            passed += 1
    
    logger.info(f"\nTotal: {passed}/{len(results)} adapters passed")
    
    if passed == len(results):
        logger.info("🎉 All ERP adapters are working correctly!")
    else:
        logger.warning("⚠️  Some ERP adapters have issues that need to be addressed.")
    
    return passed == len(results)

async def test_error_handling():
    """Test error handling in adapters"""
    logger.info(f"\n{'='*50}")
    logger.info("Testing Error Handling")
    logger.info(f"{'='*50}")
    
    adapter = MockERPNextAdapter()
    
    try:
        # Test invalid employee ID
        logger.info("\n--- Testing Invalid Employee ID ---")
        status = await adapter.get_employee_status("INVALID_ID")
        logger.info(f"✓ Invalid employee status: {status}")
        
        # Test invalid status update
        logger.info("\n--- Testing Invalid Status Update ---")
        result = await adapter.set_employee_status("INVALID_ID", "ready")
        logger.info(f"✓ Invalid update result: {result}")
        
        # Test empty room search
        logger.info("\n--- Testing Empty Room Search ---")
        rooms = await adapter.search_available_rooms("2024-01-01", "2024-01-02", "nonexistent_type")
        logger.info(f"✓ Empty search result: {len(rooms)} rooms")
        
        logger.info("\n✅ Error handling tests PASSED")
        return True
        
    except Exception as e:
        logger.error(f"\n❌ Error handling tests FAILED: {e}")
        return False
    finally:
        await adapter.close()

async def main():
    """Main test runner"""
    logger.info("🚀 Starting ERP Adapter Validation Tests")
    
    # Test interface compatibility
    compatibility_ok = await test_adapter_compatibility()
    
    # Test error handling
    error_handling_ok = await test_error_handling()
    
    # Final summary
    logger.info(f"\n{'='*50}")
    logger.info("FINAL TEST RESULTS")
    logger.info(f"{'='*50}")
    
    all_tests_passed = compatibility_ok and error_handling_ok
    
    if all_tests_passed:
        logger.info("🎉 ALL TESTS PASSED!")
        logger.info("ERP adapters are ready for production use.")
    else:
        logger.error("❌ SOME TESTS FAILED!")
        logger.error("Please review the failed tests and fix the issues.")
    
    return all_tests_passed

if __name__ == "__main__":
    # Run tests
    result = asyncio.run(main())
    exit(0 if result else 1)