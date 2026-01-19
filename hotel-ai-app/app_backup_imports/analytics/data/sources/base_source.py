"""
Data Sources Base Module
Abstract interfaces and base classes for multi-source data ingestion
"""
import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from enum import Enum
import json

logger = logging.getLogger(__name__)


class DataSourceType(Enum):
    """Types of data sources"""
    KNOWLEDGE_GRAPH = "knowledge_graph"
    TRANSACTIONAL_DB = "transactional_db"
    EXTERNAL_API = "external_api"
    FILE_IMPORT = "file_import"
    STREAMING = "streaming"
    MESSAGE_QUEUE = "message_queue"


class DataFreshness(Enum):
    """Data freshness requirements"""
    REAL_TIME = "real_time"          # < 1 second
    NEAR_REAL_TIME = "near_real_time"  # < 5 seconds
    MINUTELY = "minutely"            # < 1 minute
    HOURLY = "hourly"                # < 1 hour
    DAILY = "daily"                  # < 24 hours
    WEEKLY = "weekly"                 # < 7 days


class DataPriority(Enum):
    """Data source priority for conflict resolution"""
    CRITICAL = 1    # Transactional real-time data
    HIGH = 2         # Recently updated knowledge graph data
    MEDIUM = 3       # External API data
    LOW = 4          # File imports and cached data


class DataQuality:
    """Data quality metrics"""
    def __init__(self, completeness: float, accuracy: float, freshness: float, consistency: float):
        self.completeness = completeness  # 0-1, percentage of expected fields
        self.accuracy = accuracy          # 0-1, confidence in data correctness
        self.freshness = freshness        # 0-1, how recent is the data
        self.consistency = consistency      # 0-1, consistency with other sources
        self.overall_score = (completeness + accuracy + freshness + consistency) / 4
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "completeness": self.completeness,
            "accuracy": self.accuracy,
            "freshness": self.freshness,
            "consistency": self.consistency,
            "overall_score": self.overall_score
        }


class DataRecord:
    """Standardized data record format"""
    def __init__(
        self,
        source: str,
        source_type: DataSourceType,
        entity_type: str,
        entity_id: str,
        data: Dict[str, Any],
        timestamp: datetime,
        quality: Optional[DataQuality] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.source = source
        self.source_type = source_type
        self.entity_type = entity_type
        self.entity_id = entity_id
        self.data = data
        self.timestamp = timestamp
        self.quality = quality
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            "source": self.source,
            "source_type": self.source_type.value,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "data": self.data,
            "timestamp": self.timestamp.isoformat(),
            "quality": self.quality.to_dict() if self.quality else None,
            "metadata": self.metadata
        }
    
    def __repr__(self) -> str:
        return f"DataRecord({self.entity_type}:{self.entity_id} from {self.source})"


class BaseDataSource(ABC):
    """Abstract base class for all data sources"""
    
    def __init__(
        self,
        name: str,
        source_type: DataSourceType,
        priority: DataPriority,
        freshness_requirement: DataFreshness,
        config: Dict[str, Any] = None
    ):
        self.name = name
        self.source_type = source_type
        self.priority = priority
        self.freshness_requirement = freshness_requirement
        self.config = config or {}
        self.is_connected = False
        self.last_update = None
        self.error_count = 0
        self.request_count = 0
        
        # Performance metrics
        self.metrics = {
            "avg_response_time": 0.0,
            "success_rate": 1.0,
            "total_requests": 0,
            "cache_hit_rate": 0.0,
            "data_volume_mb": 0.0
        }
    
    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to data source"""
        pass
    
    @abstractmethod
    async def disconnect(self):
        """Close connection to data source"""
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """Check health and availability of data source"""
        pass
    
    @abstractmethod
    async def get_guest_data(self, guest_ids: List[str] = None) -> List[DataRecord]:
        """Retrieve guest data from source"""
        pass
    
    @abstractmethod
    async def get_booking_data(self, booking_ids: List[str] = None, date_range: tuple = None) -> List[DataRecord]:
        """Retrieve booking data from source"""
        pass
    
    @abstractmethod
    async def get_operational_data(self, metrics: List[str] = None, time_range: tuple = None) -> List[DataRecord]:
        """Retrieve operational data from source"""
        pass
    
    async def get_historical_data(self, entity_type: str, time_range: tuple = None) -> List[DataRecord]:
        """Retrieve historical data for training/analysis"""
        pass
    
    async def stream_changes(self, entity_types: List[str] = None):
        """Stream real-time changes from source (if supported)"""
        if not self.supports_streaming():
            logger.warning(f"Source {self.name} does not support streaming")
            return
        
        async for change in self._stream_changes_impl(entity_types):
            yield change
    
    def supports_streaming(self) -> bool:
        """Check if source supports real-time streaming"""
        return False
    
    async def update_metrics(self, response_time: float, success: bool, data_size_kb: float = 0):
        """Update performance metrics"""
        self.request_count += 1
        
        if not success:
            self.error_count += 1
        
        # Update rolling averages
        self.metrics["total_requests"] = self.request_count
        self.metrics["avg_response_time"] = (
            (self.metrics["avg_response_time"] * (self.request_count - 1) + response_time) / self.request_count
        )
        self.metrics["success_rate"] = 1.0 - (self.error_count / self.request_count)
        self.metrics["data_volume_mb"] += data_size_kb / 1024
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        return {
            "name": self.name,
            "type": self.source_type.value,
            "priority": self.priority.value,
            "connected": self.is_connected,
            "last_update": self.last_update.isoformat() if self.last_update else None,
            "performance": self.metrics,
            "uptime_percentage": 100.0 * (1.0 - self.error_count / max(self.request_count, 1))
        }
    
    @abstractmethod
    def _stream_changes_impl(self, entity_types: List[str] = None):
        """Implementation of streaming changes"""
        pass
    
    def calculate_freshness_score(self, timestamp: datetime) -> float:
        """Calculate freshness score based on timestamp and requirement"""
        if not timestamp:
            return 0.0
        
        age = datetime.utcnow() - timestamp
        
        freshness_requirements = {
            DataFreshness.REAL_TIME: timedelta(seconds=1),
            DataFreshness.NEAR_REAL_TIME: timedelta(seconds=5),
            DataFreshness.MINUTELY: timedelta(minutes=1),
            DataFreshness.HOURLY: timedelta(hours=1),
            DataFreshness.DAILY: timedelta(hours=24),
            DataFreshness.WEEKLY: timedelta(days=7)
        }
        
        max_age = freshness_requirements[self.freshness_requirement]
        if age >= max_age:
            return 0.0
        
        # Linear decay from 1.0 to 0.0
        return max(0.0, 1.0 - (age.total_seconds() / max_age.total_seconds()))
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.name}, {self.source_type.value})"


class DataSourceRegistry:
    """Registry for managing data sources"""
    
    def __init__(self):
        self.sources: Dict[str, BaseDataSource] = {}
        self.type_mapping: Dict[DataSourceType, List[BaseDataSource]] = {
            source_type: [] for source_type in DataSourceType
        }
    
    def register(self, source: BaseDataSource):
        """Register a data source"""
        self.sources[source.name] = source
        self.type_mapping[source.source_type].append(source)
        logger.info(f"Registered data source: {source.name} ({source.source_type.value})")
    
    def get_source(self, name: str) -> Optional[BaseDataSource]:
        """Get data source by name"""
        return self.sources.get(name)
    
    def get_sources_by_type(self, source_type: DataSourceType) -> List[BaseDataSource]:
        """Get all sources of a specific type"""
        return self.type_mapping.get(source_type, [])
    
    def get_all_sources(self) -> List[BaseDataSource]:
        """Get all registered sources"""
        return list(self.sources.values())
    
    async def connect_all(self) -> Dict[str, bool]:
        """Connect all registered sources"""
        results = {}
        for name, source in self.sources.items():
            try:
                success = await source.connect()
                results[name] = success
                if success:
                    logger.info(f"Connected to data source: {name}")
                else:
                    logger.error(f"Failed to connect to data source: {name}")
            except Exception as e:
                logger.error(f"Error connecting to {name}: {e}")
                results[name] = False
        return results
    
    async def disconnect_all(self):
        """Disconnect all registered sources"""
        for name, source in self.sources.items():
            try:
                await source.disconnect()
                logger.info(f"Disconnected from data source: {name}")
            except Exception as e:
                logger.error(f"Error disconnecting from {name}: {e}")
    
    async def health_check_all(self) -> Dict[str, Dict[str, Any]]:
        """Health check all sources"""
        results = {}
        for name, source in self.sources.items():
            try:
                results[name] = await source.health_check()
            except Exception as e:
                results[name] = {
                    "status": "error",
                    "error": str(e)
                }
        return results


# Global registry instance
data_source_registry = DataSourceRegistry()


# Decorator for easy source registration
def register_data_source(
    name: str,
    source_type: DataSourceType,
    priority: DataPriority,
    freshness: DataFreshness,
    config: Dict[str, Any] = None
):
    """Decorator to register data sources"""
    def decorator(cls):
        async def init_wrapper():
            instance = cls(config=config or {})
            instance.name = name
            instance.source_type = source_type
            instance.priority = priority
            instance.freshness_requirement = freshness
            return instance
        
        cls.create = init_wrapper
        data_source_registry.register(cls())
        return cls
    
    return decorator


# Standardized data schemas for consistency
class GuestSchema:
    """Guest data schema"""
    REQUIRED_FIELDS = ["guest_id", "name", "email"]
    OPTIONAL_FIELDS = ["phone", "loyalty_tier", "preferences", "total_stays", "total_revenue"]
    
    @staticmethod
    def validate(data: Dict[str, Any]) -> DataQuality:
        """Validate guest data against schema"""
        required_present = sum(1 for field in GuestSchema.REQUIRED_FIELDS if field in data)
        completeness = required_present / len(GuestSchema.REQUIRED_FIELDS)
        
        # Basic accuracy checks
        accuracy = 1.0
        if "email" in data and "@" not in data["email"]:
            accuracy -= 0.5
        
        # Freshness based on timestamp
        freshness = 1.0  # Would be calculated based on data age
        
        return DataQuality(
            completeness=completeness,
            accuracy=accuracy,
            freshness=freshness,
            consistency=1.0  # Would check against other sources
        )


class BookingSchema:
    """Booking data schema"""
    REQUIRED_FIELDS = ["booking_id", "guest_id", "check_in", "check_out"]
    OPTIONAL_FIELDS = ["room_number", "room_type", "status", "total_amount"]
    
    @staticmethod
    def validate(data: Dict[str, Any]) -> DataQuality:
        """Validate booking data against schema"""
        required_present = sum(1 for field in BookingSchema.REQUIRED_FIELDS if field in data)
        completeness = required_present / len(BookingSchema.REQUIRED_FIELDS)
        
        accuracy = 1.0
        if "total_amount" in data and data["total_amount"] < 0:
            accuracy -= 0.3
        
        return DataQuality(
            completeness=completeness,
            accuracy=accuracy,
            freshness=1.0,
            consistency=1.0
        )


class OperationalSchema:
    """Operational data schema"""
    REQUIRED_FIELDS = ["timestamp", "metric_name", "metric_value"]
    OPTIONAL_FIELDS = ["unit", "tags", "source_system"]
    
    @staticmethod
    def validate(data: Dict[str, Any]) -> DataQuality:
        """Validate operational data against schema"""
        required_present = sum(1 for field in OperationalSchema.REQUIRED_FIELDS if field in data)
        completeness = required_present / len(OperationalSchema.REQUIRED_FIELDS)
        
        return DataQuality(
            completeness=completeness,
            accuracy=1.0,
            freshness=1.0,
            consistency=1.0
        )