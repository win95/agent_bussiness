# mock-data-generator/generate_hotel_data.py
"""
Simple hotel data generator for Neo4j
Creates realistic hotel operations data
"""

import asyncio
import json
import uuid
from datetime import datetime, timedelta
from neo4j import GraphDatabase
import os
from dotenv import load_dotenv

class HotelDataGenerator:
    def __init__(self, neo4j_uri, username, password):
        self.driver = GraphDatabase.driver(neo4j_uri, auth=(username, password))
    
    async def generate_hotel_data(self):
        """Generate comprehensive hotel mock data"""
        with self.driver.session() as session:
            # Clear existing mock data
            session.run("MATCH (n) WHERE n.mock_data = true DETACH DELETE n")
            
            # Hotel Configuration
            hotel_id = "hotel-grand-plaza"
            hotel_data = {
                "id": hotel_id,
                "name": "Grand Plaza Hotel",
                "type": "luxury",
                "rating": 4.8,
                "city": "New York",
                "state": "NY",
                "address": "123 Park Avenue",
                "mock_data": True
            }
            
            session.run("""
                CREATE (h:Hotel $hotel_data)
            """, hotel_data=hotel_data)
            
            # Generate Rooms
            room_types = ["standard", "deluxe", "suite", "presidential"]
            rooms_created = 0
            
            for i in range(100):  # 100 rooms
                room_type = room_types[i % len(room_types)]
                room_data = {
                    "id": f"room-{i+1:03d}",
                    "number": f"{i+1:03d}",
                    "type": room_type,
                    "floor": (i // 20) + 1,
                    "status": "available",
                    "price_per_night": 200 + (i % 4) * 100,
                    "hotel_id": hotel_id,
                    "mock_data": True
                }
                
                session.run("""
                    CREATE (r:Room $room_data)
                """, room_data=room_data)
                rooms_created += 1
            
            # Generate Staff
            departments = ["housekeeping", "front_office", "food_beverage", "maintenance"]
            staff_created = 0
            
            for dept in departments:
                for i in range(10):  # 10 staff per department
                    staff_data = {
                        "id": f"staff-{dept}-{i+1:02d}",
                        "name": f"Staff {dept.title()} {i+1}",
                        "department": dept,
                        "position": self._get_position(dept),
                        "status": "available",
                        "hire_date": (datetime.now() - timedelta(days=365*i//10)).isoformat(),
                        "efficiency_score": 7.0 + (i % 3),
                        "mock_data": True
                    }
                    
                    session.run("""
                        CREATE (s:Staff $staff_data)
                    """, staff_data=staff_data)
                    staff_created += 1
            
            # Generate Guests
            guests_created = 0
            for i in range(150):  # 150 guests
                guest_data = {
                    "id": f"guest-{i+1:03d}",
                    "name": f"Guest {i+1}",
                    "email": f"guest{i+1}@example.com",
                    "phone": f"+12345678{i:03d}",
                    "loyalty_tier": ["bronze", "silver", "gold", "platinum"][i % 4],
                    "total_stays": i % 20,
                    "mock_data": True
                }
                
                session.run("""
                    CREATE (g:Guest $guest_data)
                """, guest_data=guest_data)
                guests_created += 1
            
            # Generate Reservations
            reservations_created = 0
            for i in range(80):  # 80 reservations
                check_in = datetime.now() - timedelta(days=i%30)
                check_out = check_in + timedelta(days=(i%7)+1)
                
                reservation_data = {
                    "id": f"reservation-{i+1:03d}",
                    "status": "confirmed" if i % 10 != 0 else "cancelled",
                    "check_in": check_in.isoformat(),
                    "check_out": check_out.isoformat(),
                    "guests_count": (i % 4) + 1,
                    "total_amount": 200 * ((i % 7) + 1),
                    "guest_id": f"guest-{(i%150)+1:03d}",
                    "room_id": f"room-{(i%100)+1:03d}",
                    "hotel_id": hotel_id,
                    "mock_data": True
                }
                
                session.run("""
                    CREATE (r:Reservation $reservation_data)
                """, reservation_data=reservation_data)
                reservations_created += 1
            
            # Generate Agents (AI Assistants)
            agents_created = 0
            agent_types = ["concierge", "housekeeping", "maintenance", "booking"]
            
            for agent_type in agent_types:
                agent_data = {
                    "id": f"agent-{agent_type}-001",
                    "name": f"{agent_type.title()} Assistant",
                    "type": agent_type,
                    "status": "ready",
                    "capabilities": self._get_agent_capabilities(agent_type),
                    "created_at": datetime.now().isoformat(),
                    "mock_data": True
                }
                
                session.run("""
                    CREATE (a:Agent $agent_data)
                """, agent_data=agent_data)
                agents_created += 1
            
            # Create Relationships
            # Hotel to Rooms
            session.run("""
                MATCH (h:Hotel {id: $hotel_id}), (r:Room {hotel_id: $hotel_id})
                CREATE (h)-[:HAS_ROOM]->(r)
            """, hotel_id=hotel_id)
            
            # Hotel to Staff
            session.run("""
                MATCH (h:Hotel {id: $hotel_id}), (s:Staff {mock_data: true})
                CREATE (h)-[:EMPLOYS]->(s)
            """, hotel_id=hotel_id)
            
            # Staff to Departments
            for dept in departments:
                session.run("""
                    MATCH (s:Staff {department: $dept}), (d:Department {name: $dept})
                    CREATE (s)-[:WORKS_IN]->(d)
                """, dept=dept)
            
            # Guest to Reservations
            session.run("""
                MATCH (g:Guest {mock_data: true}), (r:Reservation {mock_data: true})
                WHERE r.guest_id = g.id
                CREATE (g)-[:HAS_RESERVATION]->(r)
            """)
            
            # Room to Reservations
            session.run("""
                MATCH (ro:Room {mock_data: true}), (r:Reservation {mock_data: true})
                WHERE r.room_id = ro.id
                CREATE (ro)-[:BOOKED_FOR]->(r)
            """)
            
            # Hotel to Reservations
            session.run("""
                MATCH (h:Hotel {id: $hotel_id}), (r:Reservation {hotel_id: $hotel_id})
                CREATE (h)-[:MANAGES]->(r)
            """, hotel_id=hotel_id)
            
            return {
                "hotel": 1,
                "rooms": rooms_created,
                "staff": staff_created,
                "guests": guests_created,
                "reservations": reservations_created,
                "agents": agents_created
            }
    
    def _get_position(self, department):
        positions = {
            "housekeeping": ["Housekeeper", "Supervisor", "Manager"],
            "front_office": ["Receptionist", "Concierge", "Manager"],
            "food_beverage": ["Waiter", "Bartender", "Chef", "Manager"],
            "maintenance": ["Technician", "Supervisor", "Manager"]
        }
        return positions[department][hash(department) % len(positions[department])]
    
    def _get_agent_capabilities(self, agent_type):
        capabilities = {
            "concierge": ["guest_services", "local_info", "booking"],
            "housekeeping": ["room_status", "cleaning_schedules", "maintenance_requests"],
            "maintenance": ["equipment_monitoring", "repair_tracking", "preventive_maintenance"],
            "booking": ["reservation_management", "availability_checking", "pricing"]
        }
        return capabilities.get(agent_type, ["general_assistance"])

async def main():
    load_dotenv('../.env')
    
    # Connect to Neo4j
    neo4j_uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    username = os.getenv('NEO4J_USERNAME', 'neo4j')
    password = os.getenv('NEO4J_PASSWORD', 'your_strong_password')
    
    generator = HotelDataGenerator(neo4j_uri, username, password)
    
    print("🏨 Generating comprehensive hotel mock data...")
    results = await generator.generate_hotel_data()
    
    print("✅ Mock data generation completed!")
    print(f"📊 Generated:")
    for entity, count in results.items():
        print(f"  - {entity.title()}: {count}")
    
    generator.driver.close()

if __name__ == "__main__":
    asyncio.run(main())