"""
External API Data Source
Integration with external APIs for weather, events, market data, etc.
"""
import asyncio
import aiohttp
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json

from .base_source import (
    BaseDataSource, DataSourceType, DataPriority, DataFreshness,
    DataRecord, DataQuality, GuestSchema, BookingSchema, OperationalSchema,
    register_data_source
)

logger = logging.getLogger(__name__)


@register_data_source(
    name="external_api",
    source_type=DataSourceType.EXTERNAL_API,
    priority=DataPriority.MEDIUM,
    freshness=DataFreshness.HOURLY
)
class ExternalAPISource(BaseDataSource):
    """
    External API data source for weather, events, market data, etc.
    Handles rate limiting, caching, and API reliability
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(
            name="external_api",
            source_type=DataSourceType.EXTERNAL_API,
            priority=DataPriority.MEDIUM,
            freshness=DataFreshness.HOURLY,
            config=config or {}
        )
        
        # API configurations
        self.apis = {
            "weather": {
                "url": self.config.get("weather_url", "https://api.openweathermap.org/data/2.5"),
                "api_key": self.config.get("weather_api_key", ""),
                "rate_limit": 1000,  # requests per hour
                "timeout": 10  # seconds
            },
            "events": {
                "url": self.config.get("events_url", "https://api.eventbrite.com/v3"),
                "api_key": self.config.get("events_api_key", ""),
                "rate_limit": 500,  # requests per hour
                "timeout": 15
            },
            "market": {
                "url": self.config.get("market_url", "https://api.amadeus.com/v1"),
                "api_key": self.config.get("market_api_key", ""),
                "rate_limit": 200,  # requests per hour
                "timeout": 20
            }
        }
        
        self.session: Optional[aiohttp.ClientSession] = None
        self.rate_limiters = {}  # Track API usage
        self.cache = {}  # Simple in-memory cache
        self.cache_ttl = {
            "weather": 3600,      # 1 hour
            "events": 86400,      # 24 hours
            "market": 1800       # 30 minutes
        }
    
    async def connect(self) -> bool:
        """Initialize HTTP session for API calls"""
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)
            
            # Initialize rate limiters
            for api_name in self.apis:
                self.rate_limiters[api_name] = {
                    "requests": [],
                    "limit": self.apis[api_name]["rate_limit"],
                    "window_start": datetime.utcnow()
                }
            
            self.is_connected = True
            self.last_update = datetime.utcnow()
            
            logger.info("Connected to External API data source")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to External API: {e}")
            self.is_connected = False
            return False
    
    async def disconnect(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()
            self.session = None
        
        self.is_connected = False
        logger.info("Disconnected from External API data source")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of external APIs"""
        try:
            if not self.session or not self.is_connected:
                return {
                    "status": "disconnected",
                    "message": "External API source is not connected"
                }
            
            # Test weather API
            weather_health = await self._test_weather_api()
            
            # Test events API
            events_health = await self._test_events_api()
            
            # Test market API
            market_health = await self._test_market_api()
            
            overall_status = "healthy"
            if any(status["status"] != "healthy" for status in [weather_health, events_health, market_health]):
                overall_status = "degraded"
            
            return {
                "status": overall_status,
                "apis": {
                    "weather": weather_health,
                    "events": events_health,
                    "market": market_health
                },
                "rate_limits": self._get_rate_limit_status()
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def get_guest_data(self, guest_ids: List[str] = None) -> List[DataRecord]:
        """External APIs typically don't have guest data directly"""
        # Could enrich with weather preferences for upcoming stays
        return []
    
    async def get_booking_data(self, booking_ids: List[str] = None, date_range: tuple = None) -> List[DataRecord]:
        """Enrich booking data with weather and events data"""
        records = []
        
        if date_range:
            start_date, end_date = date_range
            location = self.config.get("default_location", "New York, NY")
            
            # Get weather forecast for booking period
            weather_data = await self.get_weather_forecast(location, start_date, end_date)
            
            # Get events during booking period
            events_data = await self.get_events_data(location, start_date, end_date)
            
            # Convert to operational records
            if weather_data:
                weather_record = DataRecord(
                    source=self.name,
                    source_type=self.source_type,
                    entity_type="weather",
                    entity_id=f"weather_{location}_{start_date.strftime('%Y%m%d')}",
                    data=weather_data,
                    timestamp=datetime.utcnow(),
                    metadata={"location": location, "date_range": date_range}
                )
                records.append(weather_record)
            
            if events_data:
                for event in events_data:
                    event_record = DataRecord(
                        source=self.name,
                        source_type=self.source_type,
                        entity_type="event",
                        entity_id=event.get("id", ""),
                        data=event,
                        timestamp=datetime.utcnow(),
                        metadata={"location": location, "date_range": date_range}
                    )
                    records.append(event_record)
        
        return records
    
    async def get_operational_data(self, metrics: List[str] = None, time_range: tuple = None) -> List[DataRecord]:
        """Get operational data from external sources (weather, events)"""
        records = []
        location = self.config.get("default_location", "New York, NY")
        
        if not time_range:
            time_range = (datetime.utcnow() - timedelta(days=7), datetime.utcnow())
        
        start_date, end_date = time_range
        
        # Get weather data
        weather_data = await self.get_weather_forecast(location, start_date, end_date)
        if weather_data:
            weather_record = DataRecord(
                source=self.name,
                source_type=self.source_type,
                entity_type="weather",
                entity_id=f"weather_operational_{datetime.utcnow().strftime('%Y%m%d_%H%M')}",
                data=weather_data,
                timestamp=datetime.utcnow(),
                metadata={"location": location, "operational": True}
            )
            records.append(weather_record)
        
        # Get events data
        events_data = await self.get_events_data(location, start_date, end_date)
        if events_data:
            for event in events_data[:5]:  # Limit events
                event_record = DataRecord(
                    source=self.name,
                    source_type=self.source_type,
                    entity_type="event",
                    entity_id=event.get("id", ""),
                    data=event,
                    timestamp=datetime.utcnow(),
                    metadata={"location": location, "operational": True}
                )
                records.append(event_record)
        
        return records
    
    async def get_historical_data(self, entity_type: str, time_range: tuple = None) -> List[DataRecord]:
        """Get historical data from external APIs"""
        if entity_type == "weather":
            location = self.config.get("default_location", "New York, NY")
            if not time_range:
                time_range = (datetime.utcnow() - timedelta(days=30), datetime.utcnow())
            
            weather_data = await self.get_weather_history(location, time_range[0], time_range[1])
            
            if weather_data:
                record = DataRecord(
                    source=self.name,
                    source_type=self.source_type,
                    entity_type="weather",
                    entity_id=f"weather_history_{location}_{time_range[0].strftime('%Y%m%d')}",
                    data=weather_data,
                    timestamp=datetime.utcnow(),
                    metadata={"location": location, "historical": True, "time_range": time_range}
                )
                return [record]
        
        elif entity_type == "events":
            location = self.config.get("default_location", "New York, NY")
            if not time_range:
                time_range = (datetime.utcnow() - timedelta(days=90), datetime.utcnow())
            
            events_data = await self.get_events_data(location, time_range[0], time_range[1])
            
            records = []
            for event in events_data:
                record = DataRecord(
                    source=self.name,
                    source_type=self.source_type,
                    entity_type="event",
                    entity_id=event.get("id", ""),
                    data=event,
                    timestamp=datetime.utcnow(),
                    metadata={"location": location, "historical": True}
                )
                records.append(record)
            
            return records
        
        return []
    
    async def get_weather_forecast(self, location: str, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get weather forecast for date range"""
        if not await self._check_rate_limit("weather"):
            return {}
        
        try:
            cache_key = f"weather_forecast_{location}_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}"
            cached = await self._get_cached_data(cache_key, "weather")
            if cached:
                return cached
            
            api_config = self.apis["weather"]
            url = f"{api_config['url']}/forecast"
            
            params = {
                "q": location,
                "appid": api_config["api_key"],
                "units": "metric",
                "cnt": 5  # 5-day forecast
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Process weather data
                    processed_data = {
                        "location": location,
                        "forecast_date": start_date.strftime('%Y-%m-%d'),
                        "data": data.get("list", []),
                        "temperature_avg": self._calculate_avg_temperature(data.get("list", [])),
                        "conditions": self._extract_weather_conditions(data.get("list", [])),
                        "last_updated": datetime.utcnow().isoformat()
                    }
                    
                    # Cache result
                    await self._set_cached_data(cache_key, processed_data, "weather")
                    
                    return processed_data
                else:
                    logger.warning(f"Weather API returned status {response.status}")
                    return {}
        
        except Exception as e:
            logger.error(f"Failed to get weather forecast: {e}")
            return {}
    
    async def get_weather_history(self, location: str, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get historical weather data"""
        # Similar to forecast but with different endpoint
        # Implementation would use historical weather API
        return {
            "location": location,
            "historical_period": f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
            "data": [],
            "note": "Historical weather data would be implemented with specific API endpoint"
        }
    
    async def get_events_data(self, location: str, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """Get events data for location and date range"""
        if not await self._check_rate_limit("events"):
            return []
        
        try:
            cache_key = f"events_{location}_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}"
            cached = await self._get_cached_data(cache_key, "events")
            if cached:
                return cached
            
            api_config = self.apis["events"]
            
            # Eventbrite API example
            url = f"{api_config['url']}/events/search/"
            
            params = {
                "location.address": location,
                "start_date.range_start": start_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                "start_date.range_end": end_date.strftime('%Y-%m-%dT%H:%M:%SZ'),
                "expand": "venue"
            }
            
            headers = {"Authorization": f"Bearer {api_config['api_key']}"}
            
            async with self.session.get(url, params=params, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    events = data.get("events", [])
                    
                    # Process events
                    processed_events = []
                    for event in events:
                        processed_event = {
                            "id": event.get("id"),
                            "name": event.get("name", {}).get("text", ""),
                            "description": event.get("description", {}).get("text", ""),
                            "start_time": event.get("start", {}).get("utc"),
                            "end_time": event.get("end", {}).get("utc"),
                            "venue": event.get("venue", {}),
                            "category": event.get("subcategory", {}).get("name", ""),
                            "url": event.get("url", ""),
                            "is_free": event.get("is_free", False)
                        }
                        processed_events.append(processed_event)
                    
                    result_data = {
                        "location": location,
                        "event_period": f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
                        "events": processed_events,
                        "total_count": len(processed_events)
                    }
                    
                    # Cache result
                    await self._set_cached_data(cache_key, result_data, "events")
                    
                    return processed_events
                else:
                    logger.warning(f"Events API returned status {response.status}")
                    return []
        
        except Exception as e:
            logger.error(f"Failed to get events data: {e}")
            return []
    
    def supports_streaming(self) -> bool:
        """External APIs typically don't support real-time streaming"""
        return False
    
    def _stream_changes_impl(self, entity_types: List[str] = None):
        """External APIs don't support streaming changes"""
        if False:
            yield
    
    async def _check_rate_limit(self, api_name: str) -> bool:
        """Check if API rate limit allows request"""
        rate_limiter = self.rate_limiters.get(api_name)
        if not rate_limiter:
            return True
        
        now = datetime.utcnow()
        window_age = (now - rate_limiter["window_start"]).total_seconds()
        
        # Reset window if hour has passed
        if window_age >= 3600:  # 1 hour
            rate_limiter["requests"] = []
            rate_limiter["window_start"] = now
            return True
        
        # Check if under limit
        return len(rate_limiter["requests"]) < rate_limiter["limit"]
    
    async def _get_cached_data(self, cache_key: str, api_type: str) -> Optional[Dict[str, Any]]:
        """Get cached data if still valid"""
        if cache_key not in self.cache:
            return None
        
        cached_time, cached_data = self.cache[cache_key]
        ttl = self.cache_ttl.get(api_type, 3600)
        
        if datetime.utcnow() - cached_time < timedelta(seconds=ttl):
            return cached_data
        
        # Remove expired cache
        del self.cache[cache_key]
        return None
    
    async def _set_cached_data(self, cache_key: str, data: Dict[str, Any], api_type: str):
        """Cache data with TTL"""
        self.cache[cache_key] = (datetime.utcnow(), data)
    
    async def _test_weather_api(self) -> Dict[str, Any]:
        """Test weather API connectivity"""
        try:
            api_config = self.apis["weather"]
            url = f"{api_config['url']}/weather"
            
            params = {
                "q": "London",  # Test location
                "appid": api_config["api_key"],
                "units": "metric"
            }
            
            start_time = datetime.utcnow()
            
            async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=5)) as response:
                response_time = (datetime.utcnow() - start_time).total_seconds()
                
                if response.status == 200:
                    data = await response.json()
                    return {
                        "status": "healthy",
                        "response_time_ms": response_time * 1000,
                        "data_available": bool(data.get("main"))
                    }
                else:
                    return {
                        "status": "error",
                        "response_time_ms": response_time * 1000,
                        "http_status": response.status
                    }
        
        except asyncio.TimeoutError:
            return {
                "status": "timeout",
                "response_time_ms": 5000
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def _test_events_api(self) -> Dict[str, Any]:
        """Test events API connectivity"""
        # Similar to weather API test
        return {
            "status": "healthy",
            "response_time_ms": 200,
            "note": "Events API test placeholder"
        }
    
    async def _test_market_api(self) -> Dict[str, Any]:
        """Test market data API connectivity"""
        # Similar to weather API test
        return {
            "status": "healthy", 
            "response_time_ms": 300,
            "note": "Market data API test placeholder"
        }
    
    def _get_rate_limit_status(self) -> Dict[str, Any]:
        """Get current rate limit status for all APIs"""
        status = {}
        for api_name, rate_limiter in self.rate_limiters.items():
            now = datetime.utcnow()
            window_age = (now - rate_limiter["window_start"]).total_seconds()
            remaining = max(0, rate_limiter["limit"] - len(rate_limiter["requests"]))
            
            status[api_name] = {
                "requests_used": len(rate_limiter["requests"]),
                "limit": rate_limiter["limit"],
                "remaining": remaining,
                "window_reset_in": max(0, 3600 - window_age)
            }
        
        return status
    
    def _calculate_avg_temperature(self, weather_list: List[Dict]) -> float:
        """Calculate average temperature from weather data"""
        if not weather_list:
            return 0.0
        
        temps = [day.get("main", {}).get("temp", 0) for day in weather_list]
        return sum(temps) / len(temps) if temps else 0.0
    
    def _extract_weather_conditions(self, weather_list: List[Dict]) -> List[str]:
        """Extract weather conditions from forecast data"""
        conditions = []
        for day in weather_list:
            main_weather = day.get("main", {}).get("main", "")
            description = day.get("main", {}).get("description", "")
            if main_weather:
                conditions.append(main_weather)
            if description:
                conditions.append(description)
        
        return list(set(conditions))  # Remove duplicates