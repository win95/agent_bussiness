"""
Model Health Monitoring System for OpenAI v1 API
Real-time health monitoring, anomaly detection, and automated recovery
"""

import logging
import time
import asyncio
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import statistics
import json

from api.models.model_registry import enhanced_model_registry
from api.analytics.performance import performance_analytics
from core.config import settings

logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """Health status enumeration"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    MAINTENANCE = "maintenance"
    CRITICAL = "critical"


class AlertType(Enum):
    """Alert type enumeration"""
    PERFORMANCE_DEGRADATION = "performance_degradation"
    HIGH_ERROR_RATE = "high_error_rate"
    QUOTA_EXCEEDED = "quota_exceeded"
    MODEL_UNAVAILABLE = "model_unavailable"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    ANOMALY_DETECTED = "anomaly_detected"
    MAINTENANCE_REQUIRED = "maintenance_required"


@dataclass
class HealthCheck:
    """Individual health check result"""
    check_name: str
    status: HealthStatus
    message: str
    timestamp: datetime
    response_time_ms: float
    details: Dict[str, Any] = field(default_factory=dict)
    threshold_breach: bool = False
    recommended_action: Optional[str] = None


@dataclass
class HealthAlert:
    """Health alert notification"""
    alert_id: str
    alert_type: AlertType
    model_id: Optional[str] = None
    severity: str  # info, warning, error, critical
    title: str
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    resolved: bool = False
    resolution_time: Optional[datetime] = None
    actions_taken: List[str] = field(default_factory=list)


@dataclass
class SystemMetrics:
    """System resource metrics"""
    cpu_usage_percentage: float = 0.0
    memory_usage_mb: float = 0.0
    disk_usage_gb: float = 0.0
    network_latency_ms: float = 0.0
    active_connections: int = 0
    queue_depth: int = 0
    cache_hit_rate: float = 0.0
    system_load: float = 0.0
    uptime_percentage: float = 100.0
    last_updated: datetime = field(default_factory=datetime.utcnow)


class ModelHealthMonitor:
    """
    Model health monitoring system with real-time checks and automated alerts
    """
    
    def __init__(self):
        self.model_registry = enhanced_model_registry
        self.performance_analytics = performance_analytics
        self.logger = logger
        self.health_checks: Dict[str, HealthCheck] = {}
        self.active_alerts: Dict[str, HealthAlert] = field(default_factory=dict)
        self.alert_callbacks: List[Callable] = []
        self.health_history: List[HealthCheck] = field(default_factory=list)
        self.system_metrics = SystemMetrics()
        self.monitoring_interval = 30  # seconds
        self.alert_thresholds = {
            "error_rate": 0.05,  # 5% error rate
            "response_time_p95": 2000,  # 2 seconds
            "memory_usage": 80.0,  # 80% memory usage
            "cpu_usage": 85.0,  # 85% CPU usage
            "queue_depth": 100  # 100 requests in queue
        }
        
        # Start health monitoring tasks
        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        
        self.logger.info("Model health monitoring system initialized")
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while True:
            try:
                await self._perform_health_checks()
                await self._check_system_resources()
                await self._process_alerts()
                await asyncio.sleep(self.monitoring_interval)
            except asyncio.CancelledError:
                self.logger.info("Health monitoring loop cancelled")
                break
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    async def _perform_health_checks(self):
        """Perform comprehensive health checks"""
        
        current_time = datetime.utcnow()
        
        # Check model availability
        for model_id, model_config in self.model_registry.models.items():
            health_status = await self._check_model_health(model_id)
            
            check = HealthCheck(
                check_name=f"model_availability_{model_id}",
                status=health_status,
                message=f"Model {model_id} is {health_status.value}",
                timestamp=current_time,
                response_time_ms=0,
                details={"model_id": model_id, "status": health_status.value}
            )
            
            self.health_checks[f"{model_id}_availability"] = check
            
            # Trigger alert if unhealthy
            if health_status in [HealthStatus.UNHEALTHY, HealthStatus.CRITICAL]:
                await self._trigger_alert(
                    AlertType.MODEL_UNAVAILABLE,
                    model_id=model_id,
                    severity="critical",
                    title=f"Model {model_id} Unhealthy",
                    message=f"Model {model_id} health check failed: {health_status.value}",
                    details={"health_status": health_status.value}
                )
    
    async def _check_model_health(self, model_id: str) -> HealthStatus:
        """Check individual model health"""
        
        try:
            # Check model status
            model_config = self.model_registry.models.get(model_id)
            if not model_config:
                return HealthStatus.UNHEALTHY
            
            if model_config.status.value == "unavailable":
                return HealthStatus.UNHEALTHY
            
            # Check performance metrics
            perf_metrics = self.performance_analytics.get_model_performance(model_id)
            if isinstance(perf_metrics, dict) and "error" in perf_metrics:
                return HealthStatus.CRITICAL
            
            # Check error rate
            if perf_metrics.get("error_rate_percent", 0) > self.alert_thresholds["error_rate"]:
                return HealthStatus.DEGRADED
            
            # Check response time
            if perf_metrics.get("p95_response_time_ms", 0) > self.alert_thresholds["response_time_p95"]:
                return HealthStatus.DEGRADED
            
            return HealthStatus.HEALTHY
            
        except Exception as e:
            self.logger.error(f"Error checking model {model_id} health: {e}")
            return HealthStatus.CRITICAL
    
    async def _check_system_resources(self):
        """Check system resource usage"""
        
        try:
            import psutil
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self.system_metrics.cpu_usage_percentage = cpu_percent
            
            # Memory usage
            memory = psutil.virtual_memory()
            self.system_metrics.memory_usage_mb = memory.used / (1024 * 1024)
            
            # Disk usage
            disk = psutil.disk_usage('/')
            self.system_metrics.disk_usage_gb = disk.used / (1024 ** 3)
            
            # Active connections (estimate from performance metrics)
            recent_requests = len([req for req in self.performance_analytics.recent_requests 
                              if (datetime.utcnow() - req.timestamp).total_seconds() < 60])
            self.system_metrics.active_connections = recent_requests
            
            # System load
            load_avg = psutil.getloadavg()
            self.system_metrics.system_load = load_avg[0] if load_avg else 0.0
            
            self.system_metrics.last_updated = datetime.utcnow()
            
        except Exception as e:
            self.logger.error(f"Error checking system resources: {e}")
    
    async def _process_alerts(self):
        """Process and manage active alerts"""
        
        current_time = datetime.utcnow()
        resolved_alerts = []
        
        # Check for resolved alerts
        for alert_id, alert in list(self.active_alerts.items()):
            if alert.resolved:
                resolved_alerts.append(alert_id)
                continue
                
            # Auto-resolve temporary issues after 5 minutes
            if (current_time - alert.timestamp).total_seconds() > 300:
                if alert.severity in ["info", "warning"]:
                    alert.resolved = True
                    alert.resolution_time = current_time
                    resolved_alerts.append(alert_id)
                    
                    self.logger.info(f"Auto-resolved {alert.alert_id}: {alert.title}")
        
        # Remove resolved alerts
        for alert_id in resolved_alerts:
            if alert_id in self.active_alerts:
                del self.active_alerts[alert_id]
        
        # Remove old alerts (older than 24 hours)
        cutoff_time = current_time - timedelta(hours=24)
        for alert_id, alert in list(self.active_alerts.items()):
            if alert.timestamp < cutoff_time and alert_id not in resolved_alerts:
                del self.active_alerts[alert_id]
    
    async def _trigger_alert(
        self,
        alert_type: AlertType,
        model_id: Optional[str] = None,
        severity: str = "warning",
        title: str,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Trigger a health alert"""
        
        alert = HealthAlert(
            alert_id=f"alert_{int(time.time())}",
            alert_type=alert_type,
            model_id=model_id,
            severity=severity,
            title=title,
            message=message,
            details=details or {},
            timestamp=datetime.utcnow()
        )
        
        # Store alert
        if model_id:
            self.active_alerts[f"{model_id}_{alert_type.value}"] = alert
        else:
            self.active_alerts[f"system_{alert_type.value}"] = alert
        
        # Log alert
        log_message = f"[{severity.upper()}] {title}: {message}"
        if alert_type == AlertType.CRITICAL:
            self.logger.error(log_message)
        elif alert_type == AlertType.HIGH_ERROR_RATE:
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)
        
        # Trigger callbacks
        for callback in self.alert_callbacks:
            try:
                await callback(alert)
            except Exception as e:
                self.logger.error(f"Alert callback error: {e}")
    
    def add_health_check_callback(self, callback: Callable) -> None:
        """Add custom health check callback"""
        self.alert_callbacks.append(callback)
        self.logger.info(f"Added health check callback: {callback.__name__}")
    
    def get_health_status(self, model_id: Optional[str] = None) -> Dict[str, Any]:
        """Get current health status"""
        
        health_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "overall_status": HealthStatus.HEALTHY.value,
            "models": {},
            "system_metrics": self.system_metrics.__dict__,
            "active_alerts": len(self.active_alerts),
            "alert_thresholds": self.alert_thresholds
        }
        
        models_to_check = [model_id] if model_id else list(self.model_registry.models.keys())
        for model_id in models_to_check:
            model_health_checks = {
                key: self.health_checks.get(key) 
                for key, check in self.health_checks.items() 
                if key.startswith(f"{model_id}_")
            }
            
            if model_health_checks:
                latest_check = max(model_health_checks.values(), key=lambda x: x.timestamp)
                
                # Determine overall model status
                model_status = latest_check.status
                for check in model_health_checks.values():
                    if check.status.value in ["unhealthy", "critical"]:
                        model_status = check.status
                        break
                    elif check.status.value == "degraded" and model_status != "critical":
                        model_status = check.status
                
                model_config = self.model_registry.models.get(model_id)
                
                health_data["models"][model_id] = {
                    "status": model_status.value,
                    "last_check": latest_check.__dict__,
                    "checks": {check_name: check.__dict__ for check_name, check in model_health_checks.items()},
                    "model_info": {
                        "name": model_config.display_name if model_config else "Unknown",
                        "version": model_config.version.version if model_config else "Unknown"
                    }
                }
        
        # Determine overall system status
        all_checks = list(self.health_checks.values())
        if any(check.status.value in ["unhealthy", "critical"] for check in all_checks):
            health_data["overall_status"] = HealthStatus.UNHEALTHY.value
        elif any(check.status.value == "degraded" for check in all_checks):
            health_data["overall_status"] = HealthStatus.DEGRADED.value
        
        return health_data
    
    def get_health_history(self, model_id: Optional[str] = None, hours: int = 24) -> List[Dict[str, Any]]:
        """Get health check history"""
        
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        history = []
        
        checks_to_filter = [f"{model_id}_"] if model_id else None
        for check_name, check in self.health_checks.items():
            if not checks_to_filter or check_name.startswith(checks_to_filter[0]):
                continue
            
            if check.timestamp >= cutoff_time:
                history.append(check.__dict__)
        
        # Sort by timestamp (most recent first)
        history.sort(key=lambda x: x["timestamp"], reverse=True)
        
        return history
    
    def resolve_alert(self, alert_id: str, resolution: str, resolved_by: Optional[str] = None) -> Dict[str, Any]:
        """Manually resolve an alert"""
        
        for key, alert in self.active_alerts.items():
            if key == alert_id:
                alert.resolved = True
                alert.resolution_time = datetime.utcnow()
                alert.resolution = resolution
                alert.resolved_by = resolved_by
                
                self.logger.info(f"Manually resolved alert {alert_id}: {resolution}")
                
                return {
                    "resolved": True,
                    "alert_id": alert_id,
                    "resolution": resolution,
                    "resolved_by": resolved_by,
                    "resolution_time": alert.resolution_time.isoformat()
                }
        
        return {
            "error": f"Alert {alert_id} not found or already resolved"
        }
    
    def get_system_recommendations(self) -> Dict[str, Any]:
        """Get system optimization recommendations"""
        
        recommendations = []
        
        # Performance recommendations
        metrics = self.system_metrics
        if metrics.cpu_usage_percentage > 80:
            recommendations.append("Consider scaling CPU resources or optimizing algorithms")
        
        if metrics.memory_usage_mb > 1000:  # 1GB
            recommendations.append("High memory usage detected - consider adding more RAM or optimizing memory usage")
        
        if metrics.cache_hit_rate < 0.7:
            recommendations.append("Low cache hit rate - consider reviewing caching strategies")
        
        # Health check recommendations
        critical_checks = [check for check in self.health_checks.values() 
                        if check.status.value in ["unhealthy", "critical"]]
        
        if len(critical_checks) > 0:
            recommendations.append(f"{len(critical_checks)} critical health issues require immediate attention")
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "recommendations": recommendations,
            "priority": "high" if critical_checks else "medium" if metrics.cpu_usage_percentage > 80 or metrics.memory_usage_mb > 1000 else "low",
            "metrics_summary": {
                "cpu_usage": f"{metrics.cpu_usage_percentage:.1f}%",
                "memory_usage": f"{metrics.memory_usage_mb:.1f}MB",
                "cache_hit_rate": f"{metrics.cache_hit_rate:.1%}",
                "active_alerts": len(self.active_alerts)
            }
        }
    
    def force_health_check(self, model_id: str) -> Dict[str, Any]:
        """Force immediate health check for a model"""
        
        check_start = time.time()
        
        try:
            health_status = await self._check_model_health(model_id)
            
            check = HealthCheck(
                check_name=f"forced_check_{model_id}",
                status=health_status,
                message=f"Forced health check for {model_id}: {health_status.value}",
                timestamp=datetime.utcnow(),
                response_time_ms=(time.time() - check_start) * 1000,
                details={"forced": True, "model_id": model_id}
            )
            
            self.health_checks[f"{model_id}_forced"] = check
            
            # Trigger alert if unhealthy
            if health_status in [HealthStatus.UNHEALTHY, HealthStatus.CRITICAL]:
                await self._trigger_alert(
                    AlertType.MODEL_UNAVAILABLE,
                    model_id=model_id,
                    severity="critical",
                    title=f"Forced Check: Model {model_id} Unhealthy",
                    message=f"Model {model_id} failed forced health check: {health_status.value}",
                    details={"forced": True, "health_status": health_status.value}
                )
            
            return {
                "forced_check": True,
                "model_id": model_id,
                "status": health_status.value,
                "response_time_ms": (time.time() - check_start) * 1000,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "forced_check": True,
                "model_id": model_id,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def shutdown(self):
        """Shutdown health monitoring system"""
        
        if hasattr(self, '_monitoring_task'):
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except:
                pass
        
        self.logger.info("Model health monitoring system shutdown")


# Global health monitor instance
model_health_monitor = ModelHealthMonitor()