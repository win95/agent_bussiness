# app/core/relationships.py
"""
Neo4j relationship management for hotel entities
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

from app.core.neo4j_db import neo4j_manager

logger = logging.getLogger(__name__)


class RelationshipManager:
    """Manages relationships between hotel entities in Neo4j"""
    
    async def create_reservation_room_relationship(self, reservation_id: str, room_id: str):
        """Create relationship between reservation and room"""
        query = """
            MATCH (res:Reservation {id: $reservation_id}), (r:Room {id: $room_id})
            MERGE (r)-[rel:HAS_RESERVATION]->(res)
            SET rel.created_at = datetime(), rel.updated_at = datetime()
            RETURN rel
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {
                "reservation_id": reservation_id,
                "room_id": room_id
            })
            
            record = await result.single()
            await session.close()
            
            if record:
                logger.info(f"Created reservation-room relationship: {reservation_id} -> {room_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to create reservation-room relationship: {e}")
            return False
    
    async def create_user_reservation_relationship(self, user_id: str, reservation_id: str):
        """Create relationship between user and reservation"""
        query = """
            MATCH (u:HotelUser {id: $user_id}), (res:Reservation {id: $reservation_id})
            MERGE (u)-[rel:MADE_RESERVATION]->(res)
            SET rel.created_at = datetime(), rel.updated_at = datetime()
            RETURN rel
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {
                "user_id": user_id,
                "reservation_id": reservation_id
            })
            
            record = await result.single()
            await session.close()
            
            if record:
                logger.info(f"Created user-reservation relationship: {user_id} -> {reservation_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to create user-reservation relationship: {e}")
            return False
    
    async def create_reservation_review_relationship(self, reservation_id: str, review_id: str):
        """Create relationship between reservation and review"""
        query = """
            MATCH (res:Reservation {id: $reservation_id}), (rev:Review {id: $review_id})
            MERGE (res)-[rel:HAS_REVIEW]->(rev)
            SET rel.created_at = datetime(), rel.updated_at = datetime()
            RETURN rel
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {
                "reservation_id": reservation_id,
                "review_id": review_id
            })
            
            record = await result.single()
            await session.close()
            
            if record:
                logger.info(f"Created reservation-review relationship: {reservation_id} -> {review_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to create reservation-review relationship: {e}")
            return False
    
    async def create_user_review_relationship(self, user_id: str, review_id: str):
        """Create relationship between user and review"""
        query = """
            MATCH (u:HotelUser {id: $user_id}), (rev:Review {id: $review_id})
            MERGE (u)-[rel:WROTE_REVIEW]->(rev)
            SET rel.created_at = datetime(), rel.updated_at = datetime()
            RETURN rel
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {
                "user_id": user_id,
                "review_id": review_id
            })
            
            record = await result.single()
            await session.close()
            
            if record:
                logger.info(f"Created user-review relationship: {user_id} -> {review_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to create user-review relationship: {e}")
            return False
    
    async def get_reservation_with_room(self, reservation_id: str) -> Optional[Dict[str, Any]]:
        """Get reservation along with its room"""
        query = """
            MATCH (r:Room)-[rel:HAS_RESERVATION]->(res:Reservation {id: $reservation_id})
            RETURN r, res, rel
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {"reservation_id": reservation_id})
            
            record = await result.single()
            await session.close()
            
            if record:
                room_data = dict(record["r"])
                reservation_data = dict(record["res"])
                relationship_data = dict(record["rel"])
                
                return {
                    "room": room_data,
                    "reservation": reservation_data,
                    "relationship": relationship_data
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get reservation with room: {e}")
            return None
    
    async def get_user_reservations(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all reservations for a user"""
        query = """
            MATCH (u:HotelUser {id: $user_id})-[rel:MADE_RESERVATION]->(res:Reservation)
            RETURN res, rel
            ORDER BY res.created_at DESC
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {"user_id": user_id})
            
            reservations = []
            async for record in result:
                reservation_data = dict(record["res"])
                relationship_data = dict(record["rel"])
                
                reservations.append({
                    "reservation": reservation_data,
                    "relationship": relationship_data
                })
            
            await session.close()
            return reservations
            
        except Exception as e:
            logger.error(f"Failed to get user reservations: {e}")
            return []
    
    async def get_room_reservations(self, room_id: str) -> List[Dict[str, Any]]:
        """Get all reservations for a room"""
        query = """
            MATCH (r:Room {id: $room_id})-[rel:HAS_RESERVATION]->(res:Reservation)
            RETURN res, rel
            ORDER BY res.checkin_date DESC
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {"room_id": room_id})
            
            reservations = []
            async for record in result:
                reservation_data = dict(record["res"])
                relationship_data = dict(record["rel"])
                
                reservations.append({
                    "reservation": reservation_data,
                    "relationship": relationship_data
                })
            
            await session.close()
            return reservations
            
        except Exception as e:
            logger.error(f"Failed to get room reservations: {e}")
            return []
    
    async def get_reservation_reviews(self, reservation_id: str) -> List[Dict[str, Any]]:
        """Get all reviews for a reservation"""
        query = """
            MATCH (res:Reservation {id: $reservation_id})-[rel:HAS_REVIEW]->(rev:Review)
            RETURN rev, rel
            ORDER BY rev.created_at DESC
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {"reservation_id": reservation_id})
            
            reviews = []
            async for record in result:
                review_data = dict(record["rev"])
                relationship_data = dict(record["rel"])
                
                reviews.append({
                    "review": review_data,
                    "relationship": relationship_data
                })
            
            await session.close()
            return reviews
            
        except Exception as e:
            logger.error(f"Failed to get reservation reviews: {e}")
            return []
    
    async def get_user_reviews(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all reviews written by a user"""
        query = """
            MATCH (u:HotelUser {id: $user_id})-[rel:WROTE_REVIEW]->(rev:Review)
            RETURN rev, rel
            ORDER BY rev.created_at DESC
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {"user_id": user_id})
            
            reviews = []
            async for record in result:
                review_data = dict(record["rev"])
                relationship_data = dict(record["rel"])
                
                reviews.append({
                    "review": review_data,
                    "relationship": relationship_data
                })
            
            await session.close()
            return reviews
            
        except Exception as e:
            logger.error(f"Failed to get user reviews: {e}")
            return []
    
    async def get_full_reservation_details(self, reservation_id: str) -> Optional[Dict[str, Any]]:
        """Get complete reservation details including related entities"""
        query = """
            MATCH (u:HotelUser)-[user_rel:MADE_RESERVATION]->(res:Reservation {id: $reservation_id})
            OPTIONAL MATCH (r:Room)-[room_rel:HAS_RESERVATION]->(res)
            OPTIONAL MATCH (res)-[review_rel:HAS_REVIEW]->(rev:Review)<-[author_rel:WROTE_REVIEW]-(author:HotelUser)
            RETURN 
                res as reservation,
                u as user, user_rel as user_relationship,
                r as room, room_rel as room_relationship,
                collect(DISTINCT {review: rev, relationship: review_rel, author: author, author_relationship: author_rel}) as reviews
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {"reservation_id": reservation_id})
            
            record = await result.single()
            await session.close()
            
            if record:
                return {
                    "reservation": dict(record["reservation"]),
                    "user": dict(record["user"]) if record["user"] else None,
                    "user_relationship": dict(record["user_relationship"]) if record["user_relationship"] else None,
                    "room": dict(record["room"]) if record["room"] else None,
                    "room_relationship": dict(record["room_relationship"]) if record["room_relationship"] else None,
                    "reviews": [
                        {
                            "review": dict(review_item["review"]) if review_item["review"] else None,
                            "relationship": dict(review_item["relationship"]) if review_item["relationship"] else None,
                            "author": dict(review_item["author"]) if review_item["author"] else None,
                            "author_relationship": dict(review_item["author_relationship"]) if review_item["author_relationship"] else None
                        }
                        for review_item in record["reviews"]
                        if review_item["review"]
                    ]
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get full reservation details: {e}")
            return None
    
    async def delete_relationship(self, from_node_id: str, to_node_id: str, relationship_type: str):
        """Delete a specific relationship"""
        query = f"""
            MATCH (a)-[r:{relationship_type}]->(b)
            WHERE a.id = $from_node_id AND b.id = $to_node_id
            DELETE r
            RETURN count(r) as deleted_count
        """
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query, {
                "from_node_id": from_node_id,
                "to_node_id": to_node_id
            })
            
            record = await result.single()
            await session.close()
            
            deleted_count = record["deleted_count"] if record else 0
            
            if deleted_count > 0:
                logger.info(f"Deleted {deleted_count} {relationship_type} relationship(s)")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to delete relationship: {e}")
            return False


# Global relationship manager instance
relationship_manager = RelationshipManager()