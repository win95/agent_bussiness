"""
Knowledge Graph Data Source
Integration with existing Graphiti knowledge graph for analytics
"""
import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

from .base_source import (
    BaseDataSource, DataSourceType, DataPriority, DataFreshness,
    DataRecord, DataQuality, GuestSchema, BookingSchema, OperationalSchema,
    register_data_source
)
from ...knowledge_graph.graphiti_manager import GraphitiManager
from ...knowledge_graph.graphiti_client import GraphitiConfig

logger = logging.getLogger(__name__)


@register_data_source(
    name="knowledge_graph",
    source_type=DataSourceType.KNOWLEDGE_GRAPH,
    priority=DataPriority.HIGH,
    freshness=DataFreshness.MINUTELY
)
class KnowledgeGraphSource(BaseDataSource):
    """
    Data source for existing Graphiti knowledge graph
    Provides unified access to guest, booking, and operational data
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(
            name="knowledge_graph",
            source_type=DataSourceType.KNOWLEDGE_GRAPH,
            priority=DataPriority.HIGH,
            freshness=DataFreshness.MINUTELY,
            config=config or {}
        )
        
        self.graphiti_config = GraphitiConfig(**self.config)
        self.graphiti_manager: Optional[GraphitiManager] = None
        self.cache = {}  # Simple in-memory cache
        self.cache_ttl = 300  # 5 minutes
    
    async def connect(self) -> bool:
        """Connect to knowledge graph"""
        try:
            self.graphiti_manager = GraphitiManager(self.graphiti_config)
            await self.graphiti_manager.initialize()
            
            # Test connection
            entities = await self.graphiti_manager.hybrid_search(
                query="test",
                search_type="keyword",
                limit=1
            )
            
            self.is_connected = True
            self.last_update = datetime.utcnow()
            
            logger.info("Connected to Knowledge Graph data source")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Knowledge Graph: {e}")
            self.is_connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from knowledge graph"""
        if self.graphiti_manager:
            await self.graphiti_manager.close()
            self.graphiti_manager = None
        
        self.is_connected = False
        logger.info("Disconnected from Knowledge Graph data source")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check knowledge graph health"""
        try:
            if not self.graphiti_manager or not self.is_connected:
                return {
                    "status": "disconnected",
                    "message": "Knowledge Graph source is not connected"
                }
            
            # Test basic operations
            start_time = datetime.utcnow()
            
            # Test entity search
            search_result = await self.graphiti_manager.hybrid_search(
                query="health_check",
                search_type="keyword",
                limit=1
            )
            
            # Test graph statistics
            stats = await self.graphiti_manager.client.get_graph_statistics()
            
            response_time = (datetime.utcnow() - start_time).total_seconds()
            
            await self.update_metrics(response_time, True)
            
            return {
                "status": "healthy",
                "response_time_ms": response_time * 1000,
                "entities_count": stats.get("total_entities", 0),
                "relationships_count": stats.get("total_relationships", 0),
                "cache_enabled": True
            }
            
        except Exception as e:
            await self.update_metrics(0, False)
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def get_guest_data(self, guest_ids: List[str] = None) -> List[DataRecord]:
        """Retrieve guest data from knowledge graph"""
        start_time = datetime.utcnow()
        
        try:
            if not self.graphiti_manager or not self.is_connected:
                return []
            
            records = []
            
            if guest_ids:
                # Get specific guests
                for guest_id in guest_ids:
                    cache_key = f"guest:{guest_id}"
                    
                    # Check cache
                    if cache_key in self.cache:
                        cached_time, cached_record = self.cache[cache_key]
                        if datetime.utcnow() - cached_time < timedelta(seconds=self.cache_ttl):
                            records.append(cached_record)
                            continue
                    
                    # Get from knowledge graph
                    entity = await self.graphiti_manager.get_entity(guest_id)
                    if entity:
                        # Convert to standard format
                        record = self._convert_guest_entity_to_record(entity)
                        
                        # Cache result
                        self.cache[cache_key] = (datetime.utcnow(), record)
                        records.append(record)
            else:
                # Get all guests
                guest_results = await self.graphiti_manager.search_guest_profiles(
                    emails=None,
                    names=None,
                    loyalty_tiers=None,
                    limit=1000
                )
                
                for result in guest_results:
                    if "entity" in result:
                        record = self._convert_guest_entity_to_record(result["entity"])
                        records.append(record)
            
            response_time = (datetime.utcnow() - start_time).total_seconds()
            await self.update_metrics(response_time, True, len(str(records)) * 0.1)  # Rough estimate
            
            return records
            
        except Exception as e:
            await self.update_metrics(0, False)
            logger.error(f"Failed to get guest data: {e}")
            return []
    
    async def get_booking_data(self, booking_ids: List[str] = None, date_range: tuple = None) -> List[DataRecord]:
        """Retrieve booking data from knowledge graph"""
        start_time = datetime.utcnow()
        
        try:
            if not self.graphiti_manager or not self.is_connected:
                return []
            
            records = []
            
            if booking_ids:
                # Get specific bookings
                for booking_id in booking_ids:
                    search_results = await self.graphiti_manager.search_booking_journeys(
                        booking_ids=[booking_id],
                        include_relationships=True,
                        limit=10
                    )
                    
                    for result in search_results:
                        if "entity" in result:
                            record = self._convert_booking_entity_to_record(result["entity"], result.get("relationships"))
                            records.append(record)
            else:
                # Get bookings by date range
                search_query = "booking"
                if date_range:
                    start_date, end_date = date_range
                    search_query += f" {start_date.strftime('%Y-%m-%d')}..{end_date.strftime('%Y-%m-%d')}"
                
                search_results = await self.graphiti_manager.hybrid_search(
                    query=search_query,
                    entity_types=["Booking"],
                    search_type="keyword",
                    limit=1000
                )
                
                for result in search_results:
                    if "entity" in result:
                        record = self._convert_booking_entity_to_record(result["entity"])
                        records.append(record)
            
            response_time = (datetime.utcnow() - start_time).total_seconds()
            await self.update_metrics(response_time, True, len(str(records)) * 0.1)
            
            return records
            
        except Exception as e:
            await self.update_metrics(0, False)
            logger.error(f"Failed to get booking data: {e}")
            return []
    
    async def get_operational_data(self, metrics: List[str] = None, time_range: tuple = None) -> List[DataRecord]:
        """Retrieve operational data from knowledge graph"""
        start_time = datetime.utcnow()
        
        try:
            if not self.graphiti_manager or not self.is_connected:
                return []
            
            records = []
            
            # Search for operational entities
            search_query = "room staff service operational"
            if metrics:
                search_query += " " + " ".join(metrics)
            
            search_results = await self.graphiti_manager.hybrid_search(
                query=search_query,
                entity_types=["Room", "Person", "Service"],
                search_type="keyword",
                limit=1000
            )
            
            for result in search_results:
                if "entity" in result:
                    record = self._convert_operational_entity_to_record(result["entity"])
                    records.append(record)
            
            response_time = (datetime.utcnow() - start_time).total_seconds()
            await self.update_metrics(response_time, True, len(str(records)) * 0.1)
            
            return records
            
        except Exception as e:
            await self.update_metrics(0, False)
            logger.error(f"Failed to get operational data: {e}")
            return []
    
    async def get_historical_data(self, entity_type: str, time_range: tuple = None) -> List[DataRecord]:
        """Retrieve historical data from knowledge graph"""
        # Map entity types to search queries
        type_mapping = {
            "guest": "person guest",
            "booking": "booking reservation",
            "room": "room accommodation",
            "staff": "staff employee",
            "service": "service amenity"
        }
        
        search_query = type_mapping.get(entity_type.lower(), entity_type)
        if time_range:
            start_date, end_date = time_range
            search_query += f" historical {start_date.strftime('%Y-%m-%d')}..{end_date.strftime('%Y-%m-%d')}"
        
        try:
            search_results = await self.graphiti_manager.hybrid_search(
                query=search_query,
                entity_types=[entity_type.capitalize()] if entity_type != entity_type.lower() else entity_type,
                search_type="keyword",
                limit=5000
            )
            
            records = []
            for result in search_results:
                if "entity" in result:
                    record = DataRecord(
                        source=self.name,
                        source_type=self.source_type,
                        entity_type=entity_type,
                        entity_id=result["entity"].get("id", ""),
                        data=result["entity"].get("data", result["entity"]),
                        timestamp=result["entity"].get("created_at", datetime.utcnow()),
                        metadata={"search_query": search_query}
                    )
                    records.append(record)
            
            return records
            
        except Exception as e:
            logger.error(f"Failed to get historical data: {e}")
            return []
    
    def supports_streaming(self) -> bool:
        """Knowledge graph supports streaming via change notifications"""
        return True
    
    def _stream_changes_impl(self, entity_types: List[str] = None):
        """Implementation of streaming changes from knowledge graph"""
        # This would integrate with Neo4j change data capture
        # For now, return empty generator
        if False:  # Make this a generator
            yield
    
    def _convert_guest_entity_to_record(self, entity: Dict[str, Any]) -> DataRecord:
        """Convert guest entity to standardized DataRecord"""
        data = entity.get("data", entity)
        attributes = data.get("attributes", {})
        
        # Extract standard guest fields
        guest_data = {
            "guest_id": entity.get("id", ""),
            "name": entity.get("name", ""),
            "email": attributes.get("email", ""),
            "phone": attributes.get("phone", ""),
            "loyalty_tier": attributes.get("loyalty_tier", "Basic"),
            "preferences": attributes.get("preferences", []),
            "total_stays": attributes.get("total_stays", 0),
            "total_revenue": attributes.get("total_revenue", 0),
            "satisfaction_score": attributes.get("satisfaction_score", 0),
            "last_visit": attributes.get("last_visit"),
            "created_at": attributes.get("created_at"),
            "updated_at": attributes.get("updated_at")
        }
        
        # Calculate data quality
        quality = GuestSchema.validate(guest_data)
        
        return DataRecord(
            source=self.name,
            source_type=self.source_type,
            entity_type="guest",
            entity_id=entity.get("id", ""),
            data=guest_data,
            timestamp=entity.get("created_at", datetime.utcnow()),
            quality=quality,
            metadata={
                "original_entity": entity,
                "entity_type": entity.get("type", ""),
                "source_id": attributes.get("source_id", "")
            }
        )
    
    def _convert_booking_entity_to_record(self, entity: Dict[str, Any], relationships: List[Dict] = None) -> DataRecord:
        """Convert booking entity to standardized DataRecord"""
        data = entity.get("data", entity)
        attributes = data.get("attributes", {})
        
        booking_data = {
            "booking_id": attributes.get("booking_id", ""),
            "guest_id": self._extract_guest_id_from_relationships(relationships),
            "check_in": attributes.get("check_in", ""),
            "check_out": attributes.get("check_out", ""),
            "room_number": attributes.get("room_number", ""),
            "room_type": attributes.get("room_type", ""),
            "status": attributes.get("status", ""),
            "total_amount": attributes.get("total_amount", 0),
            "guests": attributes.get("guests", 1),
            "created_at": attributes.get("created_at"),
            "updated_at": attributes.get("updated_at")
        }
        
        quality = BookingSchema.validate(booking_data)
        
        return DataRecord(
            source=self.name,
            source_type=self.source_type,
            entity_type="booking",
            entity_id=entity.get("id", ""),
            data=booking_data,
            timestamp=entity.get("created_at", datetime.utcnow()),
            quality=quality,
            metadata={
                "original_entity": entity,
                "relationships": relationships or [],
                "entity_type": entity.get("type", "")
            }
        )
    
    def _convert_operational_entity_to_record(self, entity: Dict[str, Any]) -> DataRecord:
        """Convert operational entity to standardized DataRecord"""
        data = entity.get("data", entity)
        attributes = data.get("attributes", {})
        
        # Extract operational data based on entity type
        entity_type = entity.get("type", "").lower()
        operational_data = {}
        
        if entity_type == "room":
            operational_data = {
                "metric_name": "room_status",
                "metric_value": attributes.get("status", "unknown"),
                "unit": "status",
                "room_number": attributes.get("room_number", ""),
                "category": attributes.get("category", ""),
                "occupancy_rate": attributes.get("occupancy_rate", 0),
                "rate": attributes.get("rate", 0)
            }
        elif entity_type == "person" or "staff" in entity_type:
            operational_data = {
                "metric_name": "staff_performance",
                "metric_value": attributes.get("performance_rating", 0),
                "unit": "rating",
                "name": entity.get("name", ""),
                "role": attributes.get("role", ""),
                "department": attributes.get("department", ""),
                "expertise": attributes.get("expertise", [])
            }
        else:
            # Generic operational data
            operational_data = {
                "metric_name": "entity_status",
                "metric_value": attributes.get("status", "active"),
                "unit": "status",
                "entity_attributes": attributes
            }
        
        # Add common fields
        operational_data.update({
            "entity_type": entity_type,
            "entity_id": entity.get("id", ""),
            "timestamp": entity.get("created_at", datetime.utcnow()),
            "updated_at": attributes.get("updated_at")
        })
        
        quality = OperationalSchema.validate(operational_data)
        
        return DataRecord(
            source=self.name,
            source_type=self.source_type,
            entity_type=entity_type,
            entity_id=entity.get("id", ""),
            data=operational_data,
            timestamp=entity.get("created_at", datetime.utcnow()),
            quality=quality,
            metadata={
                "original_entity": entity,
                "entity_type": entity.get("type", "")
            }
        )
    
    def _extract_guest_id_from_relationships(self, relationships: List[Dict]) -> str:
        """Extract guest ID from booking relationships"""
        if not relationships:
            return ""
        
        for rel in relationships:
            from_entity = rel.get("from_entity", {})
            to_entity = rel.get("to_entity", {})
            
            # Look for person/guest entities
            for entity in [from_entity, to_entity]:
                entity_type = entity.get("type", "").lower()
                if entity_type in ["person", "guest"]:
                    return entity.get("id", "")
        
        return ""
    
    async def clear_cache(self):
        """Clear the internal cache"""
        self.cache.clear()
        logger.info("Knowledge Graph source cache cleared")