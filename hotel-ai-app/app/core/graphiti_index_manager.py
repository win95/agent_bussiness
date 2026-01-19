# hotel-ai-app/app/core/graphiti_index_manager.py
"""
Neo4j index management for Graphiti knowledge graph.
Optimizes database performance for hotel operations.
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class GraphitiIndexManager:
    """Manages Neo4j indexes for optimal Graphiti performance"""
    
    def __init__(self, neo4j_manager):
        self.neo4j_manager = neo4j_manager
        self.indexes_created = False
    
    async def create_all_indexes(self) -> bool:
        """Create all necessary indexes for hotel operations"""
        try:
            await self._create_entity_indexes()
            await self._create_relationship_indexes()
            await self._create_composite_indexes()
            await self._create_fulltext_indexes()
            await self._create_temporal_indexes()
            
            self.indexes_created = True
            logger.info("All Graphiti indexes created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create indexes: {e}")
            return False
    
    async def _create_entity_indexes(self):
        """Create indexes for entity nodes"""
        indexes = [
            # Guest indexes
            "CREATE INDEX guest_id_index IF NOT EXISTS FOR (g:Guest) ON (g.guest_id)",
            "CREATE INDEX guest_email_index IF NOT EXISTS FOR (g:Guest) ON (g.email)",
            "CREATE INDEX guest_phone_index IF NOT EXISTS FOR (g:Guest) ON (g.phone)",
            "CREATE INDEX guest_loyalty_index IF NOT EXISTS FOR (g:Guest) ON (g.loyalty_status)",
            "CREATE INDEX guest_created_index IF NOT EXISTS FOR (g:Guest) ON (g.created_at)",
            
            # Booking indexes
            "CREATE INDEX booking_id_index IF NOT EXISTS FOR (b:Booking) ON (b.booking_id)",
            "CREATE INDEX booking_guest_id_index IF NOT EXISTS FOR (b:Booking) ON (b.guest_id)",
            "CREATE INDEX booking_room_id_index IF NOT EXISTS FOR (b:Booking) ON (b.room_id)",
            "CREATE INDEX booking_status_index IF NOT EXISTS FOR (b:Booking) ON (b.status)",
            "CREATE INDEX booking_checkin_index IF NOT EXISTS FOR (b:Booking) ON (b.check_in_date)",
            "CREATE INDEX booking_checkout_index IF NOT EXISTS FOR (b:Booking) ON (b.check_out_date)",
            "CREATE INDEX booking_amount_index IF NOT EXISTS FOR (b:Booking) ON (b.total_amount)",
            
            # Room indexes
            "CREATE INDEX room_number_index IF NOT EXISTS FOR (r:Room) ON (r.room_number)",
            "CREATE INDEX room_type_index IF NOT EXISTS FOR (r:Room) ON (r.room_type)",
            "CREATE INDEX room_floor_index IF NOT EXISTS FOR (r:Room) ON (r.floor)",
            "CREATE INDEX room_capacity_index IF NOT EXISTS FOR (r:Room) ON (r.capacity)",
            "CREATE INDEX room_status_index IF NOT EXISTS FOR (r:Room) ON (r.status)",
            "CREATE INDEX room_rate_index IF NOT EXISTS FOR (r:Room) ON (r.rate_per_night)",
            
            # Staff indexes
            "CREATE INDEX staff_id_index IF NOT EXISTS FOR (s:Staff) ON (s.staff_id)",
            "CREATE INDEX staff_name_index IF NOT EXISTS FOR (s:Staff) ON (s.name)",
            "CREATE INDEX staff_role_index IF NOT EXISTS FOR (s:Staff) ON (s.role)",
            "CREATE INDEX staff_department_index IF NOT EXISTS FOR (s:Staff) ON (s.department)",
            "CREATE INDEX staff_status_index IF NOT EXISTS FOR (s:Staff) ON (s.status)",
            "CREATE INDEX staff_skills_index IF NOT EXISTS FOR (s:Staff) ON (s.skills)",
            
            # Service indexes
            "CREATE INDEX service_id_index IF NOT EXISTS FOR (sv:Service) ON (sv.service_id)",
            "CREATE INDEX service_name_index IF NOT EXISTS FOR (sv:Service) ON (sv.name)",
            "CREATE INDEX service_category_index IF NOT EXISTS FOR (sv:Service) ON (sv.category)",
            "CREATE INDEX service_price_index IF NOT EXISTS FOR (sv:Service) ON (sv.price)",
            "CREATE INDEX service_duration_index IF NOT EXISTS FOR (sv:Service) ON (sv.duration)"
        ]
        
        for index_query in indexes:
            await self.neo4j_manager.run_query(index_query)
            logger.debug(f"Created index: {index_query}")
    
    async def _create_relationship_indexes(self):
        """Create indexes for relationship edges"""
        indexes = [
            # Booking relationships
            "CREATE INDEX booking_guest_rel_index IF NOT EXISTS FOR ()-[r:BOOKED_BY]-() ON (r.booking_id)",
            "CREATE INDEX booking_room_rel_index IF NOT EXISTS FOR ()-[r:FOR_ROOM]-() ON (r.booking_id)",
            "CREATE INDEX booking_service_rel_index IF NOT EXISTS FOR ()-[r:REQUESTED_SERVICE]-() ON (r.booking_id)",
            "CREATE INDEX booking_payment_rel_index IF NOT EXISTS FOR ()-[r:PAID_FOR]-() ON (r.booking_id)",
            
            # Stay relationships
            "CREATE INDEX stay_guest_rel_index IF NOT EXISTS FOR ()-[r:STAYED_IN]-() ON (r.guest_id)",
            "CREATE INDEX stay_room_rel_index IF NOT EXISTS FOR ()-[r:STAYED_IN]-() ON (r.room_id)",
            "CREATE INDEX stay_booking_rel_index IF NOT EXISTS FOR ()-[r:STAYED_IN]-() ON (r.booking_id)",
            
            # Staff relationships
            "CREATE INDEX staff_skill_rel_index IF NOT EXISTS FOR ()-[r:HAS_SKILL]-() ON (r.staff_id)",
            "CREATE INDEX staff_dept_rel_index IF NOT EXISTS FOR ()-[r:WORKED_IN_DEPARTMENT]-() ON (r.staff_id)",
            "CREATE INDEX staff_supervisor_rel_index IF NOT EXISTS FOR ()-[r:SUPERVISED_BY]-() ON (r.staff_id)",
            "CREATE INDEX staff_team_rel_index IF NOT EXISTS FOR ()-[r:MEMBER_OF_TEAM]-() ON (r.staff_id)",
            
            # Service relationships
            "CREATE INDEX service_guest_rel_index IF NOT EXISTS FOR ()-[r:REQUESTED_SERVICE]-() ON (r.service_id)",
            "CREATE INDEX service_staff_rel_index IF NOT EXISTS FOR ()-[r:PROVIDED_BY]-() ON (r.service_id)",
            "CREATE INDEX service_booking_rel_index IF NOT EXISTS FOR ()-[r:RELATED_TO_BOOKING]-() ON (r.service_id)",
            
            # General relationship indexes
            "CREATE INDEX rel_type_index IF NOT EXISTS FOR ()-[r]-() ON (type(r))",
            "CREATE INDEX rel_created_index IF NOT EXISTS FOR ()-[r]-() ON (r.created_at)",
            "CREATE INDEX rel_confidence_index IF NOT EXISTS FOR ()-[r]-() ON (r.confidence)"
        ]
        
        for index_query in indexes:
            await self.neo4j_manager.run_query(index_query)
            logger.debug(f"Created relationship index: {index_query}")
    
    async def _create_composite_indexes(self):
        """Create composite indexes for complex queries"""
        indexes = [
            # Guest-Booking composites
            "CREATE INDEX guest_booking_composite IF NOT EXISTS FOR (g:Guest)-[r:BOOKED_BY]->(b:Booking) ON (g.guest_id, b.status, b.check_in_date)",
            "CREATE INDEX guest_stay_composite IF NOT EXISTS FOR (g:Guest)-[r:STAYED_IN]->(r:Room) ON (g.guest_id, r.room_type, r.created_at)",
            
            # Room-Booking composites
            "CREATE INDEX room_booking_composite IF NOT EXISTS FOR (r:Room)<-[r:FOR_ROOM]-(b:Booking) ON (r.room_number, b.status, b.check_in_date)",
            "CREATE INDEX room_occupancy_composite IF NOT EXISTS FOR (r:Room)<-[r:STAYED_IN]-(g:Guest) ON (r.room_type, r.status, r.created_at)",
            
            # Staff-Service composites
            "CREATE INDEX staff_service_composite IF NOT EXISTS FOR (s:Staff)-[r:PROVIDED_BY]->(sv:Service) ON (s.department, sv.category, r.created_at)",
            "CREATE INDEX staff_skill_composite IF NOT EXISTS FOR (s:Staff)-[r:HAS_SKILL]->(sk:Skill) ON (s.role, sk.name, r.confidence)",
            
            # Temporal composites
            "CREATE INDEX temporal_booking_composite IF NOT EXISTS FOR (b:Booking) ON (b.check_in_date, b.check_out_date, b.status)",
            "CREATE INDEX temporal_guest_composite IF NOT EXISTS FOR (g:Guest) ON (g.created_at, g.loyalty_status, g.total_stays)",
            "CREATE INDEX temporal_room_composite IF NOT EXISTS FOR (r:Room) ON (r.status, r.created_at, r.last_updated)"
        ]
        
        for index_query in indexes:
            await self.neo4j_manager.run_query(index_query)
            logger.debug(f"Created composite index: {index_query}")
    
    async def _create_fulltext_indexes(self):
        """Create full-text search indexes for semantic search"""
        # Note: Neo4j 5.x supports full-text indexes
        indexes = [
            # Guest full-text search
            "CREATE FULLTEXT INDEX guest_name_fts IF NOT EXISTS FOR (g:Guest) ON EACH [g.name, g.email, g.phone]",
            "CREATE FULLTEXT INDEX guest_preferences_fts IF NOT EXISTS FOR (g:Guest) ON EACH [g.room_preference, g.special_requests]",
            
            # Room full-text search
            "CREATE FULLTEXT INDEX room_description_fts IF NOT EXISTS FOR (r:Room) ON EACH [r.description, r.amenities]",
            "CREATE FULLTEXT INDEX room_features_fts IF NOT EXISTS FOR (r:Room) ON EACH [r.room_type, r.features]",
            
            # Staff full-text search
            "CREATE FULLTEXT INDEX staff_profile_fts IF NOT EXISTS FOR (s:Staff) ON EACH [s.name, s.bio, s.skills]",
            "CREATE FULLTEXT INDEX staff_expertise_fts IF NOT EXISTS FOR (s:Staff) ON EACH [s.skills, s.certifications]",
            
            # Service full-text search
            "CREATE FULLTEXT INDEX service_description_fts IF NOT EXISTS FOR (sv:Service) ON EACH [sv.name, sv.description, sv.features]",
            "CREATE FULLTEXT INDEX service_category_fts IF NOT EXISTS FOR (sv:Service) ON EACH [sv.category, sv.tags]"
        ]
        
        for index_query in indexes:
            try:
                await self.neo4j_manager.run_query(index_query)
                logger.debug(f"Created full-text index: {index_query}")
            except Exception as e:
                logger.warning(f"Full-text index not supported: {e}")
    
    async def _create_temporal_indexes(self):
        """Create temporal indexes for time-based queries"""
        indexes = [
            # Time-based node indexes
            "CREATE INDEX temporal_guest_index IF NOT EXISTS FOR (g:Guest) ON (g.created_at, g.last_stay_date)",
            "CREATE INDEX temporal_booking_index IF NOT EXISTS FOR (b:Booking) ON (b.check_in_date, b.check_out_date, b.created_at)",
            "CREATE INDEX temporal_room_index IF NOT EXISTS FOR (r:Room) ON (r.created_at, r.last_occupied_date, r.status)",
            "CREATE INDEX temporal_staff_index IF NOT EXISTS FOR (s:Staff) ON (s.created_at, s.last_active_date, s.status)",
            "CREATE INDEX temporal_service_index IF NOT EXISTS FOR (sv:Service) ON (sv.created_at, sv.last_provided_date)",
            
            # Time-based relationship indexes
            "CREATE INDEX temporal_rel_index IF NOT EXISTS FOR ()-[r]-() ON (r.created_at, r.expired_at)",
            "CREATE INDEX temporal_booking_rel_index IF NOT EXISTS FOR ()-[r:BOOKED_BY]-() ON (r.created_at, r.booking_date)",
            "CREATE INDEX temporal_stay_rel_index IF NOT EXISTS FOR ()-[r:STAYED_IN]-() ON (r.created_at, r.check_in_date, r.check_out_date)"
        ]
        
        for index_query in indexes:
            await self.neo4j_manager.run_query(index_query)
            logger.debug(f"Created temporal index: {index_query}")
    
    async def drop_all_indexes(self) -> bool:
        """Drop all Graphiti indexes (for testing/migration)"""
        try:
            # Get all indexes
            result = await self.neo4j_manager.run_query("SHOW INDEXES")
            
            for record in result:
                index_name = record["name"]
                if any(keyword in index_name.lower() for keyword in [
                    "guest_", "booking_", "room_", "staff_", "service_",
                    "temporal_", "composite_", "fts_", "rel_"
                ]):
                    try:
                        await self.neo4j_manager.run_query(f"DROP INDEX {index_name}")
                        logger.debug(f"Dropped index: {index_name}")
                    except Exception as e:
                        logger.warning(f"Failed to drop index {index_name}: {e}")
            
            self.indexes_created = False
            logger.info("All Graphiti indexes dropped")
            return True
            
        except Exception as e:
            logger.error(f"Failed to drop indexes: {e}")
            return False
    
    async def analyze_index_usage(self) -> Dict[str, Any]:
        """Analyze index usage and performance"""
        try:
            # Get index statistics
            result = await self.neo4j_manager.run_query("SHOW INDEXES")
            
            index_stats = []
            for record in result:
                index_name = record["name"]
                index_state = record["state"]
                index_type = record["type"]
                index_entity_type = record.get("entityType", "N/A")
                index_properties = record.get("properties", {})
                
                # Get index usage statistics
                usage_query = f"""
                CALL db.indexStats() YIELD indexName, totalRows, readOps, writeOps
                WHERE indexName = '{index_name}'
                RETURN indexName, totalRows, readOps, writeOps
                """
                
                try:
                    usage_result = await self.neo4j_manager.run_query(usage_query)
                    usage_data = usage_result[0] if usage_result else {}
                except:
                    usage_data = {}
                
                index_stats.append({
                    "name": index_name,
                    "state": index_state,
                    "type": index_type,
                    "entity_type": index_entity_type,
                    "properties": index_properties,
                    "total_rows": usage_data.get("totalRows", 0),
                    "read_ops": usage_data.get("readOps", 0),
                    "write_ops": usage_data.get("writeOps", 0),
                    "usage_score": self._calculate_usage_score(usage_data)
                })
            
            return {
                "total_indexes": len(index_stats),
                "online_indexes": len([i for i in index_stats if i["state"] == "ONLINE"]),
                "offline_indexes": len([i for i in index_stats if i["state"] == "OFFLINE"]),
                "indexes": index_stats,
                "performance_summary": self._analyze_performance(index_stats)
            }
            
        except Exception as e:
            logger.error(f"Failed to analyze index usage: {e}")
            return {"error": str(e)}
    
    def _calculate_usage_score(self, usage_data: Dict[str, Any]) -> float:
        """Calculate usage score for an index"""
        read_ops = usage_data.get("readOps", 0)
        write_ops = usage_data.get("writeOps", 0)
        total_rows = usage_data.get("totalRows", 1)
        
        # Simple scoring based on operations and data size
        ops_score = (read_ops + write_ops) / max(total_rows, 1)
        return min(1.0, ops_score)
    
    def _analyze_performance(self, index_stats: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze overall index performance"""
        if not index_stats:
            return {"status": "no_indexes"}
        
        # Calculate performance metrics
        total_read_ops = sum(i["read_ops"] for i in index_stats)
        total_write_ops = sum(i["write_ops"] for i in index_stats)
        avg_usage_score = sum(i["usage_score"] for i in index_stats) / len(index_stats)
        
        # Identify underperforming indexes
        underperforming = [i for i in index_stats if i["usage_score"] < 0.1]
        high_usage = [i for i in index_stats if i["usage_score"] > 0.8]
        
        return {
            "status": "analyzed",
            "total_read_ops": total_read_ops,
            "total_write_ops": total_write_ops,
            "average_usage_score": avg_usage_score,
            "underperforming_indexes": len(underperforming),
            "high_usage_indexes": len(high_usage),
            "recommendations": self._generate_recommendations(index_stats, underperforming, high_usage)
        }
    
    def _generate_recommendations(self, index_stats: List[Dict[str, Any]], underperforming: List[Dict], high_usage: List[Dict]) -> List[str]:
        """Generate performance recommendations"""
        recommendations = []
        
        if underperforming:
            recommendations.append(f"Consider dropping {len(underperforming)} underperforming indexes")
        
        if high_usage:
            recommendations.append(f"Monitor {len(high_usage)} high-usage indexes for optimization")
        
        if len(index_stats) > 50:
            recommendations.append("Large number of indexes - consider index consolidation")
        
        # Check for missing critical indexes
        critical_indexes = ["guest_id_index", "booking_id_index", "room_number_index"]
        existing_indexes = [i["name"] for i in index_stats]
        missing_critical = [idx for idx in critical_indexes if idx not in existing_indexes]
        
        if missing_critical:
            recommendations.append(f"Missing critical indexes: {', '.join(missing_critical)}")
        
        return recommendations