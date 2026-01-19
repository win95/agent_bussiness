# app/services/business_service_examples.py
"""
Business Service Layer Usage Examples
Demonstrates how to use the enhanced reservation and room services with pricing and business processes
"""

import asyncio
import logging
from datetime import datetime, timedelta

from app.services.base.service_registry import (
    initialize_services,
    get_reservation_service,
    get_room_service,
    get_pricing_service,
    cleanup_services
)
from app.services.reservations.reservation_service import ReservationRequest
from app.services.rooms.room_service import RoomAvailabilityRequest, RoomStatus

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def example_pricing_calculation():
    """Example: Calculate room pricing with dynamic rules"""
    print("\n=== Pricing Calculation Example ===")
    
    try:
        # Get pricing service
        pricing_service = await get_pricing_service()
        
        # Calculate price for a standard room
        checkin = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        checkout = (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d")
        
        pricing_result = await pricing_service.calculate_room_price(
            room_type="standard",
            checkin_date=checkin,
            checkout_date=checkout,
            occupancy=2,
            promotional_code="SUMMER2024"
        )
        
        print(f"Room Pricing Result:")
        print(f"  Room Type: {pricing_result['room_type']}")
        print(f"  Total Amount: ${pricing_result['total_amount']} {pricing_result['currency']}")
        print(f"  Average Rate: ${pricing_result['average_rate']} per night")
        print(f"  Nights: {pricing_result['nights']}")
        print(f"  Daily Rates:")
        for day_rate in pricing_result['daily_rates']:
            print(f"    {day_rate['date']}: ${day_rate['rate']}")
            for adj in day_rate['adjustments']:
                print(f"      - {adj['description']}")
        
        return pricing_result
        
    except Exception as e:
        logger.error(f"Pricing calculation failed: {str(e)}")
        return None

async def example_room_availability_search():
    """Example: Search for available rooms"""
    print("\n=== Room Availability Search Example ===")
    
    try:
        # Get room service
        room_service = await get_room_service()
        
        # Create search request
        search_request = RoomAvailabilityRequest(
            checkin_date=(datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
            checkout_date=(datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d"),
            room_type="deluxe",
            occupancy=2,
            min_rooms=1,
            max_rooms=5
        )
        
        # Search for available rooms
        availability_result = await room_service.search_available_rooms(search_request)
        
        print(f"Room Search Results:")
        print(f"  Total Found: {availability_result['total_found']} rooms")
        
        for i, room in enumerate(availability_result['available_rooms'][:3]):
            print(f"  Room {i+1}:")
            print(f"    Number: {room.get('name', 'N/A')}")
            print(f"    Type: {room.get('room_type', 'N/A')}")
            print(f"    Pricing: ${room['pricing']['total_amount']} {room['pricing']['currency']}")
            print(f"    Features: {', '.join(room['features'].get('amenities', []))}")
        
        return availability_result
        
    except Exception as e:
        logger.error(f"Room availability search failed: {str(e)}")
        return None

async def example_reservation_creation():
    """Example: Create a new reservation with business process execution"""
    print("\n=== Reservation Creation Example ===")
    
    try:
        # Get reservation service
        reservation_service = await get_reservation_service()
        
        # Create reservation request
        reservation_request = ReservationRequest(
            guest_name="John Doe",
            guest_email="john.doe@example.com",
            guest_phone="+1234567890",
            room_type="deluxe",
            checkin_date=(datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
            checkout_date=(datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d"),
            adults=2,
            children=1,
            special_requests="Extra towels and late checkout",
            promotional_code="SUMMER2024",
            source="website"
        )
        
        # Create reservation
        reservation_result = await reservation_service.create_reservation(reservation_request)
        
        print(f"Reservation Created:")
        print(f"  Reservation ID: {reservation_result['reservation']['name']}")
        print(f"  Guest: {reservation_result['reservation']['guest_name']}")
        print(f"  Room Type: {reservation_result['reservation']['room_type']}")
        print(f"  Status: {reservation_result['status']}")
        print(f"  Total Amount: ${reservation_result['pricing']['total_amount']}")
        print(f"  Created At: {reservation_result['created_at']}")
        
        # Show business process result
        if 'process_result' in reservation_result:
            print(f"  Business Process Steps:")
            for step_name, step_info in reservation_result['process_result'].get('steps', {}).items():
                print(f"    {step_name}: {step_info['status']}")
        
        return reservation_result
        
    except Exception as e:
        logger.error(f"Reservation creation failed: {str(e)}")
        return None

async def example_room_status_management():
    """Example: Update room status with business process"""
    print("\n=== Room Status Management Example ===")
    
    try:
        # Get room service
        room_service = await get_room_service()
        
        # Update room status
        room_number = "101"  # Example room number
        new_status = RoomStatus.CLEANING
        
        status_result = await room_service.update_room_status(
            room_number=room_number,
            new_status=new_status,
            reason="Post-guest cleaning",
            notes="Deep cleaning required"
        )
        
        print(f"Room Status Updated:")
        print(f"  Room Number: {room_number}")
        print(f"  New Status: {status_result['new_status']}")
        print(f"  Previous Status: {status_result['previous_status']}")
        print(f"  Updated At: {status_result['updated_at']}")
        
        return status_result
        
    except Exception as e:
        logger.error(f"Room status update failed: {str(e)}")
        return None

async def example_room_status_summary():
    """Example: Get room status summary for dashboard"""
    print("\n=== Room Status Summary Example ===")
    
    try:
        # Get room service
        room_service = await get_room_service()
        
        # Get status summary
        summary = await room_service.get_room_status_summary()
        
        print(f"Room Status Summary:")
        print(f"  Total Rooms: {summary['total_rooms']}")
        print(f"  Occupancy Rate: {summary['occupancy_rate']}%")
        print(f"  Status Breakdown:")
        for status, count in summary['status_breakdown'].items():
            print(f"    {status}: {count}")
        print(f"  Room Type Breakdown:")
        for room_type, count in summary['room_type_breakdown'].items():
            print(f"    {room_type}: {count}")
        
        return summary
        
    except Exception as e:
        logger.error(f"Room status summary failed: {str(e)}")
        return None

async def example_service_registry_health_check():
    """Example: Check health of all services"""
    print("\n=== Service Health Check Example ===")
    
    try:
        from app.services.base.service_registry import service_registry
        
        # Get health status of all services
        health_status = await service_registry.health_check()
        
        print(f"Service Registry Health:")
        print(f"  Overall Status: {health_status['registry_status']}")
        print(f"  Initialized: {health_status['initialized']}")
        print(f"  Total Services: {health_status['total_services']}")
        
        print(f"  Individual Service Status:")
        for service_name, status_info in health_status['services'].items():
            print(f"    {service_name}: {status_info['status']}")
        
        return health_status
        
    except Exception as e:
        logger.error(f"Service health check failed: {str(e)}")
        return None

async def example_reservation_modification():
    """Example: Modify an existing reservation"""
    print("\n=== Reservation Modification Example ===")
    
    try:
        # Get reservation service
        reservation_service = await get_reservation_service()
        
        # First, let's assume we have a reservation ID from the previous example
        # In a real scenario, you would get this from a booking system
        reservation_id = "HOTEL-RES-2024-001"  # Example ID
        
        # Modifications to apply
        modifications = {
            "adults": 3,  # Increase number of adults
            "special_requests": "Extra bed and late checkout (3 PM)"
        }
        
        # Modify reservation
        modification_result = await reservation_service.modify_reservation(
            reservation_id, modifications
        )
        
        print(f"Reservation Modified:")
        print(f"  Reservation ID: {reservation_id}")
        print(f"  Modifications Applied: {modifications}")
        print(f"  Modified At: {modification_result['updated_at']}")
        
        return modification_result
        
    except Exception as e:
        logger.error(f"Reservation modification failed: {str(e)}")
        return None

async def main():
    """Main function to run all examples"""
    print("Starting Business Service Layer Examples...")
    
    # Initialize all services
    print("Initializing services...")
    success = await initialize_services()
    if not success:
        print("Failed to initialize services!")
        return
    
    print("Services initialized successfully!\n")
    
    try:
        # Run all examples
        await example_pricing_calculation()
        await example_room_availability_search()
        await example_reservation_creation()
        await example_room_status_management()
        await example_room_status_summary()
        await example_service_registry_health_check()
        await example_reservation_modification()
        
    except Exception as e:
        logger.error(f"Example execution failed: {str(e)}")
    
    finally:
        # Cleanup services
        print("\nCleaning up services...")
        await cleanup_services()
        print("Services cleaned up successfully!")

if __name__ == "__main__":
    asyncio.run(main())