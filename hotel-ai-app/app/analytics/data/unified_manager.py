"""
Unified Data Manager
Central orchestration of multiple data sources for analytics
"""
import asyncio
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from collections import defaultdict

from .base_source import (
    BaseDataSource, DataSourceType, DataPriority, DataRecord, 
    DataQuality, data_source_registry
)
from .sources.knowledge_graph_source import KnowledgeGraphSource
from .sources.external_api_source import ExternalAPISource

logger = logging.getLogger(__name__)


class QueryRouter:
    """
    Route analytics queries to optimal data sources
    Balance freshness, cost, and performance
    """
    
    def __init__(self, sources: Dict[str, BaseDataSource]):
        self.sources = sources
        self.routing_cache = {}
        self.performance_tracker = defaultdict(lambda: {"avg_response_time": 0.0, "success_rate": 1.0, "request_count": 0})
    
    def route_guest_query(self, query_params: Dict[str, Any]) -> Dict[str, List[BaseDataSource]]:
        """Route guest query to best sources"""
        routing = {}
        guest_ids = query_params.get("guest_ids", [])
        time_sensitivity = query_params.get("time_sensitivity", "medium")  # low, medium, high
        
        # For real-time queries (last 24 hours)
        if time_sensitivity == "high" or self._is_recent_query(query_params):
            routing["knowledge_graph"] = [self.sources["knowledge_graph"]]
            routing["transactional_db"] = [self.sources.get("transactional_db")]  # If available
        
        # For historical analysis
        if not guest_ids or len(guest_ids) > 100:
            routing["knowledge_graph"] = [self.sources["knowledge_graph"]]
            routing["file_import"] = [self.sources.get("file_import")]  # If available
        
        # For weather/external context
        if query_params.get("include_external", False):
            routing["external_api"] = [self.sources["external_api"]]
        
        return routing
    
    def route_booking_query(self, query_params: Dict[str, Any]) -> Dict[str, List[BaseDataSource]]:
        """Route booking query to best sources"""
        routing = {}
        booking_ids = query_params.get("booking_ids", [])
        date_range = query_params.get("date_range")
        include_weather = query_params.get("include_weather", False)
        include_events = query_params.get("include_events", False)
        
        # For specific bookings
        if booking_ids:
            routing["knowledge_graph"] = [self.sources["knowledge_graph"]]
            routing["transactional_db"] = [self.sources.get("transactional_db")]  # If available
        
        # For date-range queries
        if date_range:
            routing["knowledge_graph"] = [self.sources["knowledge_graph"]]
            
            # Add external sources if requested
            if include_weather:
                routing["external_api"] = [self.sources["external_api"]]
            if include_events:
                routing["external_api"] = [self.sources["external_api"]]
        
        # For large historical queries
        if date_range and self._get_date_range_days(date_range) > 90:
            routing["file_import"] = [self.sources.get("file_import")]  # If available
        
        return routing
    
    def route_operational_query(self, query_params: Dict[str, Any]) -> Dict[str, List[BaseDataSource]]:
        """Route operational query to best sources"""
        routing = {}
        metrics = query_params.get("metrics", [])
        time_range = query_params.get("time_range")
        
        # For real-time operational metrics
        if not time_range or self._is_recent_query(query_params):
            routing["knowledge_graph"] = [self.sources["knowledge_graph"]]
            routing["transactional_db"] = [self.sources.get("transactional_db")]  # If available
            routing["streaming"] = [self.sources.get("streaming")]  # If available
        
        # For historical operational analysis
        if time_range and self._get_date_range_days(time_range) > 7:
            routing["knowledge_graph"] = [self.sources["knowledge_graph"]]
            routing["file_import"] = [self.sources.get("file_import")]  # If available
        
        # For external factors (weather affecting operations)
        if query_params.get("include_external", False):
            routing["external_api"] = [self.sources["external_api"]]
        
        return routing
    
    def _is_recent_query(self, query_params: Dict[str, Any]) -> bool:
        """Check if query requires recent data"""
        time_range = query_params.get("time_range")
        if time_range:
            return self._get_date_range_days(time_range) <= 1
        
        return query_params.get("freshness", "") == "real_time"
    
    def _get_date_range_days(self, date_range: tuple) -> int:
        """Calculate days in date range"""
        if not date_range or len(date_range) != 2:
            return 0
        
        start_date, end_date = date_range
        return (end_date - start_date).days
    
    async def update_performance_metrics(self, source_name: str, response_time: float, success: bool):
        """Update performance tracking for routing decisions"""
        if source_name not in self.performance_tracker:
            return
        
        tracker = self.performance_tracker[source_name]
        tracker["request_count"] += 1
        tracker["avg_response_time"] = (
            (tracker["avg_response_time"] * (tracker["request_count"] - 1) + response_time) / tracker["request_count"]
        )
        
        if not success:
            tracker["success_rate"] *= 0.95  # Decay success rate on failures


class DataMerger:
    """
    Merge and deduplicate data from multiple sources
    Handle conflicts and ensure data quality
    """
    
    def __init__(self):
        self.conflict_resolution_strategies = {
            "latest_wins": self._latest_wins,
            "highest_priority": self._highest_priority,
            "best_quality": self._best_quality,
            "manual_review": self._manual_review
        }
    
    async def merge_guest_data(self, data_groups: Dict[str, List[DataRecord]]) -> List[DataRecord]:
        """Merge guest data from multiple sources"""
        all_records = []
        source_priority = {}
        
        # Group by guest ID
        guest_groups = defaultdict(list)
        for source_name, records in data_groups.items():
            for record in records:
                guest_id = record.entity_id
                guest_groups[guest_id].append((source_name, record))
                
                # Track source priority
                if source_name in data_groups:
                    source = data_groups[source_name][0][1] if data_groups[source_name] else None
                    if source:
                        source_priority[source_name] = source.priority.value
        
        # Merge each guest's data
        for guest_id, guest_records in guest_groups.items():
            merged_record = await self._merge_single_guest_data(guest_id, guest_records, source_priority)
            if merged_record:
                all_records.append(merged_record)
        
        return all_records
    
    async def merge_booking_data(self, data_groups: Dict[str, List[DataRecord]]) -> List[DataRecord]:
        """Merge booking data from multiple sources"""
        all_records = []
        
        # Group by booking ID
        booking_groups = defaultdict(list)
        for source_name, records in data_groups.items():
            for record in records:
                booking_id = record.entity_id
                booking_groups[booking_id].append((source_name, record))
        
        # Merge each booking's data
        for booking_id, booking_records in booking_groups.items():
            merged_record = await self._merge_single_booking_data(booking_id, booking_records)
            if merged_record:
                all_records.append(merged_record)
        
        return all_records
    
    async def merge_operational_data(self, data_groups: Dict[str, List[DataRecord]]) -> List[DataRecord]:
        """Merge operational data from multiple sources"""
        all_records = []
        
        # Keep all operational data as separate records (they're time-series)
        for source_name, records in data_groups.items():
            for record in records:
                # Add source tracking
                record.metadata["merge_sources"] = [source_name]
                all_records.append(record)
        
        return all_records
    
    async def _merge_single_guest_data(self, guest_id: str, guest_records: List[tuple], source_priority: Dict) -> Optional[DataRecord]:
        """Merge data for a single guest from multiple sources"""
        if not guest_records:
            return None
        
        # Sort by priority
        guest_records.sort(key=lambda x: source_priority.get(x[0], 999))
        
        # Start with highest priority source data
        primary_source, primary_record = guest_records[0]
        merged_data = primary_record.data.copy()
        merge_sources = [primary_source]
        
        # Enrich with data from other sources
        for source_name, record in guest_records[1:]:
            self._enrich_guest_data(merged_data, record.data, source_name)
            merge_sources.append(source_name)
        
        # Calculate combined data quality
        qualities = [r.quality for _, r in guest_records if r.quality]
        combined_quality = self._calculate_combined_quality(qualities)
        
        # Update metadata
        primary_record.metadata.update({
            "merge_sources": merge_sources,
            "merge_timestamp": datetime.utcnow().isoformat(),
            "data_sources_count": len(guest_records),
            "primary_source": primary_source
        })
        
        # Update record with merged data and quality
        primary_record.data = merged_data
        primary_record.quality = combined_quality
        
        return primary_record
    
    async def _merge_single_booking_data(self, booking_id: str, booking_records: List[tuple]) -> Optional[DataRecord]:
        """Merge data for a single booking from multiple sources"""
        if not booking_records:
            return None
        
        # Sort by data freshness and priority
        def sort_key(record_tuple):
            source, record = record_tuple
            # Prioritize by priority, then by timestamp
            priority = getattr(record, 'priority', DataPriority.MEDIUM)
            timestamp = getattr(record, 'timestamp', datetime.min)
            return (-priority.value, -timestamp)
        
        booking_records.sort(key=sort_key)
        
        primary_source, primary_record = booking_records[0]
        merged_data = primary_record.data.copy()
        merge_sources = [primary_source]
        
        # Enrich with data from other sources
        for source_name, record in booking_records[1:]:
            self._enrich_booking_data(merged_data, record.data, source_name)
            merge_sources.append(source_name)
        
        # Calculate combined quality
        qualities = [r.quality for _, r in booking_records if r.quality]
        combined_quality = self._calculate_combined_quality(qualities)
        
        primary_record.data = merged_data
        primary_record.quality = combined_quality
        primary_record.metadata.update({
            "merge_sources": merge_sources,
            "merge_timestamp": datetime.utcnow().isoformat(),
            "data_sources_count": len(booking_records),
            "primary_source": primary_source
        })
        
        return primary_record
    
    def _enrich_guest_data(self, base_data: Dict, enrichment_data: Dict, source_name: str):
        """Enrich base guest data with additional data from another source"""
        # Add new fields
        for key, value in enrichment_data.items():
            if key not in base_data and value is not None:
                base_data[f"{source_name}_{key}"] = value
        
        # Combine lists
        for key, value in enrichment_data.items():
            if key in base_data and isinstance(base_data[key], list) and isinstance(value, list):
                base_data[key] = list(set(base_data[key] + value))
        
        # Update timestamps
        if "updated_at" in enrichment_data:
            base_enriched_time = enrichment_data["updated_at"]
            base_time = base_data.get("updated_at", datetime.min)
            if base_enriched_time > base_time:
                base_data["updated_at"] = base_enriched_time
    
    def _enrich_booking_data(self, base_data: Dict, enrichment_data: Dict, source_name: str):
        """Enrich base booking data with additional data"""
        # Add weather data if available
        if "weather" in enrichment_data:
            base_data["weather_data"] = enrichment_data["weather"]
        
        # Add events data if available
        if "events" in enrichment_data:
            base_data["local_events"] = enrichment_data["events"]
        
        # Add external factors
        for key, value in enrichment_data.items():
            if key not in base_data and value is not None:
                base_data[f"{source_name}_{key}"] = value
    
    def _calculate_combined_quality(self, qualities: List[DataQuality]) -> DataQuality:
        """Calculate combined data quality from multiple sources"""
        if not qualities:
            return DataQuality(0.0, 0.0, 0.0, 0.0)
        
        # Weight by source priority (implicit in order)
        weights = [1.0 / (i + 1) for i in range(len(qualities))]
        
        completeness = sum(q.completeness * w for q, w in zip(qualities, weights))
        accuracy = sum(q.accuracy * w for q, w in zip(qualities, weights))
        freshness = sum(q.freshness * w for q, w in zip(qualities, weights))
        consistency = sum(q.consistency * w for q, w in zip(qualities, weights))
        
        return DataQuality(
            completeness=completeness,
            accuracy=accuracy,
            freshness=freshness,
            consistency=consistency
        )
    
    def _latest_wins(self, records: List[tuple]) -> tuple:
        """Conflict resolution: most recent data wins"""
        return max(records, key=lambda x: x[1].timestamp if hasattr(x[1], 'timestamp') else datetime.min)
    
    def _highest_priority(self, records: List[tuple]) -> tuple:
        """Conflict resolution: highest priority source wins"""
        return min(records, key=lambda x: x[1].priority if hasattr(x[1], 'priority') else DataPriority.LOW)
    
    def _best_quality(self, records: List[tuple]) -> tuple:
        """Conflict resolution: best quality score wins"""
        return max(records, key=lambda x: x[1].quality.overall_score if x[1].quality else 0.0)
    
    def _manual_review(self, records: List[tuple]) -> tuple:
        """Conflict resolution: mark for manual review"""
        # Return first record but flag for review
        first_record = records[0] if records else None
        if first_record and hasattr(first_record[1], 'metadata'):
            first_record[1].metadata["conflict_flag"] = True
            first_record[1].metadata["conflict_reason"] = "Multiple conflicting sources"
        
        return first_record


class UnifiedDataManager:
    """
    Central orchestration of all data sources
    Provides unified interface for analytics models
    """
    
    def __init__(self):
        self.sources: Dict[str, BaseDataSource] = {}
        self.router = QueryRouter(self.sources)
        self.merger = DataMerger()
        self.cache = {}
        self.cache_ttl = 300  # 5 minutes
        
        # Performance metrics
        self.metrics = {
            "total_queries": 0,
            "cache_hit_rate": 0.0,
            "avg_response_time": 0.0,
            "source_performance": {},
            "data_quality_metrics": {}
        }
    
    async def initialize(self, config: Dict[str, Any] = None):
        """Initialize all data sources"""
        logger.info("Initializing Unified Data Manager")
        
        # Register and connect all available sources
        sources_config = config or {}
        
        # Knowledge Graph Source
        if "knowledge_graph" not in self.sources:
            kg_source = KnowledgeGraphSource(sources_config.get("knowledge_graph", {}))
            self.sources["knowledge_graph"] = kg_source
        
        # External API Source
        if "external_api" not in self.sources:
            api_source = ExternalAPISource(sources_config.get("external_api", {}))
            self.sources["external_api"] = api_source
        
        # Connect all sources
        connection_results = {}
        for name, source in self.sources.items():
            try:
                success = await source.connect()
                connection_results[name] = success
                if success:
                    logger.info(f"Connected to data source: {name}")
                else:
                    logger.error(f"Failed to connect to data source: {name}")
            except Exception as e:
                logger.error(f"Error connecting to {name}: {e}")
                connection_results[name] = False
        
        successful_connections = sum(1 for success in connection_results.values() if success)
        logger.info(f"Connected to {successful_connections}/{len(connection_results)} data sources")
        
        return connection_results
    
    async def shutdown(self):
        """Shutdown all data sources"""
        logger.info("Shutting down Unified Data Manager")
        
        for name, source in self.sources.items():
            try:
                await source.disconnect()
                logger.info(f"Disconnected from data source: {name}")
            except Exception as e:
                logger.error(f"Error disconnecting from {name}: {e}")
    
    async def get_guest_data(self, guest_ids: List[str] = None, sources: List[str] = None, **kwargs) -> List[DataRecord]:
        """Get unified guest data from optimal sources"""
        start_time = datetime.utcnow()
        
        # Check cache first
        cache_key = f"guest_data_{hash(str(guest_ids))}_{hash(str(sources))}"
        cached = await self._get_cached_data(cache_key)
        if cached:
            self.metrics["cache_hit_rate"] = (self.metrics["cache_hit_rate"] * 9 + 1) / 10
            return cached
        
        # Route query to optimal sources
        query_params = {"guest_ids": guest_ids, **kwargs}
        if sources:
            query_params["preferred_sources"] = sources
        
        routing = self.router.route_guest_query(query_params)
        
        # Execute queries in parallel
        data_tasks = []
        for source_name, source_list in routing.items():
            for source in source_list:
                if source in self.sources:
                    task = asyncio.create_task(source.get_guest_data(guest_ids))
                    data_tasks.append((source_name, task))
        
        # Gather results
        results = await asyncio.gather(*[task for _, task in data_tasks], return_exceptions=True)
        
        # Process results
        data_groups = {}
        for i, (source_name, result) in enumerate(zip([name for name, _ in data_tasks], results)):
            if isinstance(result, Exception):
                logger.error(f"Error from {source_name}: {result}")
                continue
            
            if source_name not in data_groups:
                data_groups[source_name] = []
            data_groups[source_name].extend(result)
        
        # Merge data from multiple sources
        merged_records = await self.merger.merge_guest_data(data_groups)
        
        # Update metrics
        response_time = (datetime.utcnow() - start_time).total_seconds()
        self._update_metrics(response_time, len(merged_records) > 0, data_groups)
        
        # Cache result
        await self._set_cached_data(cache_key, merged_records)
        
        return merged_records
    
    async def get_booking_data(self, booking_ids: List[str] = None, date_range: tuple = None, sources: List[str] = None, **kwargs) -> List[DataRecord]:
        """Get unified booking data from optimal sources"""
        start_time = datetime.utcnow()
        
        cache_key = f"booking_data_{hash(str(booking_ids))}_{hash(str(date_range))}_{hash(str(sources))}"
        cached = await self._get_cached_data(cache_key)
        if cached:
            return cached
        
        query_params = {"booking_ids": booking_ids, "date_range": date_range, **kwargs}
        if sources:
            query_params["preferred_sources"] = sources
        
        routing = self.router.route_booking_query(query_params)
        
        # Execute queries
        data_tasks = []
        for source_name, source_list in routing.items():
            for source in source_list:
                if source in self.sources:
                    task = asyncio.create_task(source.get_booking_data(booking_ids, date_range))
                    data_tasks.append((source_name, task))
        
        results = await asyncio.gather(*[task for _, task in data_tasks], return_exceptions=True)
        
        # Process results
        data_groups = {}
        for i, (source_name, result) in enumerate(zip([name for name, _ in data_tasks], results)):
            if isinstance(result, Exception):
                logger.error(f"Error from {source_name}: {result}")
                continue
            
            if source_name not in data_groups:
                data_groups[source_name] = []
            data_groups[source_name].extend(result)
        
        merged_records = await self.merger.merge_booking_data(data_groups)
        
        response_time = (datetime.utcnow() - start_time).total_seconds()
        self._update_metrics(response_time, len(merged_records) > 0, data_groups)
        await self._set_cached_data(cache_key, merged_records)
        
        return merged_records
    
    async def get_operational_data(self, metrics: List[str] = None, time_range: tuple = None, sources: List[str] = None, **kwargs) -> List[DataRecord]:
        """Get unified operational data from optimal sources"""
        start_time = datetime.utcnow()
        
        cache_key = f"operational_data_{hash(str(metrics))}_{hash(str(time_range))}_{hash(str(sources))}"
        cached = await self._get_cached_data(cache_key)
        if cached:
            return cached
        
        query_params = {"metrics": metrics, "time_range": time_range, **kwargs}
        if sources:
            query_params["preferred_sources"] = sources
        
        routing = self.router.route_operational_query(query_params)
        
        # Execute queries
        data_tasks = []
        for source_name, source_list in routing.items():
            for source in source_list:
                if source in self.sources:
                    task = asyncio.create_task(source.get_operational_data(metrics, time_range))
                    data_tasks.append((source_name, task))
        
        results = await asyncio.gather(*[task for _, task in data_tasks], return_exceptions=True)
        
        # Process results
        data_groups = {}
        for i, (source_name, result) in enumerate(zip([name for name, _ in data_tasks], results)):
            if isinstance(result, Exception):
                logger.error(f"Error from {source_name}: {result}")
                continue
            
            if source_name not in data_groups:
                data_groups[source_name] = []
            data_groups[source_name].extend(result)
        
        merged_records = await self.merger.merge_operational_data(data_groups)
        
        response_time = (datetime.utcnow() - start_time).total_seconds()
        self._update_metrics(response_time, len(merged_records) > 0, data_groups)
        await self._set_cached_data(cache_key, merged_records)
        
        return merged_records
    
    async def get_historical_data(self, entity_type: str, time_range: tuple = None, sources: List[str] = None, **kwargs) -> List[DataRecord]:
        """Get historical data for model training"""
        start_time = datetime.utcnow()
        
        cache_key = f"historical_{entity_type}_{hash(str(time_range))}_{hash(str(sources))}"
        cached = await self._get_cached_data(cache_key)
        if cached:
            return cached
        
        query_params = {"entity_type": entity_type, "time_range": time_range, **kwargs}
        if sources:
            query_params["preferred_sources"] = sources
        
        routing = self.router.route_operational_query(query_params)  # Reuse operational routing
        
        # Execute queries
        data_tasks = []
        for source_name, source_list in routing.items():
            for source in source_list:
                if source in self.sources:
                    task = asyncio.create_task(source.get_historical_data(entity_type, time_range))
                    data_tasks.append((source_name, task))
        
        results = await asyncio.gather(*[task for _, task in data_tasks], return_exceptions=True)
        
        # Process results
        data_groups = {}
        for i, (source_name, result) in enumerate(zip([name for name, _ in data_tasks], results)):
            if isinstance(result, Exception):
                logger.error(f"Error from {source_name}: {result}")
                continue
            
            if source_name not in data_groups:
                data_groups[source_name] = []
            data_groups[source_name].extend(result)
        
        # For historical data, combine all results without merging (they're time-series)
        all_records = []
        for source_name, records in data_groups.items():
            for record in records:
                # Add source tracking
                record.metadata["source_group"] = source_name
                all_records.append(record)
        
        response_time = (datetime.utcnow() - start_time).total_seconds()
        self._update_metrics(response_time, len(all_records) > 0, data_groups)
        await self._set_cached_data(cache_key, all_records)
        
        return all_records
    
    def _update_metrics(self, response_time: float, success: bool, data_groups: Dict[str, List]):
        """Update internal metrics"""
        self.metrics["total_queries"] += 1
        
        # Update average response time
        self.metrics["avg_response_time"] = (
            (self.metrics["avg_response_time"] * (self.metrics["total_queries"] - 1) + response_time) / self.metrics["total_queries"]
        )
        
        # Update source performance
        for source_name in data_groups:
            if source_name not in self.metrics["source_performance"]:
                self.metrics["source_performance"][source_name] = {
                    "requests": 0,
                    "avg_response_time": 0.0,
                    "success_rate": 1.0
                }
            
            perf = self.metrics["source_performance"][source_name]
            perf["requests"] += 1
            perf["avg_response_time"] = (perf["avg_response_time"] * (perf["requests"] - 1) + response_time) / perf["requests"]
            if not success:
                perf["success_rate"] *= 0.99
    
    async def _get_cached_data(self, cache_key: str) -> Optional[Any]:
        """Get cached data if valid"""
        if cache_key not in self.cache:
            return None
        
        cached_time, cached_data = self.cache[cache_key]
        if datetime.utcnow() - cached_time < timedelta(seconds=self.cache_ttl):
            return cached_data
        
        del self.cache[cache_key]
        return None
    
    async def _set_cached_data(self, cache_key: str, data: Any):
        """Cache data with TTL"""
        self.cache[cache_key] = (datetime.utcnow(), data)
        
        # Clean old cache entries periodically
        if len(self.cache) > 1000:  # Simple cache size limit
            await self._cleanup_cache()
    
    async def _cleanup_cache(self):
        """Clean up old cache entries"""
        current_time = datetime.utcnow()
        expired_keys = []
        
        for key, (cached_time, _) in self.cache.items():
            if current_time - cached_time > timedelta(seconds=self.cache_ttl):
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.cache[key]
        
        logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")
    
    async def get_metrics(self) -> Dict[str, Any]:
        """Get comprehensive performance metrics"""
        # Calculate cache hit rate
        if self.metrics["total_queries"] > 0:
            cache_hits = len(self.cache)
            self.metrics["cache_hit_rate"] = cache_hits / self.metrics["total_queries"]
        
        return {
            "unified_manager": self.metrics,
            "sources": {name: source.get_metrics() for name, source in self.sources.items()},
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check of all data sources"""
        health_results = {}
        
        for name, source in self.sources.items():
            try:
                health_results[name] = await source.health_check()
            except Exception as e:
                health_results[name] = {
                    "status": "error",
                    "error": str(e)
                }
        
        # Calculate overall health
        healthy_count = sum(1 for result in health_results.values() if result.get("status") == "healthy")
        overall_status = "healthy" if healthy_count == len(health_results) else "degraded"
        
        return {
            "overall_status": overall_status,
            "sources": health_results,
            "healthy_sources": healthy_count,
            "total_sources": len(health_results),
            "timestamp": datetime.utcnow().isoformat()
        }