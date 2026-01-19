# mock-data-generator/generators/base_generator.py
"""
Base data generator class for Hotel AI mock data generator
Provides common functionality for all specific generators
"""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import random
from dataclasses import dataclass

@dataclass
class GenerationConfig:
    """Configuration for data generation"""
    hotel_count: int = 1
    room_count: int = 50
    guest_count: int = 80
    staff_count: int = 25
    reservation_count: int = 60
    mobile_accounts: bool = True
    history_months: int = 24
    seed: Optional[int] = None

@dataclass
class Neo4jConfig:
    """Neo4j connection configuration"""
    uri: str = "bolt://localhost:7687"
    username: str = "neo4j"
    password: str = "hotel_mock_password"
    database: str = "neo4j"
    max_connection_lifetime: int = 3600
    max_connection_pool_size: int = 100

class BaseDataGenerator:
    """Base class for all data generators"""
    
    def __init__(self, neo4j_config: Neo4jConfig, seed: Optional[int] = None):
        self.neo4j_config = neo4j_config
        self.random = random.Random(seed or 42)
        self.faker = self._get_faker()
    
    def _get_faker(self):
        """Get faker instance for realistic data"""
        try:
            from faker import Faker
            return Faker('en_US')
        except ImportError:
            # Fallback simple faker
            class SimpleFaker:
                def name(self):
                    first_names = ["John", "Jane", "Mike", "Sarah", "David", "Emma", "Carlos", "Lisa"]
                    last_names = ["Smith", "Johnson", "Brown", "Davis", "Miller", "Wilson", "Garcia", "Martinez"]
                    return f"{self.random.choice(first_names)} {self.random.choice(last_names)}"
                
                def email(self):
                    domains = ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com"]
                    return f"user{self.random.randint(1000, 9999)}@{self.random.choice(domains)}"
                
                def phone(self):
                    return f"+1{self.random.randint(200, 999)}{self.random.randint(100, 999)}{self.random.randint(1000, 9999)}"
            
            return SimpleFaker()
    
    async def connect_to_neo4j(self):
        """Establish Neo4j connection"""
        try:
            from neo4j import GraphDatabase
            self.driver = GraphDatabase.driver(
                self.neo4j_config.uri,
                auth=(self.neo4j_config.username, self.neo4j_config.password),
                max_connection_lifetime=self.neo4j_config.max_connection_lifetime,
                max_connection_pool_size=self.neo4j_config.max_connection_pool_size
            )
            self.session = self.driver.session(database=self.neo4j_config.database)
            return True
        except Exception as e:
            print(f"Failed to connect to Neo4j: {e}")
            return False
    
    async def validate_schema(self) -> Dict[str, Any]:
        """Validate Neo4j schema compatibility"""
        validation_result = {
            "connection": False,
            "constraints": {},
            "indexes": {},
            "node_types": [],
            "relationship_types": []
        }
        
        if await self.connect_to_neo4j():
            validation_result["connection"] = True
            
            # Check existing constraints
            constraint_query = "SHOW CONSTRAINTS"
            try:
                result = await self.session.run(constraint_query)
                validation_result["constraints"] = [record for record in result]
            except Exception as e:
                validation_result["constraints"] = {"error": str(e)}
            
            # Check existing indexes
            index_query = "SHOW INDEXES"
            try:
                result = await self.session.run(index_query)
                validation_result["indexes"] = [record for record in result]
            except Exception as e:
                validation_result["indexes"] = {"error": str(e)}
        
        return validation_result
    
    async def close_connection(self):
        """Close Neo4j connection"""
        if hasattr(self, 'session') and self.session:
            await self.session.close()
        if hasattr(self, 'driver') and self.driver:
            await self.driver.close()
    
    def _generate_age_group(self) -> str:
        """Generate realistic age group"""
        age_groups = [
            ("18-25", 0.25),
            ("26-35", 0.35),
            ("36-45", 0.25),
            ("46-60", 0.15)
        ]
        groups, weights = zip(*[list(zip(*age_groups))])
        return self.random.choices(groups, weights=weights)[0]
    
    def _estimate_age_from_group(self, age_group: str) -> int:
        """Estimate age from age group"""
        age_map = {
            "18-25": self.random.randint(18, 25),
            "26-35": self.random.randint(26, 35),
            "36-45": self.random.randint(36, 45),
            "46-60": self.random.randint(46, 60)
        }
        return age_map.get(age_group, 35)
    
    def _get_purpose_of_travel(self, age_group: str) -> str:
        """Get purpose of travel based on age"""
        purpose_map = {
            "18-25": "Leisure",
            "26-35": "Business",
            "36-45": "Business",
            "46-60": "Leisure/Retirement"
        }
        return purpose_map.get(age_group, "Business")
    
    def _get_travel_frequency(self, age_group: str) -> str:
        """Get travel frequency based on age"""
        frequency_map = {
            "18-25": self.random.choice(["Occasional", "Weekly", "Monthly"]),
            "26-35": "Weekly",
            "36-45": "Weekly",
            "46-60": "Monthly"
        }
        return frequency_map.get(age_group, "Weekly")
    
    def _get_group_type(self, age_group: str) -> str:
        """Get group type based on age"""
        group_map = {
            "18-25": self.random.choice(["Individual", "Couple", "Family"]),
            "26-35": "Individual",
            "36-45": "Individual",
            "46-60": self.random.choice(["Couple", "Family"])
        }
        return group_map.get(age_group, "Individual")
    
    def _get_income_bracket(self, age_group: str) -> str:
        """Get income bracket based on age"""
        income_map = {
            "18-25": self.random.choice(["Low", "Medium"]),
            "26-35": "Medium",
            "36-45": "High",
            "46-60": self.random.choice(["Medium", "High"])
        }
        return income_map.get(age_group, "Medium")
    
    def _get_birth_date(self) -> str:
        """Generate realistic birth date"""
        age = self.random.randint(20, 65)
        birth_year = datetime.now().year - age
        birth_month = self.random.randint(1, 12)
        birth_day = self.random.randint(1, 28)
        return datetime(birth_year, birth_month, birth_day).isoformat()
    
    def _generate_booking_date(self, index: int) -> str:
        """Generate booking date within historical range"""
        days_ago = self.random.randint(0, 365 * 2)  # Last 2 years
        booking_date = datetime.now() - timedelta(days=days_ago)
        return booking_date.isoformat()
    
    def _generate_checkin_date(self, booking_index: int) -> str:
        """Generate check-in date after booking"""
        days_after_booking = self.random.randint(1, 60)  # 1-60 days after booking
        booking_date = datetime.fromisoformat(self._generate_booking_date(booking_index))
        checkin_date = booking_date + timedelta(days=days_after_booking)
        return checkin_date.isoformat()
    
    def _generate_checkout_date(self, checkin_index: int) -> str:
        """Generate check-out date after check-in"""
        checkin_date = datetime.fromisoformat(self._generate_checkin_date(checkin_index))
        stay_duration = self.random.randint(1, 14)  # 1-14 days stay
        checkout_date = checkin_date + timedelta(days=stay_duration)
        return checkout_date.isoformat()
    
    def _generate_session_date(self, day_index: int) -> datetime:
        """Generate session date for mobile app"""
        days_ago = self.random.randint(0, 29)  # Within last 30 days
        return datetime.now() - timedelta(days=days_ago)
    
    def _generate_activity_time(self, session_date: datetime, activity_index: int) -> str:
        """Generate activity time within session"""
        hours_offset = self.random.uniform(0, 8)  # Within 8 hours
        activity_time = session_date + timedelta(hours=hours_offset)
        return activity_time.isoformat()
    
    def _generate_booking_channel(self) -> str:
        """Generate realistic booking channel"""
        channels = ["Website", "Mobile App", "Travel Agent", "Direct Call", "Email", "Social Media"]
        weights = [0.4, 0.35, 0.1, 0.05, 0.05, 0.05]
        return self.random.choices(channels, weights=weights)[0]
    
    def _generate_cancellation_info(self) -> Optional[Dict[str, Any]]:
        """Generate cancellation information"""
        if self.random.random() < 0.15:  # 15% cancellation rate
            return {
                "cancelled": True,
                "cancellation_date": self._generate_booking_date(0),
                "reason": self.random.choice([
                    "Change of plans",
                    "Emergency",
                    "Found better price",
                    "Schedule conflict"
                ]),
                "refund_percentage": self.random.uniform(0.5, 1.0)
            }
        return None
    
    def _generate_member_since_date(self) -> str:
        """Generate loyalty member since date"""
        months_ago = self.random.randint(6, 60)  # 6 months to 5 years
        member_date = datetime.now() - timedelta(days=months_ago * 30)
        return member_date.isoformat()
    
    def _generate_password_hash(self) -> str:
        """Generate mock password hash"""
        import hashlib
        password = "MockPassword123!"
        return hashlib.sha256(password.encode()).hexdigest()
    
    def _generate_username(self, first_name: str, last_name: str, user_id: str = None) -> str:
        """Generate realistic username"""
        if user_id:
            # Use part of user ID
            return f"{first_name.lower()}{last_name.lower()}{user_id[-3:]}"
        else:
            # Combine names
            username = f"{first_name.lower()}{last_name.lower()}"
            return username[:12]  # Limit length
    
    def _generate_staff_username(self, first_name: str, staff_id: str) -> str:
        """Generate staff username"""
        return f"{first_name.lower()}{staff_id[-2:]}"
    
    def _generate_staff_login_time(self, session_date: datetime) -> str:
        """Generate staff login time (work hours)"""
        hour = self.random.randint(6, 9)  # 6 AM to 9 AM
        login_time = session_date.replace(hour=hour, minute=self.random.randint(0, 59))
        return login_time
    
    def _generate_staff_logout_time(self, session_date: datetime, session_num: int) -> str:
        """Generate staff logout time"""
        work_hours = self.random.randint(6, 10)  # 6-10 hour workday
        logout_time = session_date + timedelta(hours=work_hours)
        return logout_time
    
    def _generate_device_registrations(self, user_id: str) -> List[Dict[str, Any]]:
        """Generate device registrations"""
        devices = ["iPhone 13", "iPhone 14", "Samsung Galaxy S21", "Google Pixel 6", "iPad Pro", "Surface Pro", "MacBook Pro"]
        
        num_devices = self.random.randint(1, 3)
        device_list = []
        
        for i in range(num_devices):
            device = self.random.choice(devices)
            registration = {
                "device_id": f"DEV_{uuid.uuid4().hex[:8]}",
                "user_id": user_id,
                "device_type": self.random.choice(["iOS", "Android", "Tablet", "Laptop", "Desktop"]),
                "device_name": device,
                "device_os": self._generate_device_os(device),
                "app_version": f"{self.random.randint(2, 3)}.{self.random.randint(0, 9)}.{self.random.randint(0, 9)}",
                "registration_date": self._generate_session_date(i).isoformat(),
                "last_active": self._generate_session_date(i).isoformat(),
                "push_token": f"push_token_{uuid.uuid4().hex[:16]}",
                "biometric_enabled": self.random.random() < 0.3
            }
            device_list.append(registration)
        
        return device_list
    
    def _generate_device_os(self, device_name: str) -> str:
        """Generate device OS based on device name"""
        if "iPhone" in device_name or "iPad" in device_name:
            return f"iOS {self.random.randint(14, 17)}.{self.random.randint(0, 5)}"
        elif "Samsung" in device_name or "Galaxy" in device_name:
            return f"Android {self.random.randint(10, 13)}"
        elif "Surface" in device_name or "Windows" in device_name:
            return f"Windows {self.random.randint(10, 11)}"
        else:
            return f"macOS {self.random.randint(10, 14)}"
    
    def _generate_notification_settings(self) -> Dict[str, Any]:
        """Generate notification preferences"""
        return {
            "push_enabled": self.random.random() < 0.8,
            "email_enabled": self.random.random() < 0.9,
            "sms_enabled": self.random.random() < 0.3,
            "quiet_hours": self._generate_quiet_hours(),
            "vibration": self.random.random() < 0.7,
            "sound": self.random.random() < 0.6
        }
    
    def _generate_privacy_settings(self) -> Dict[str, Any]:
        """Generate privacy preferences"""
        return {
            "data_sharing": self.random.choice(["Limited", "Standard", "Enhanced"]),
            "marketing_communications": self.random.random() < 0.4,
            "location_sharing": self.random.random() < 0.3,
            "analytics_sharing": self.random.random() < 0.6,
            "cookie_consent": True,
            "gdpr_compliant": True
        }
    
    def _generate_quiet_hours(self) -> Dict[str, Any]:
        """Generate quiet hours for notifications"""
        start_hour = self.random.randint(22, 23)
        end_hour = self.random.randint(6, 8)
        
        return {
            "enabled": self.random.random() < 0.7,
            "start_hour": start_hour,
            "end_hour": end_hour,
            "days": self.random.sample(["Weekdays", "Weekends"], k=self.random.randint(1, 2))
        }
    
    def _generate_staff_permissions(self, department_id: str) -> List[str]:
        """Generate staff permissions based on department"""
        permission_map = {
            "HOUSEKEEPING": ["room_access", "maintenance_requests", "housekeeping_schedule", "quality_control"],
            "F_AND_B": ["order_management", "payment_processing", "inventory_access", "customer_service"],
            "FRONT_OFFICE": ["guest_management", "check_in_out", "reservations", "payment_processing"],
            "MANAGEMENT": ["staff_management", "analytics_access", "financial_reports", "configuration", "emergency_override"]
        }
        
        return permission_map.get(department_id.upper(), ["basic_access"])
    
    def _generate_schedule_permissions(self, department_id: str) -> Dict[str, Any]:
        """Generate schedule permissions based on department"""
        permission_map = {
            "HOUSEKEEPING": {"view_own": True, "view_team": True, "modify_own": True, "modify_team": False},
            "F_AND_B": {"view_own": True, "view_team": True, "modify_own": True, "modify_team": False},
            "FRONT_OFFICE": {"view_own": True, "view_team": True, "modify_own": False, "modify_team": False},
            "MANAGEMENT": {"view_all": True, "modify_all": True}
        }
        
        return permission_map.get(department_id.upper(), {"view_own": True, "modify_own": True})
    
    def _generate_room_service_hours(self) -> Dict[str, Any]:
        """Generate room service availability hours"""
        return {
            "breakfast": self.random.choice(["6:00-10:00", "6:30-10:30", "7:00-11:00"]),
            "lunch": self.random.choice(["11:30-14:30", "12:00-15:00", "12:30-16:00"]),
            "dinner": self.random.choice(["17:00-21:00", "18:00-22:00", "19:00-23:00"]),
            "late_night": self.random.choice(["21:00-23:59", "22:00-24:00"]),
            "special_requirements": self._generate_special_requirements()
        }
    
    def _generate_special_requirements(self) -> List[str]:
        """Generate special dietary requirements"""
        requirements = ["Vegetarian", "Vegan", "Gluten-free", "Halal", "Kosher", "Dairy-free", "Nut Allergy"]
        num_requirements = self.random.randint(0, 2)
        return self.random.sample(requirements, num_requirements) if num_requirements > 0 else []
    
    def _generate_dietary_restrictions(self) -> List[str]:
        """Generate dietary restrictions for guest preferences"""
        restrictions = ["Vegetarian", "Vegan", "Gluten-free", "Halal", "Kosher", "Dairy-free", "Nut Allergy"]
        num_restrictions = self.random.randint(0, 3)
        return self.random.sample(restrictions, num_restrictions) if num_restrictions > 0 else []
    
    def _generate_wine_preference(self) -> str:
        """Generate wine preference"""
        preferences = ["Red", "White", "Both", "None", "Sparkling", "Rosé", "Champagne"]
        weights = [0.3, 0.25, 0.2, 0.1, 0.05, 0.05, 0.03, 0.02]
        return self.random.choices(preferences, weights=weights)[0]
    
    def _generate_special_occasions(self) -> List[str]:
        """Generate special occasions for preferences"""
        occasions = [
            "Anniversary", "Birthday", "Honeymoon", "Business Trip", "Vacation", 
            "Family Reunion", "Conference", "Celebration"
        ]
        num_occasions = self.random.randint(0, 3)
        return self.random.sample(occasions, num_occasions) if num_occasions > 0 else []
    
    def _generate_occupation(self) -> str:
        """Generate occupation"""
        occupations = [
            "Software Engineer", "Doctor", "Teacher", "Sales Manager", "Artist", "Chef", "Lawyer",
            "Consultant", "Architect", "Marketing Manager", "Financial Analyst", "Writer",
            "Photographer", "Entrepreneur", "Professor", "Nurse", "Accountant", "Pilot"
        ]
        return self.random.choice(occupations)
    
    def _generate_loyalty_benefits(self, tier: str) -> List[str]:
        """Generate loyalty benefits based on tier"""
        benefit_tiers = {
            "None": [],
            "Silver": ["10% discount", "Early check-in", "Room upgrade when available"],
            "Gold": ["15% discount", "Late check-out", "Free breakfast", "Lounge access"],
            "Platinum": ["20% discount", "Suite upgrade", "Concierge service", "Free spa", "Priority support"],
            "Diamond": ["25% discount", "Presidential suite", "Personal butler", "24/7 support", "Exclusive events"]
        }
        
        return benefit_tiers.get(tier, [])
    
    def _get_tier_discount(self, tier: str) -> float:
        """Get discount percentage based on tier"""
        discount_map = {
            "None": 0.0,
            "Silver": 0.10,
            "Gold": 0.15,
            "Platinum": 0.20,
            "Diamond": 0.25
        }
        return discount_map.get(tier, 0.0)
    
    def _generate_address(self) -> Dict[str, str]:
        """Generate realistic address"""
        street_types = ["Street", "Avenue", "Boulevard", "Lane", "Road", "Court", "Place"]
        return {
            "street_address": f"{self.random.randint(100, 9999)} {self.random.choice(street_types)} {self.faker.street_name()}",
            "city": self.faker.city(),
            "state": self.faker.state(),
            "postal_code": self.faker.zipcode(),
            "country": self.faker.country()
        }
    
    def _generate_recent_date(self) -> str:
        """Generate recent date"""
        days_ago = self.random.randint(0, 30)
        return (datetime.now() - timedelta(days=days_ago)).isoformat()