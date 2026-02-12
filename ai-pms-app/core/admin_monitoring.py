# ai-pms-app/core/admin_monitoring.py
"""
Admin Monitoring and Metrics System
Comprehensive monitoring for admin operations, system health, and performance
"""

import logging
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timedelta
from enum import Enum
import json
import asyncio
import psutil
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pydantic import BaseModel

from .config import settings
from .redis_manager import redis_manager
from .neo4j_ogm import neo4j_ogm_manager as neo4j_manager
from .event_bus import event_bus

logger = logging.getLogger(__name__)


class MetricType(str, Enum):
    """Metric types"""
    
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"


class AlertLevel(str, Enum):
    """Alert severity levels"""
    
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class HealthStatus(str, Enum):
    """System health status"""
    
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    CRITICAL = "critical"


class AdminMetric(BaseModel):
    """Admin metric data model"""
    
    metric_id: str
    name: str
    value: Union[int, float, str]
    metric_type: MetricType
    category: str
    tags: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    source: str = "admin_system"
    description: Optional[str] = None


class AdminAlert(BaseModel):
    """Admin alert data model"""
    
    alert_id: str
    level: AlertLevel
    title: str
    message: str
    category: str
    source: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class HealthCheckResult(BaseModel):
    """Health check result"""
    
    component: str
    status: HealthStatus
    response_time_ms: float
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)


class SystemMetrics(BaseModel):
    """System metrics snapshot"""
    
    timestamp: datetime = field(default_factory=datetime.utcnow)
    cpu_usage_percent: float
    memory_usage_percent: float
    memory_available_gb: float
    disk_usage_percent: float
    disk_available_gb: float
    active_connections: int
    load_average: List[float]
    uptime_seconds: float


class ApplicationMetrics(BaseModel):
    """Application-specific metrics"""
    
    timestamp: datetime = field(default_factory=datetime.utcnow)
    active_sessions: int
    active_agents: int
    requests_per_minute: float
    error_rate_percent: float
    avg_response_time_ms: float
    cache_hit_rate_percent: float
    database_connections: int
    queue_size: int


@dataclass
class MetricCollection:
    """In-memory metric collection for fast access"""
    
    counters: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    gauges: Dict[str, float] = field(default_factory=lambda: defaultdict(float))
    histograms: Dict[str, deque] = field(default_factory=lambda: defaultdict(lambda: deque(maxlen=1000)))
    timers: Dict[str, deque] = field(default_factory=lambda: defaultdict(lambda: deque(maxlen=1000)))


class AdminMonitoringSystem:
    """
    Comprehensive admin monitoring system with metrics collection,
    health checks, alerting, and performance monitoring
    """
    
    def __init__(self):
        self.redis_manager = redis_manager
        self.neo4j_manager = neo4j_manager
        self.metrics_collection = MetricCollection()
        self.alert_thresholds = self._get_default_thresholds()
        self.health_checks = {}
        self.alert_handlers = []
        self.monitoring_active = False
        self.collection_interval = 30  # seconds
        self.retention_days = settings.PROD_METRICS_RETENTION_DAYS
        
    async def initialize(self):
        """Initialize the monitoring system"""
        try:
            # Register default health checks
            await self._register_default_health_checks()
            
            # Start monitoring background tasks
            self.monitoring_active = True
            asyncio.create_task(self._monitoring_loop())
            
            logger.info("Admin monitoring system initialized")
        except Exception as e:
            logger.error(f"Failed to initialize monitoring system: {e}")
            raise
    
    # ==================== METRICS COLLECTION ====================
    
    async def increment_counter(
        self,
        name: str,
        value: int = 1,
        category: str = "general",
        tags: Optional[Dict[str, str]] = None
    ):
        """Increment a counter metric"""
        try:
            self.metrics_collection.counters[name] += value
            
            metric = AdminMetric(
                metric_id=str(time.time()),
                name=name,
                value=self.metrics_collection.counters[name],
                metric_type=MetricType.COUNTER,
                category=category,
                tags=tags or {}
            )
            
            await self._store_metric(metric)
            
        except Exception as e:
            logger.error(f"Failed to increment counter '{name}': {e}")
    
    async def set_gauge(
        self,
        name: str,
        value: float,
        category: str = "general",
        tags: Optional[Dict[str, str]] = None
    ):
        """Set a gauge metric value"""
        try:
            self.metrics_collection.gauges[name] = value
            
            metric = AdminMetric(
                metric_id=str(time.time()),
                name=name,
                value=value,
                metric_type=MetricType.GAUGE,
                category=category,
                tags=tags or {}
            )
            
            await self._store_metric(metric)
            
        except Exception as e:
            logger.error(f"Failed to set gauge '{name}': {e}")
    
    async def record_histogram(
        self,
        name: str,
        value: float,
        category: str = "general",
        tags: Optional[Dict[str, str]] = None
    ):
        """Record a histogram value"""
        try:
            self.metrics_collection.histograms[name].append(value)
            
            metric = AdminMetric(
                metric_id=str(time.time()),
                name=name,
                value=value,
                metric_type=MetricType.HISTOGRAM,
                category=category,
                tags=tags or {}
            )
            
            await self._store_metric(metric)
            
        except Exception as e:
            logger.error(f"Failed to record histogram '{name}': {e}")
    
    async def record_timer(
        self,
        name: str,
        duration_ms: float,
        category: str = "general",
        tags: Optional[Dict[str, str]] = None
    ):
        """Record a timer value"""
        try:
            self.metrics_collection.timers[name].append(duration_ms)
            
            metric = AdminMetric(
                metric_id=str(time.time()),
                name=name,
                value=duration_ms,
                metric_type=MetricType.TIMER,
                category=category,
                tags=tags or {}
            )
            
            await self._store_metric(metric)
            
        except Exception as e:
            logger.error(f"Failed to record timer '{name}': {e}")
    
    # ==================== HEALTH CHECKS ====================
    
    async def register_health_check(
        self,
        component: str,
        check_func: callable,
        timeout_seconds: int = 30
    ):
        """Register a health check for a component"""
        try:
            self.health_checks[component] = {
                "check_func": check_func,
                "timeout": timeout_seconds,
                "last_result": None,
                "last_check": None
            }
            logger.info(f"Registered health check for component: {component}")
        except Exception as e:
            logger.error(f"Failed to register health check for {component}: {e}")
    
    async def check_health(self, component: Optional[str] = None) -> Dict[str, Any]:
        """Perform health checks"""
        try:
            results = {}
            components_to_check = [component] if component else list(self.health_checks.keys())
            
            for comp in components_to_check:
                if comp in self.health_checks:
                    result = await self._perform_health_check(comp)
                    results[comp] = result
            
            # Calculate overall system health
            overall_status = self._calculate_overall_health(results)
            
            return {
                "overall_status": overall_status,
                "checked_components": list(results.keys()),
                "components": results,
                "timestamp": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "overall_status": HealthStatus.UNHEALTHY,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }
    
    # ==================== ALERTS ====================
    
    async def create_alert(
        self,
        level: AlertLevel,
        title: str,
        message: str,
        category: str = "general",
        source: str = "admin_system",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create an alert"""
        try:
            alert = AdminAlert(
                alert_id=str(time.time()),
                level=level,
                title=title,
                message=message,
                category=category,
                source=source,
                metadata=metadata or {}
            )
            
            # Store alert
            await self._store_alert(alert)
            
            # Trigger alert handlers
            await self._trigger_alert_handlers(alert)
            
            logger.warning(f"Alert created: [{level.value}] {title}")
            
            return {
                "success": True,
                "alert_id": alert.alert_id,
                "level": level.value,
                "created_at": alert.timestamp.isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Failed to create alert: {e}")
            return {"success": False, "error": str(e)}
    
    async def resolve_alert(self, alert_id: str) -> Dict[str, Any]:
        """Resolve an alert"""
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (a:AdminAlert {alert_id: $alert_id})
                    SET a.resolved = true, a.resolved_at = $resolved_at
                    RETURN a
                """
                
                result = await session.run(query, {
                    "alert_id": alert_id,
                    "resolved_at": datetime.utcnow()
                })
                record = await result.single()
                
                if record:
                    return {"success": True, "resolved_at": record["a"]["resolved_at"]}
                else:
                    return {"success": False, "error": "Alert not found"}
                    
        except Exception as e:
            logger.error(f"Failed to resolve alert {alert_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_alerts(
        self,
        level: Optional[AlertLevel] = None,
        resolved: Optional[bool] = None,
        category: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Get alerts with filtering"""
        try:
            # Build query parameters
            query_params = {}
            where_clauses = []
            
            if level:
                where_clauses.append("a.level = $level")
                query_params["level"] = level.value
            
            if resolved is not None:
                where_clauses.append("a.resolved = $resolved")
                query_params["resolved"] = resolved
            
            if category:
                where_clauses.append("a.category = $category")
                query_params["category"] = category
            
            where_clause = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
            
            query = f"""
                MATCH (a:AdminAlert)
                {where_clause}
                RETURN a
                ORDER BY a.timestamp DESC
                SKIP $offset
                LIMIT $limit
            """
            
            query_params.update({"offset": offset, "limit": limit})
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query, query_params)
                records = await result.data()
                
                alerts = [dict(record["a"]) for record in records]
            
            return {
                "success": True,
                "alerts": alerts,
                "filters": {
                    "level": level.value if level else None,
                    "resolved": resolved,
                    "category": category
                },
                "limit": limit,
                "offset": offset,
            }
            
        except Exception as e:
            logger.error(f"Failed to get alerts: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== METRICS QUERIES ====================
    
    async def get_metrics_summary(
        self,
        category: Optional[str] = None,
        time_range: str = "1h"  # 1h, 24h, 7d, 30d
    ) -> Dict[str, Any]:
        """Get metrics summary"""
        try:
            # Calculate time range
            end_time = datetime.utcnow()
            if time_range == "1h":
                start_time = end_time - timedelta(hours=1)
            elif time_range == "24h":
                start_time = end_time - timedelta(days=1)
            elif time_range == "7d":
                start_time = end_time - timedelta(days=7)
            elif time_range == "30d":
                start_time = end_time - timedelta(days=30)
            else:
                start_time = end_time - timedelta(hours=1)
            
            # Get current snapshot from memory
            snapshot = {
                "counters": dict(self.metrics_collection.counters),
                "gauges": dict(self.metrics_collection.gauges),
                "histograms": {},
                "timers": {}
            }
            
            # Calculate histogram statistics
            for name, values in self.metrics_collection.histograms.items():
                if values:
                    values_list = list(values)
                    snapshot["histograms"][name] = {
                        "count": len(values_list),
                        "min": min(values_list),
                        "max": max(values_list),
                        "avg": sum(values_list) / len(values_list),
                        "recent": values_list[-10:] if len(values_list) >= 10 else values_list
                    }
            
            # Calculate timer statistics
            for name, values in self.metrics_collection.timers.items():
                if values:
                    values_list = list(values)
                    snapshot["timers"][name] = {
                        "count": len(values_list),
                        "min": min(values_list),
                        "max": max(values_list),
                        "avg": sum(values_list) / len(values_list),
                        "p95": self._calculate_percentile(values_list, 95),
                        "p99": self._calculate_percentile(values_list, 99),
                        "recent": values_list[-10:] if len(values_list) >= 10 else values_list
                    }
            
            return {
                "success": True,
                "time_range": time_range,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "metrics": snapshot,
                "collection_timestamp": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Failed to get metrics summary: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_system_metrics(self) -> SystemMetrics:
        """Get system-level metrics"""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            load_avg = list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else [0.0, 0.0, 0.0]
            
            # Memory metrics
            memory = psutil.virtual_memory()
            memory_available_gb = memory.available / (1024**3)
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            disk_available_gb = disk.free / (1024**3)
            
            # Network connections
            connections = len(psutil.net_connections())
            
            # System uptime
            uptime = time.time() - psutil.boot_time()
            
            return SystemMetrics(
                cpu_usage_percent=cpu_percent,
                memory_usage_percent=memory.percent,
                memory_available_gb=memory_available_gb,
                disk_usage_percent=disk.percent,
                disk_available_gb=disk_available_gb,
                active_connections=connections,
                load_average=load_avg,
                uptime_seconds=uptime
            )
            
        except Exception as e:
            logger.error(f"Failed to get system metrics: {e}")
            raise
    
    async def get_application_metrics(self) -> ApplicationMetrics:
        """Get application-level metrics"""
        try:
            # Get active sessions count
            active_sessions = await self._get_active_sessions_count()
            
            # Get active agents count
            active_agents = self.metrics_collection.counters.get("agents.active", 0)
            
            # Calculate requests per minute
            requests_per_min = self.metrics_collection.counters.get("requests.total", 0) / 60
            
            # Get error rate
            total_requests = self.metrics_collection.counters.get("requests.total", 0)
            error_requests = self.metrics_collection.counters.get("requests.errors", 0)
            error_rate = (error_requests / total_requests * 100) if total_requests > 0 else 0
            
            # Get average response time
            response_times = list(self.metrics_collection.timers.get("http.response_time", []))
            avg_response_time = sum(response_times) / len(response_times) if response_times else 0
            
            # Get cache hit rate
            cache_hits = self.metrics_collection.counters.get("cache.hits", 0)
            cache_misses = self.metrics_collection.counters.get("cache.misses", 0)
            cache_total = cache_hits + cache_misses
            cache_hit_rate = (cache_hits / cache_total * 100) if cache_total > 0 else 0
            
            return ApplicationMetrics(
                active_sessions=active_sessions,
                active_agents=active_agents,
                requests_per_minute=requests_per_min,
                error_rate_percent=error_rate,
                avg_response_time_ms=avg_response_time,
                cache_hit_rate_percent=cache_hit_rate,
                database_connections=0,  # TODO: Implement database connection monitoring
                queue_size=0,  # TODO: Implement queue monitoring
            )
            
        except Exception as e:
            logger.error(f"Failed to get application metrics: {e}")
            raise
    
    # ==================== PRIVATE METHODS ====================
    
    async def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.monitoring_active:
            try:
                # Collect system metrics
                system_metrics = await self.get_system_metrics()
                await self.set_gauge("system.cpu_usage", system_metrics.cpu_usage_percent, "system")
                await self.set_gauge("system.memory_usage", system_metrics.memory_usage_percent, "system")
                await self.set_gauge("system.disk_usage", system_metrics.disk_usage_percent, "system")
                
                # Collect application metrics
                app_metrics = await self.get_application_metrics()
                await self.set_gauge("app.active_sessions", app_metrics.active_sessions, "application")
                await self.set_gauge("app.active_agents", app_metrics.active_agents, "application")
                await self.set_gauge("app.error_rate", app_metrics.error_rate_percent, "application")
                
                # Perform health checks
                await self.check_health()
                
                # Check alert thresholds
                await self._check_alert_thresholds()
                
                # Wait before next collection
                await asyncio.sleep(self.collection_interval)
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(self.collection_interval)
    
    async def _store_metric(self, metric: AdminMetric):
        """Store metric in Redis and database"""
        try:
            # Store in Redis for real-time access
            redis_key = f"metric:{metric.category}:{metric.name}"
            await self.redis_manager.setex(redis_key, 3600, json.dumps(metric.model_dump()))
            
            # Store in Neo4j for historical data
            async with self.neo4j_manager.get_session() as session:
                query = """
                    CREATE (m:AdminMetric)
                    SET m += $metric_data
                """
                
                await session.run(query, {
                    "metric_data": metric.model_dump()
                })
                
        except Exception as e:
            logger.error(f"Failed to store metric: {e}")
    
    async def _store_alert(self, alert: AdminAlert):
        """Store alert in database"""
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    CREATE (a:AdminAlert)
                    SET a += $alert_data
                """
                
                await session.run(query, {
                    "alert_data": alert.model_dump()
                })
                
            # Store in Redis for quick access
            redis_key = f"alert:{alert.alert_id}"
            await self.redis_manager.setex(redis_key, 86400 * 7, json.dumps(alert.model_dump()))
            
        except Exception as e:
            logger.error(f"Failed to store alert: {e}")
    
    async def _perform_health_check(self, component: str) -> HealthCheckResult:
        """Perform health check for a component"""
        try:
            health_config = self.health_checks[component]
            start_time = time.time()
            
            # Execute health check with timeout
            result = await asyncio.wait_for(
                health_config["check_func"](),
                timeout=health_config["timeout"]
            )
            
            response_time = (time.time() - start_time) * 1000
            
            # Update last check info
            health_config["last_result"] = result
            health_config["last_check"] = datetime.utcnow()
            
            return HealthCheckResult(
                component=component,
                status=result.get("status", HealthStatus.HEALTHY),
                response_time_ms=response_time,
                message=result.get("message", "Health check passed"),
                details=result.get("details", {})
            )
            
        except asyncio.TimeoutError:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNHEALTHY,
                response_time_ms=health_config["timeout"] * 1000,
                message="Health check timed out"
            )
        except Exception as e:
            return HealthCheckResult(
                component=component,
                status=HealthStatus.UNHEALTHY,
                response_time_ms=0,
                message=f"Health check failed: {str(e)}"
            )
    
    def _calculate_overall_health(self, results: Dict[str, HealthCheckResult]) -> HealthStatus:
        """Calculate overall system health from component results"""
        if not results:
            return HealthStatus.UNHEALTHY
        
        statuses = [result.status for result in results.values()]
        
        if any(status == HealthStatus.CRITICAL for status in statuses):
            return HealthStatus.CRITICAL
        elif any(status == HealthStatus.UNHEALTHY for status in statuses):
            return HealthStatus.UNHEALTHY
        elif any(status == HealthStatus.DEGRADED for status in statuses):
            return HealthStatus.DEGRADED
        else:
            return HealthStatus.HEALTHY
    
    async def _check_alert_thresholds(self):
        """Check metrics against alert thresholds"""
        try:
            # CPU usage alert
            cpu_usage = self.metrics_collection.gauges.get("system.cpu_usage", 0)
            if cpu_usage > self.alert_thresholds["cpu_warning"]:
                await self.create_alert(
                    level=AlertLevel.WARNING if cpu_usage < self.alert_thresholds["cpu_critical"] else AlertLevel.CRITICAL,
                    title="High CPU Usage",
                    message=f"CPU usage is {cpu_usage:.1f}%",
                    category="system",
                    metadata={"cpu_usage": cpu_usage}
                )
            
            # Memory usage alert
            memory_usage = self.metrics_collection.gauges.get("system.memory_usage", 0)
            if memory_usage > self.alert_thresholds["memory_warning"]:
                await self.create_alert(
                    level=AlertLevel.WARNING if memory_usage < self.alert_thresholds["memory_critical"] else AlertLevel.CRITICAL,
                    title="High Memory Usage",
                    message=f"Memory usage is {memory_usage:.1f}%",
                    category="system",
                    metadata={"memory_usage": memory_usage}
                )
            
            # Error rate alert
            total_requests = self.metrics_collection.counters.get("requests.total", 0)
            error_requests = self.metrics_collection.counters.get("requests.errors", 0)
            if total_requests > 0:
                error_rate = (error_requests / total_requests) * 100
                if error_rate > self.alert_thresholds["error_rate_warning"]:
                    await self.create_alert(
                        level=AlertLevel.WARNING if error_rate < self.alert_thresholds["error_rate_critical"] else AlertLevel.CRITICAL,
                        title="High Error Rate",
                        message=f"Error rate is {error_rate:.1f}%",
                        category="application",
                        metadata={"error_rate": error_rate, "total_requests": total_requests}
                    )
            
        except Exception as e:
            logger.error(f"Failed to check alert thresholds: {e}")
    
    async def _trigger_alert_handlers(self, alert: AdminAlert):
        """Trigger alert handlers"""
        try:
            # Log alert
            logger.warning(f"ALERT: [{alert.level.value.upper()}] {alert.title}: {alert.message}")
            
            # Store in alert queue for processing
            alert_queue_key = f"alert_queue:{alert.category}"
            await self.redis_manager.lpush(alert_queue_key, json.dumps(alert.model_dump()))
            
            # In production, integrate with:
            # - Email notifications
            # - Slack/Discord webhooks
            # - PagerDuty
            # - SMS notifications
            
        except Exception as e:
            logger.error(f"Failed to trigger alert handlers: {e}")
    
    async def _get_active_sessions_count(self) -> int:
        """Get count of active admin sessions"""
        try:
            pattern = "session:*"
            keys = await self.redis_manager.keys(pattern)
            active_count = 0
            
            for key in keys:
                cached = await self.redis_manager.get(key)
                if cached:
                    session_data = json.loads(cached)
                    if session_data.get("is_active") and datetime.fromisoformat(session_data["expires_at"]) > datetime.utcnow():
                        active_count += 1
            
            return active_count
            
        except Exception as e:
            logger.error(f"Failed to get active sessions count: {e}")
            return 0
    
    def _calculate_percentile(self, values: List[float], percentile: int) -> float:
        """Calculate percentile of values"""
        if not values:
            return 0.0
        
        sorted_values = sorted(values)
        index = int((percentile / 100) * len(sorted_values))
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    def _get_default_thresholds(self) -> Dict[str, float]:
        """Get default alert thresholds"""
        return {
            "cpu_warning": 80.0,
            "cpu_critical": 95.0,
            "memory_warning": 85.0,
            "memory_critical": 95.0,
            "disk_warning": 80.0,
            "disk_critical": 95.0,
            "error_rate_warning": 5.0,
            "error_rate_critical": 15.0,
            "response_time_warning": 1000.0,  # ms
            "response_time_critical": 5000.0,  # ms
        }
    
    async def _register_default_health_checks(self):
        """Register default health checks"""
        
        # Database health check
        async def check_database():
            try:
                async with self.neo4j_manager.get_session() as session:
                    result = await session.run("RETURN 1 as test")
                    await result.single()
                    return {
                        "status": HealthStatus.HEALTHY,
                        "message": "Database connection successful"
                    }
            except Exception as e:
                return {
                    "status": HealthStatus.UNHEALTHY,
                    "message": f"Database connection failed: {str(e)}"
                }
        
        await self.register_health_check("database", check_database)
        
        # Redis health check
        async def check_redis():
            try:
                await self.redis_manager.ping()
                return {
                    "status": HealthStatus.HEALTHY,
                    "message": "Redis connection successful"
                }
            except Exception as e:
                return {
                    "status": HealthStatus.UNHEALTHY,
                    "message": f"Redis connection failed: {str(e)}"
                }
        
        await self.register_health_check("redis", check_redis)
        
        # Event bus health check
        async def check_event_bus():
            try:
                # Try to publish a test event
                await event_bus.publish_system_health_check("admin_monitoring", "ok")
                return {
                    "status": HealthStatus.HEALTHY,
                    "message": "Event bus operational"
                }
            except Exception as e:
                return {
                    "status": HealthStatus.UNHEALTHY,
                    "message": f"Event bus error: {str(e)}"
                }
        
        await self.register_health_check("event_bus", check_event_bus)


# Global monitoring system instance
admin_monitoring = AdminMonitoringSystem()