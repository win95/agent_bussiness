# hotel-ai-app/app/core/graphiti_data_loader.py
"""
Data loader for Graphiti knowledge graph.
Handles importing existing hotel data into the knowledge graph.
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

class GraphitiDataLoader:
    """Loads hotel data into Graphiti knowledge graph"""
    
    def __init__(self, graphiti_manager):
        self.graphiti_manager = graphiti_manager
        self.loaded_entities = []
        self.loaded_relationships = []
    
    async def load_from_csv(self, csv_file_path: str, entity_type: str) -> Dict[str, Any]:
        """Load data from CSV file into Graphiti"""
        try:
            import pandas as pd
            
            # Read CSV file
            df = pd.read_csv(csv_file_path)
            
            # Convert to list of dictionaries
            data = df.to_dict('records')
            
            # Load based on entity type
            if entity_type.lower() == "guest":
                return await self.load_guests(data)
            elif entity_type.lower() == "booking":
                return await self.load_bookings(data)
            elif entity_type.lower() == "room":
                return await self.load_rooms(data)
            elif entity_type.lower() == "staff":
                return await self.load_staff(data)
            elif entity_type.lower() == "service":
                return await self.load_services(data)
            else:
                raise ValueError(f"Unsupported entity type: {entity_type}")
                
        except Exception as e:
            logger.error(f"Failed to load CSV {csv_file_path}: {e}")
            return {"error": str(e)}
    
    async def load_guests(self, guests_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Load guest data into Graphiti"""
        try:
            loaded_count = 0
            
            for guest_data in guests_data:
                # Create guest node
                guest_id = f"guest_{guest_data.get('id', len(self.loaded_entities))}"
                
                # Prepare guest properties
                properties = {
                    "guest_id": guest_data.get("id"),
                    "name": guest_data.get("name", ""),
                    "email": guest_data.get("email", ""),
                    "phone": guest_data.get("phone", ""),
                    "loyalty_status": guest_data.get("loyalty_status", "standard"),
                    "total_stays": guest_data.get("total_stays", 0),
                    "room_preference": guest_data.get("room_preference", "").split(",") if guest_data.get("room_preference") else [],
                    "special_requests": guest_data.get("special_requests", "").split(",") if guest_data.get("special_requests") else [],
                    "created_at": datetime.utcnow().isoformat()
                }
                
                # Add to Graphiti
                await self.graphiti_manager.add_node(
                    name=properties["name"],
                    summary=f"Guest {properties['name']} with email {properties['email']}",
                    labels=["Guest", "Person"],
                    uuid=guest_id,
                    properties=properties
                )
                
                self.loaded_entities.append({
                    "uuid": guest_id,
                    "type": "Guest",
                    "data": properties
                })
                loaded_count += 1
            
            logger.info(f"Loaded {loaded_count} guests into Graphiti")
            return {
                "loaded_count": loaded_count,
                "entity_type": "Guest",
                "total_entities": len(self.loaded_entities)
            }
            
        except Exception as e:
            logger.error(f"Failed to load guests: {e}")
            return {"error": str(e)}
    
    async def load_bookings(self, bookings_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Load booking data into Graphiti"""
        try:
            loaded_count = 0
            
            for booking_data in bookings_data:
                booking_id = f"booking_{booking_data.get('id', len(self.loaded_entities))}"
                
                # Prepare booking properties
                properties = {
                    "booking_id": booking_data.get("id"),
                    "guest_id": booking_data.get("guest_id", ""),
                    "room_id": booking_data.get("room_id", ""),
                    "status": booking_data.get("status", "pending"),
                    "total_amount": float(booking_data.get("total_amount", 0.0)),
                    "check_in_date": booking_data.get("check_in_date"),
                    "check_out_date": booking_data.get("check_out_date"),
                    "special_requests": booking_data.get("special_requests", "").split(",") if booking_data.get("special_requests") else [],
                    "created_at": datetime.utcnow().isoformat()
                }
                
                # Add booking node
                await self.graphiti_manager.add_node(
                    name=f"Booking {properties['booking_id']}",
                    summary=f"Booking {properties['booking_id']} for guest {properties['guest_id']}",
                    labels=["Booking", "Reservation"],
                    uuid=booking_id,
                    properties=properties
                )
                
                self.loaded_entities.append({
                    "uuid": booking_id,
                    "type": "Booking",
                    "data": properties
                })
                loaded_count += 1
            
            logger.info(f"Loaded {loaded_count} bookings into Graphiti")
            return {
                "loaded_count": loaded_count,
                "entity_type": "Booking",
                "total_entities": len(self.loaded_entities)
            }
            
        except Exception as e:
            logger.error(f"Failed to load bookings: {e}")
            return {"error": str(e)}
    
    async def load_rooms(self, rooms_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Load room data into Graphiti"""
        try:
            loaded_count = 0
            
            for room_data in rooms_data:
                room_id = f"room_{room_data.get('id', len(self.loaded_entities))}"
                
                # Prepare room properties
                properties = {
                    "room_number": room_data.get("room_number", ""),
                    "room_type": room_data.get("room_type", "standard"),
                    "floor": int(room_data.get("floor", 1)),
                    "capacity": int(room_data.get("capacity", 2)),
                    "amenities": room_data.get("amenities", "").split(",") if room_data.get("amenities") else [],
                    "rate_per_night": float(room_data.get("rate_per_night", 0.0)),
                    "status": room_data.get("status", "available"),
                    "features": room_data.get("features", "").split(",") if room_data.get("features") else [],
                    "created_at": datetime.utcnow().isoformat()
                }
                
                # Add room node
                await self.graphiti_manager.add_node(
                    name=f"Room {properties['room_number']}",
                    summary=f"Room {properties['room_number']} ({properties['room_type']})",
                    labels=["Room", "Accommodation"],
                    uuid=room_id,
                    properties=properties
                )
                
                self.loaded_entities.append({
                    "uuid": room_id,
                    "type": "Room",
                    "data": properties
                })
                loaded_count += 1
            
            logger.info(f"Loaded {loaded_count} rooms into Graphiti")
            return {
                "loaded_count": loaded_count,
                "entity_type": "Room",
                "total_entities": len(self.loaded_entities)
            }
            
        except Exception as e:
            logger.error(f"Failed to load rooms: {e}")
            return {"error": str(e)}
    
    async def load_staff(self, staff_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Load staff data into Graphiti"""
        try:
            loaded_count = 0
            
            for staff_member in staff_data:
                staff_id = f"staff_{staff_member.get('id', len(self.loaded_entities))}"
                
                # Prepare staff properties
                properties = {
                    "staff_id": staff_member.get("id"),
                    "name": staff_member.get("name", ""),
                    "role": staff_member.get("role", "staff"),
                    "department": staff_member.get("department", "general"),
                    "skills": staff_member.get("skills", "").split(",") if staff_member.get("skills") else [],
                    "status": staff_member.get("status", "on_duty"),
                    "current_task": staff_member.get("current_task", ""),
                    "certifications": staff_member.get("certifications", "").split(",") if staff_member.get("certifications") else [],
                    "languages": staff_member.get("languages", "").split(",") if staff_member.get("languages") else [],
                    "created_at": datetime.utcnow().isoformat()
                }
                
                # Add staff node
                await self.graphiti_manager.add_node(
                    name=properties["name"],
                    summary=f"Staff {properties['name']} ({properties['role']}) in {properties['department']}",
                    labels=["Staff", "Employee"],
                    uuid=staff_id,
                    properties=properties
                )
                
                self.loaded_entities.append({
                    "uuid": staff_id,
                    "type": "Staff",
                    "data": properties
                })
                loaded_count += 1
            
            logger.info(f"Loaded {loaded_count} staff into Graphiti")
            return {
                "loaded_count": loaded_count,
                "entity_type": "Staff",
                "total_entities": len(self.loaded_entities)
            }
            
        except Exception as e:
            logger.error(f"Failed to load staff: {e}")
            return {"error": str(e)}
    
    async def load_services(self, services_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Load service data into Graphiti"""
        try:
            loaded_count = 0
            
            for service_data in services_data:
                service_id = f"service_{service_data.get('id', len(self.loaded_entities))}"
                
                # Prepare service properties
                properties = {
                    "service_id": service_data.get("id"),
                    "name": service_data.get("name", ""),
                    "description": service_data.get("description", ""),
                    "category": service_data.get("category", "general"),
                    "duration": int(service_data.get("duration", 0)),
                    "price": float(service_data.get("price", 0.0)),
                    "available_times": service_data.get("available_times", "").split(",") if service_data.get("available_times") else [],
                    "requirements": service_data.get("requirements", "").split(",") if service_data.get("requirements") else [],
                    "created_at": datetime.utcnow().isoformat()
                }
                
                # Add service node
                await self.graphiti_manager.add_node(
                    name=properties["name"],
                    summary=f"Service {properties['name']} ({properties['category']})",
                    labels=["Service", "Amenity"],
                    uuid=service_id,
                    properties=properties
                )
                
                self.loaded_entities.append({
                    "uuid": service_id,
                    "type": "Service",
                    "data": properties
                })
                loaded_count += 1
            
            logger.info(f"Loaded {loaded_count} services into Graphiti")
            return {
                "loaded_count": loaded_count,
                "entity_type": "Service",
                "total_entities": len(self.loaded_entities)
            }
            
        except Exception as e:
            logger.error(f"Failed to load services: {e}")
            return {"error": str(e)}
    
    async def create_relationships(self) -> Dict[str, Any]:
        """Create relationships between loaded entities"""
        try:
            created_count = 0
            
            # Create booking relationships
            await self._create_booking_relationships()
            
            # Create staff relationships
            await self._create_staff_relationships()
            
            # Create service relationships
            await self._create_service_relationships()
            
            logger.info(f"Created {created_count} relationships in Graphiti")
            return {
                "created_count": created_count,
                "total_entities": len(self.loaded_entities),
                "total_relationships": len(self.loaded_relationships)
            }
            
        except Exception as e:
            logger.error(f"Failed to create relationships: {e}")
            return {"error": str(e)}
    
    async def _create_booking_relationships(self):
        """Create relationships for bookings"""
        bookings = [e for e in self.loaded_entities if e["type"] == "Booking"]
        guests = [e for e in self.loaded_entities if e["type"] == "Guest"]
        rooms = [e for e in self.loaded_entities if e["type"] == "Room"]
        
        for booking in bookings:
            booking_data = booking["data"]
            
            # Find guest
            guest = next((g for g in guests if g["data"]["guest_id"] == booking_data["guest_id"]), None)
            if guest:
                await self.graphiti_manager.add_edge(
                    source_uuid=guest["uuid"],
                    target_uuid=booking["uuid"],
                    name="BOOKED_BY",
                    properties={
                        "booking_date": booking_data.get("check_in_date"),
                        "created_at": datetime.utcnow().isoformat()
                    }
                )
                self.loaded_relationships.append({
                    "source": guest["uuid"],
                    "target": booking["uuid"],
                    "type": "BOOKED_BY"
                })
            
            # Find room
            room = next((r for r in rooms if r["data"]["room_id"] == booking_data["room_id"]), None)
            if room:
                await self.graphiti_manager.add_edge(
                    source_uuid=booking["uuid"],
                    target_uuid=room["uuid"],
                    name="FOR_ROOM",
                    properties={
                        "booking_date": booking_data.get("check_in_date"),
                        "created_at": datetime.utcnow().isoformat()
                    }
                )
                self.loaded_relationships.append({
                    "source": booking["uuid"],
                    "target": room["uuid"],
                    "type": "FOR_ROOM"
                })
    
    async def _create_staff_relationships(self):
        """Create relationships for staff"""
        staff = [e for e in self.loaded_entities if e["type"] == "Staff"]
        
        for staff_member in staff:
            staff_data = staff_member["data"]
            
            # Create skill relationships
            skills = staff_data.get("skills", [])
            for skill in skills:
                # Create skill node if not exists
                skill_id = f"skill_{skill.lower().replace(' ', '_')}"
                await self.graphiti_manager.add_node(
                    name=skill,
                    summary=f"Skill: {skill}",
                    labels=["Skill", "Competency"],
                    uuid=skill_id,
                    properties={"name": skill, "category": "skill"}
                )
                
                await self.graphiti_manager.add_edge(
                    source_uuid=staff_member["uuid"],
                    target_uuid=skill_id,
                    name="HAS_SKILL",
                    properties={
                        "proficiency": "intermediate",
                        "created_at": datetime.utcnow().isoformat()
                    }
                )
    
    async def _create_service_relationships(self):
        """Create relationships for services"""
        services = [e for e in self.loaded_entities if e["type"] == "Service"]
        
        for service in services:
            service_data = service["data"]
            
            # Create category relationships
            category = service_data.get("category", "general")
            category_id = f"category_{category.lower().replace(' ', '_')}"
            
            await self.graphiti_manager.add_node(
                name=category,
                summary=f"Service Category: {category}",
                labels=["Category", "ServiceType"],
                uuid=category_id,
                properties={"name": category, "type": "category"}
            )
            
            await self.graphiti_manager.add_edge(
                source_uuid=service["uuid"],
                target_uuid=category_id,
                name="BELONGS_TO_CATEGORY",
                properties={
                    "created_at": datetime.utcnow().isoformat()
                }
            )
    
    async def load_from_json(self, json_file_path: str) -> Dict[str, Any]:
        """Load data from JSON file into Graphiti"""
        try:
            with open(json_file_path, 'r') as f:
                data = json.load(f)
            
            # Load entities based on JSON structure
            if "guests" in data:
                result = await self.load_guests(data["guests"])
            elif "bookings" in data:
                result = await self.load_bookings(data["bookings"])
            elif "rooms" in data:
                result = await self.load_rooms(data["rooms"])
            elif "staff" in data:
                result = await self.load_staff(data["staff"])
            elif "services" in data:
                result = await self.load_services(data["services"])
            else:
                result = {"error": "No recognized entity type in JSON"}
            
            # Create relationships if entities were loaded
            if "loaded_count" in result and result["loaded_count"] > 0:
                await self.create_relationships()
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to load JSON {json_file_path}: {e}")
            return {"error": str(e)}
    
    async def export_to_json(self, output_file_path: str) -> Dict[str, Any]:
        """Export Graphiti data to JSON file"""
        try:
            export_data = {
                "export_date": datetime.utcnow().isoformat(),
                "total_entities": len(self.loaded_entities),
                "total_relationships": len(self.loaded_relationships),
                "entities": self.loaded_entities,
                "relationships": self.loaded_relationships
            }
            
            with open(output_file_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            logger.info(f"Exported {len(self.loaded_entities)} entities and {len(self.loaded_relationships)} relationships to {output_file_path}")
            return export_data
            
        except Exception as e:
            logger.error(f"Failed to export to JSON {output_file_path}: {e}")
            return {"error": str(e)}