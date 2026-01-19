# app/core/seed_data.py
"""
Seed data generation for testing the hotel AI system
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
import logging

from app.core.neo4j_db import neo4j_manager
from app.core.relationships import relationship_manager
from app.core.security import get_password_hash

logger = logging.getLogger(__name__)


class SeedDataGenerator:
    """Generates seed data for testing"""
    
    def __init__(self):
        self.room_types = ["single", "double", "suite", "deluxe", "presidential"]
        self.room_statuses = ["available", "occupied", "cleaning", "maintenance"]
        self.reservation_statuses = ["pending", "confirmed", "checked_in", "checked_out", "cancelled"]
        self.review_ratings = ["1", "2", "3", "4", "5"]
        
        # Sample names and data
        self.first_names = ["John", "Jane", "Michael", "Sarah", "David", "Emma", "Robert", "Lisa", "James", "Mary"]
        self.last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez"]
        self.room_amenities = ["TV", "WiFi", "Air Conditioning", "Mini Bar", "Safe", "Balcony", "Ocean View", "City View"]
    
    def generate_hotel_user(self, user_id: str, email: str, password: str = "password123") -> Dict[str, Any]:
        """Generate a hotel user"""
        return {
            "id": user_id,
            "email": email,
            "password": get_password_hash(password),
            "full_name": f"{random.choice(self.first_names)} {random.choice(self.last_names)}",
            "phone": f"+1{random.randint(2000000000, 9999999999)}",
            "permissions": ["guest"],
            "is_active": True,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "deleted": False
        }
    
    def generate_room(self, room_id: str, room_number: str) -> Dict[str, Any]:
        """Generate a room"""
        room_type = random.choice(self.room_types)
        floor = random.randint(1, 10)
        
        # Base price per night by room type
        base_prices = {
            "single": 80,
            "double": 120,
            "suite": 200,
            "deluxe": 300,
            "presidential": 500
        }
        
        price = base_prices[room_type] + random.randint(-20, 50)
        capacity = {"single": 1, "double": 2, "suite": 4, "deluxe": 3, "presidential": 6}[room_type]
        
        # Random amenities
        amenities = random.sample(self.room_amenities, random.randint(2, 5))
        
        return {
            "id": room_id,
            "room_number": room_number,
            "room_type": room_type,
            "floor": floor,
            "capacity": capacity,
            "price_per_night": price,
            "status": random.choice(["available", "occupied", "cleaning"]),  # Exclude maintenance for test data
            "amenities": amenities,
            "description": f"Beautiful {room_type} room on floor {floor} with {', '.join(amenities)}",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "deleted": False
        }
    
    def generate_reservation(self, reservation_id: str, user_id: str, room_id: str) -> Dict[str, Any]:
        """Generate a reservation"""
        # Random dates within next 30 days
        checkin_date = datetime.utcnow() + timedelta(days=random.randint(1, 30))
        checkout_date = checkin_date + timedelta(days=random.randint(1, 7))
        
        # Random number of guests
        num_guests = random.randint(1, 4)
        
        return {
            "id": reservation_id,
            "guest_name": f"{random.choice(self.first_names)} {random.choice(self.last_names)}",
            "guest_email": f"guest{reservation_id}@example.com",
            "guest_phone": f"+1{random.randint(2000000000, 9999999999)}",
            "room_type": random.choice(self.room_types),
            "checkin_date": checkin_date.isoformat(),
            "checkout_date": checkout_date.isoformat(),
            "number_of_guests": num_guests,
            "total_amount": random.uniform(100, 1000),
            "status": random.choice(self.reservation_statuses),
            "special_requests": random.choice(["", "Late checkout", "Extra towels", "High floor", "Quiet room"]),
            "room_number": None,  # Will be set when checking in
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "checked_in_at": None,
            "checked_out_at": None,
            "deleted": False
        }
    
    def generate_review(self, review_id: str, reservation_id: str, user_id: str) -> Dict[str, Any]:
        """Generate a review"""
        rating = random.choice(self.review_ratings)
        
        return {
            "id": review_id,
            "reservation_id": reservation_id,
            "guest_name": f"{random.choice(self.first_names)} {random.choice(self.last_names)}",
            "rating": rating,
            "title": f"{'Great' if rating in ['4', '5'] else 'Okay' if rating == '3' else 'Poor'} Experience",
            "comment": self._generate_review_comment(rating),
            "staff_rating": random.choice(self.review_ratings),
            "cleanliness_rating": random.choice(self.review_ratings),
            "facilities_rating": random.choice(self.review_ratings),
            "location_rating": random.choice(self.review_ratings),
            "value_rating": random.choice(self.review_ratings),
            "is_verified": random.choice([True, False]),
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "response_from_hotel": None,
            "response_date": None,
            "deleted": False
        }
    
    def _generate_review_comment(self, rating: str) -> str:
        """Generate review comment based on rating"""
        comments = {
            "5": [
                "Absolutely fantastic stay! The room was perfect and the staff was incredibly helpful.",
                "Exceeded all expectations! Clean, comfortable, and beautifully decorated.",
                "Wonderful experience from start to finish. Will definitely return!",
                "Outstanding service and amenities. The room was spacious and well-maintained."
            ],
            "4": [
                "Great stay overall. Minor issues with WiFi but everything else was excellent.",
                "Very good experience. Room was clean and comfortable, staff was professional.",
                "Enjoyed our stay. The location is perfect and amenities were good.",
                "Nice hotel with good service. Would recommend to others."
            ],
            "3": [
                "Average experience. Room was clean but nothing special.",
                "Decent stay for the price. Some improvements needed in service.",
                "It was okay. Room was basic but functional.",
                "Fair experience. Good location but room needs updating."
            ],
            "2": [
                "Below average. Room was not as clean as expected.",
                "Disappointing stay. Service was slow and room was small.",
                "Had some issues during our stay. Communication could be better.",
                "Not worth the price. Room maintenance needed."
            ],
            "1": [
                "Terrible experience. Room was dirty and service was poor.",
                "Very disappointed. Nothing went right during our stay.",
                "Worst hotel experience. Would not recommend.",
                "Complete waste of money. Avoid this hotel."
            ]
        }
        
        return random.choice(comments.get(rating, ["Average experience."]))


class SeedDataManager:
    """Manages seed data operations"""
    
    def __init__(self):
        self.generator = SeedDataGenerator()
    
    async def clear_all_data(self):
        """Clear all existing data"""
        logger.info("Clearing all existing data...")
        
        queries = [
            "MATCH (n) DETACH DELETE n",
        ]
        
        try:
            session = neo4j_manager.get_session()
            for query in queries:
                await session.run(query)
            await session.close()
            logger.info("All data cleared")
        except Exception as e:
            logger.error(f"Failed to clear data: {e}")
            raise
    
    async def create_seed_users(self, count: int = 10) -> List[str]:
        """Create seed users"""
        logger.info(f"Creating {count} seed users...")
        
        user_ids = []
        try:
            session = neo4j_manager.get_session()
            
            for i in range(count):
                user_id = f"user_{i+1:03d}"
                email = f"user{i+1:03d}@example.com"
                user_data = self.generator.generate_hotel_user(user_id, email)
                
                query = """
                    CREATE (u:HotelUser $user_data)
                    RETURN u.id as id
                """
                
                result = await session.run(query, {"user_data": user_data})
                record = await result.single()
                
                if record:
                    user_ids.append(user_id)
            
            await session.close()
            logger.info(f"Created {len(user_ids)} users")
            return user_ids
            
        except Exception as e:
            logger.error(f"Failed to create seed users: {e}")
            return []
    
    async def create_seed_rooms(self, count: int = 50) -> List[str]:
        """Create seed rooms"""
        logger.info(f"Creating {count} seed rooms...")
        
        room_ids = []
        try:
            session = neo4j_manager.get_session()
            
            for i in range(count):
                room_id = f"room_{i+1:03d}"
                room_number = f"{random.randint(1, 10)}{i+1:02d}"
                room_data = self.generator.generate_room(room_id, room_number)
                
                query = """
                    CREATE (r:Room $room_data)
                    RETURN r.id as id
                """
                
                result = await session.run(query, {"room_data": room_data})
                record = await result.single()
                
                if record:
                    room_ids.append(room_id)
            
            await session.close()
            logger.info(f"Created {len(room_ids)} rooms")
            return room_ids
            
        except Exception as e:
            logger.error(f"Failed to create seed rooms: {e}")
            return []
    
    async def create_seed_reservations(self, user_ids: List[str], room_ids: List[str], count: int = 30) -> List[str]:
        """Create seed reservations"""
        logger.info(f"Creating {count} seed reservations...")
        
        reservation_ids = []
        try:
            session = neo4j_manager.get_session()
            
            for i in range(count):
                reservation_id = f"reservation_{i+1:03d}"
                user_id = random.choice(user_ids)
                room_id = random.choice(room_ids)
                reservation_data = self.generator.generate_reservation(reservation_id, user_id, room_id)
                
                query = """
                    CREATE (r:Reservation $reservation_data)
                    RETURN r.id as id
                """
                
                result = await session.run(query, {"reservation_data": reservation_data})
                record = await result.single()
                
                if record:
                    reservation_ids.append(reservation_id)
                    
                    # Create relationships
                    await relationship_manager.create_user_reservation_relationship(user_id, reservation_id)
                    await relationship_manager.create_reservation_room_relationship(reservation_id, room_id)
            
            await session.close()
            logger.info(f"Created {len(reservation_ids)} reservations")
            return reservation_ids
            
        except Exception as e:
            logger.error(f"Failed to create seed reservations: {e}")
            return []
    
    async def create_seed_reviews(self, user_ids: List[str], reservation_ids: List[str], count: int = 20) -> List[str]:
        """Create seed reviews"""
        logger.info(f"Creating {count} seed reviews...")
        
        review_ids = []
        try:
            session = neo4j_manager.get_session()
            
            for i in range(count):
                review_id = f"review_{i+1:03d}"
                user_id = random.choice(user_ids)
                reservation_id = random.choice(reservation_ids)
                review_data = self.generator.generate_review(review_id, reservation_id, user_id)
                
                query = """
                    CREATE (r:Review $review_data)
                    RETURN r.id as id
                """
                
                result = await session.run(query, {"review_data": review_data})
                record = await result.single()
                
                if record:
                    review_ids.append(review_id)
                    
                    # Create relationships
                    await relationship_manager.create_reservation_review_relationship(reservation_id, review_id)
                    await relationship_manager.create_user_review_relationship(user_id, review_id)
            
            await session.close()
            logger.info(f"Created {len(review_ids)} reviews")
            return review_ids
            
        except Exception as e:
            logger.error(f"Failed to create seed reviews: {e}")
            return []
    
    async def create_admin_user(self):
        """Create admin user for testing"""
        logger.info("Creating admin user...")
        
        try:
            session = neo4j_manager.get_session()
            
            admin_data = {
                "id": "admin_001",
                "email": "admin@hotelai.com",
                "password": get_password_hash("admin123"),
                "full_name": "Hotel AI Admin",
                "phone": "+1234567890",
                "permissions": ["admin", "staff", "guest"],
                "is_active": True,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat(),
                "deleted": False
            }
            
            query = """
                CREATE (u:HotelUser $user_data)
                RETURN u.id as id
            """
            
            result = await session.run(query, {"user_data": admin_data})
            record = await result.single()
            
            await session.close()
            
            if record:
                logger.info("Admin user created successfully")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to create admin user: {e}")
            return False
    
    async def create_all_seed_data(self, clear_existing: bool = False):
        """Create all seed data"""
        try:
            if clear_existing:
                await self.clear_all_data()
            
            # Create admin user first
            await self.create_admin_user()
            
            # Create seed data
            user_ids = await self.create_seed_users(10)
            room_ids = await self.create_seed_rooms(50)
            reservation_ids = await self.create_seed_reservations(user_ids, room_ids, 30)
            await self.create_seed_reviews(user_ids, reservation_ids, 20)
            
            logger.info("All seed data created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create seed data: {e}")
            return False


# Global seed data manager instance
seed_data_manager = SeedDataManager()