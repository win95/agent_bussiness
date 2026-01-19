# mock-data-generator/generators/hotel_generator.py
"""
Hotel data generator for Hotel AI mock data generator
Generates realistic hotel configuration and rooms
"""

from typing import Dict, List, Any
import json

from .base_generator import BaseDataGenerator

class HotelGenerator(BaseDataGenerator):
    """Generate realistic hotel data"""
    
    async def generate_hotel_config(self) -> Dict[str, Any]:
        """Generate main hotel configuration"""
        hotel_types = ["Business Hotel", "Resort Hotel", "Boutique Hotel", "Conference Hotel"]
        selected_type = self.random.choice(hotel_types)
        
        return {
            "id": "HOTEL_MOCK_001",
            "name": f"{self.faker.company().replace('Inc', 'Hotel & Resort')}",
            "type": selected_type,
            "rating": round(self.random.uniform(3.5, 5.0), 1),
            "location": self._generate_location(),
            "facilities": self._generate_facilities(),
            "operating_hours": "24/7",
            "total_rooms": 50,
            "check_in_time": "15:00",
            "check_out_time": "11:00",
            "created_at": datetime.now().isoformat(),
            "mock_data": True,
            "mock_namespace": "MOCK_DATA"
        }
    
    async def generate_rooms(self, hotel_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate 50 realistic rooms"""
        room_types = [
            {"type": "Standard", "count": 25, "base_rate": 150, "size": "25-30 sq m"},
            {"type": "Deluxe", "count": 15, "base_rate": 250, "size": "35-40 sq m"},
            {"type": "Suite", "count": 8, "base_rate": 400, "size": "50-60 sq m"},
            {"type": "Presidential", "count": 2, "base_rate": 800, "size": "80-100 sq m"}
        ]
        
        rooms = []
        room_number = 101
        
        for room_type_config in room_types:
            for i in range(room_type_config["count"]):
                room = {
                    "id": f"ROOM_{room_number:04d}",
                    "hotel_id": hotel_config["id"],
                    "number": str(room_number),
                    "type": room_type_config["type"],
                    "floor": self._get_floor_from_number(room_number),
                    "status": self._get_random_room_status(),
                    "base_rate": room_type_config["base_rate"],
                    "current_rate": self._calculate_current_rate(room_type_config["base_rate"]),
                    "size": room_type_config["size"],
                    "amenities": self._generate_room_amenities(room_type_config["type"]),
                    "max_occupancy": self._get_max_occupancy(room_type_config["type"]),
                    "bed_configuration": self._get_bed_configuration(room_type_config["type"]),
                    "last_cleaned": self._generate_last_cleaned_date(),
                    "maintenance_required": self.random.random() < 0.1,
                    "cleaning_status": self.random.choice(["Clean", "In Progress", "Needs Deep Clean"]),
                    "view_score": round(self.random.uniform(3.0, 5.0), 1),
                    "features": self._generate_room_features(),
                    "accessible": self.random.choice([True, False]),
                    "created_at": datetime.now().isoformat(),
                    "mock_data": True,
                    "mock_namespace": "MOCK_DATA"
                }
                rooms.append(room)
                room_number += 1
        
        return rooms
    
    def _get_floor_from_number(self, room_number: int) -> int:
        """Calculate floor from room number"""
        if room_number < 200:
            return 1
        elif room_number < 300:
            return 2
        elif room_number < 400:
            return 3
        else:
            return 4
    
    def _get_random_room_status(self) -> str:
        """Get realistic room status distribution"""
        statuses = ["AVAILABLE", "OCCUPIED", "MAINTENANCE", "OUT_OF_ORDER", "CLEANING"]
        weights = [0.6, 0.25, 0.05, 0.05, 0.05]
        return self.random.choices(statuses, weights=weights)[0]
    
    def _calculate_current_rate(self, base_rate: float) -> float:
        """Calculate current rate with seasonal adjustments"""
        seasonal_multiplier = self.random.uniform(0.8, 1.3)
        demand_adjustment = self.random.uniform(0.9, 1.2)
        return round(base_rate * seasonal_multiplier * demand_adjustment, 2)
    
    def _generate_room_amenities(self, room_type: str) -> List[str]:
        """Generate room amenities based on type"""
        base_amenities = ["WiFi", "Air Conditioning", "TV", "Safe", "Mini Fridge", "Coffee Maker"]
        
        type_specific = {
            "Standard": ["Mini Fridge", "Coffee Maker", "Work Desk"],
            "Deluxe": ["Mini Bar", "Balcony", "Robe", "Safe"],
            "Suite": ["Living Area", "Kitchenette", "Jacuzzi", "Premium Toiletries"],
            "Presidential": ["Full Kitchen", "Multiple Bedrooms", "Office Space", "Washer/Dryer"]
        }
        
        return base_amenities + type_specific.get(room_type, [])
    
    def _get_max_occupancy(self, room_type: str) -> int:
        """Get maximum occupancy for room type"""
        occupancy_map = {
            "Standard": 2,
            "Deluxe": 3,
            "Suite": 4,
            "Presidential": 6
        }
        return occupancy_map.get(room_type, 2)
    
    def _get_bed_configuration(self, room_type: str) -> str:
        """Get bed configuration"""
        bed_map = {
            "Standard": self.random.choice(["King Bed", "2 Queen Beds", "1 Queen + 1 Twin"]),
            "Deluxe": self.random.choice(["King Bed + Sofa Bed", "2 Queen Beds"]),
            "Suite": self.random.choice(["King Bed + 2 Queen Beds", "1 King + 1 Queen + Sofa"]),
            "Presidential": "2 King Beds + 2 Queen Beds"
        }
        return bed_map.get(room_type, "King Bed")
    
    def _generate_last_cleaned_date(self) -> str:
        """Generate realistic last cleaned date"""
        days_ago = self.random.randint(0, 3)
        cleaned_date = datetime.now() - timedelta(days=days_ago)
        return cleaned_date.isoformat()
    
    def _generate_room_features(self) -> List[str]:
        """Generate room features and extras"""
        all_features = [
            "Ocean View", "City View", "Mountain View", "Balcony", "Fireplace", "Bathtub",
            "Kitchenette", "Working Space", "High Speed WiFi", "Smart TV", "Sound System",
            "In-Room Safe", "Ironing Board", "Hair Dryer", "Coffee Machine", "Mini Fridge",
            "Blackout Curtains", "Heated Floors", "Air Purifier", "USB Charging Stations"
        ]
        
        # Select 3-7 features per room
        num_features = self.random.randint(3, 7)
        return self.random.sample(all_features, num_features)
    
    def _generate_location(self) -> Dict[str, str]:
        """Generate realistic hotel location"""
        cities = [
            {"city": "San Francisco", "state": "CA", "country": "USA"},
            {"city": "New York", "state": "NY", "country": "USA"},
            {"city": "Chicago", "state": "IL", "country": "USA"},
            {"city": "Los Angeles", "state": "CA", "country": "USA"},
            {"city": "Miami", "state": "FL", "country": "USA"},
            {"city": "Seattle", "state": "WA", "country": "USA"},
            {"city": "Boston", "state": "MA", "country": "USA"},
            {"city": "Denver", "state": "CO", "country": "USA"}
        ]
        
        location = self.random.choice(cities)
        
        return {
            "address": f"{self.random.randint(100, 999)} {self.faker.street_name()}",
            "city": location["city"],
            "state": location["state"],
            "country": location["country"],
            "postal_code": f"{self.random.randint(10000, 99999)}",
            "latitude": round(self.random.uniform(25.0, 48.0), 6),
            "longitude": round(self.random.uniform(-125.0, -70.0), 6),
            "timezone": "America/" + location["state"].lower().replace(" ", "_"),
            "country_code": location["country"]
        }
    
    def _generate_facilities(self) -> List[Dict[str, Any]]:
        """Generate hotel facilities"""
        all_facilities = [
            {"id": "FAC_RESTAURANT", "name": "Restaurant", "type": "dining"},
            {"id": "FAC_BAR", "name": "Bar & Lounge", "type": "dining"},
            {"id": "FAC_SPA", "name": "Spa & Wellness", "type": "wellness"},
            {"id": "FAC_GYM", "name": "Fitness Center", "type": "fitness"},
            {"id": "FAC_POOL", "name": "Swimming Pool", "type": "recreation"},
            {"id": "FAC_CONFERENCE", "name": "Conference Rooms", "type": "business"},
            {"id": "FAC_BUSINESS", "name": "Business Center", "type": "business"},
            {"id": "FAC_PARKING", "name": "Parking", "type": "amenity"},
            {"id": "FAC_LAUNDRY", "name": "Laundry Service", "type": "service"},
            {"id": "FAC_CONCIERGE", "name": "Concierge Desk", "type": "service"},
            {"id": "FAC_SHOP", "name": "Gift Shop", "type": "retail"},
            {"id": "FAC_KIDS_CLUB", "name": "Kids Club", "type": "recreation"}
        ]
        
        # Select 5-8 facilities randomly
        selected_count = self.random.randint(5, 8)
        return self.random.sample(all_facilities, selected_count)
    
    async def generate_complete_hotel_data(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate complete hotel dataset"""
        
        # Generate hotel configuration
        hotel_config = await self.generate_hotel_config()
        
        # Generate rooms
        rooms = await self.generate_rooms(hotel_config)
        
        # Generate facilities
        facilities = self._generate_facilities()
        
        # Create hotel data structure
        hotel_data = {
            "hotel": hotel_config,
            "rooms": rooms,
            "facilities": facilities,
            "statistics": self._generate_hotel_statistics(rooms),
            "policies": self._generate_hotel_policies(),
            "contacts": self._generate_hotel_contacts(hotel_config),
            "created_at": datetime.now().isoformat(),
            "generation_metadata": {
                "generator_version": "1.0.0",
                "seed_used": self.random.getstate(),
                "total_rooms": len(rooms),
                "total_facilities": len(facilities)
            }
        }
        
        return hotel_data
    
    def _generate_hotel_statistics(self, rooms: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate hotel statistics"""
        room_types = {}
        status_count = {"available": 0, "occupied": 0, "maintenance": 0}
        
        for room in rooms:
            room_type = room["type"]
            if room_type not in room_types:
                room_types[room_type] = {"count": 0, "base_rate": 0}
            
            room_types[room_type]["count"] += 1
            room_types[room_type]["base_rate"] += room["base_rate"]
            
            status = room["status"]
            if status in status_count:
                status_count[status] += 1
        
        avg_rate = sum(rt["base_rate"] for rt in room_types.values()) / len(room_types) if room_types else 150
        
        return {
            "room_types": room_types,
            "occupancy_rates": status_count,
            "average_daily_rate": avg_rate,
            "total_rooms": len(rooms),
            "maintenance_required_count": status_count.get("maintenance", 0),
            "room_utilization_rate": status_count.get("occupied", 0) / len(rooms) if rooms else 0
        }
    
    def _generate_hotel_policies(self) -> Dict[str, Any]:
        """Generate hotel policies"""
        return {
            "check_in_policy": {
                "check_in_time": "15:00",
                "check_out_time": "11:00",
                "early_check_in": self.random.choice([True, False]),
                "late_check_out": self.random.choice([True, False]),
                "id_requirement": "Photo ID or Passport",
                "payment_policy": self.random.choice(["Pre-authorize", "Pay at Check-in", "Deposit Required"]),
                "cancellation_policy": self.random.choice(["24 Hours", "48 Hours", "72 Hours", "Non-refundable"]),
                "pet_policy": self.random.choice(["No Pets", "Small Dogs", "All Pets", "Pets with Fee"]),
                "smoking_policy": self.random.choice(["No Smoking", "Smoking Rooms", "Designated Smoking"])
            },
            "amenities_policy": {
                "wifi_free": True,
                "parking": self.random.choice(["Free", "Valet", "Self-parking"]),
                "breakfast_included": self.random.choice([True, False, "Available for Fee"]),
                "pool_access": self.random.choice(["Free", "Guests Only", "Available for Fee"]),
                "gym_access": self.random.choice([True, False, "Available for Fee"])
            },
            "technology_policy": {
                "smart_tv": self.random.choice([True, False, "Available for Upgrade"]),
                "room_service": self.random.choice([True, False, "Available for Fee"]),
                "mobile_check_in": self.random.choice([True, False, "Self-service Kiosks"]),
                "digital_key": self.random.choice([True, False, "Smart Lock System"])
            }
        }
    
    def _generate_hotel_contacts(self, hotel_config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate hotel contact information"""
        return {
            "main_contact": {
                "department": "Front Desk",
                "phone": f"+1{self.random.randint(415) 555-1234}",
                "email": f"info@{hotel_config['name'].lower().replace(' ', '')}@hotel.com",
                "address": hotel_config["location"]
            },
            "emergency_contact": {
                "phone": f"+1{self.random.randint(800) 555-0000}",
                "email": f"emergency@{hotel_config['name'].lower().replace(' ', '')}@hotel.com"
            },
            "reservations": {
                "phone": f"+1{self.random.randint(800) 555-1111}",
                "email": f"reservations@{hotel_config['name'].lower().replace(' ', '')}@hotel.com"
            },
            "housekeeping": {
                "phone": f"{self.random.randint(415) 555-2222}",
                "extension": f"50{self.random.randint(10, 99)}",
                "email": f"housekeeping@{hotel_config['name'].lower().replace(' ', '')}@hotel.com"
            }
        }