"""
Enhanced Monitoring and Metrics for Integration System

Comprehensive monitoring, alerting, and performance analytics.
"""

from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
import asyncio
import json
import logging
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import time

logger = logging.getLogger(__name__)

class MetricType(Enum):
    """Metric types."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"

class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

@dataclass
class Metric:
    """Metric data structure."""
    name: str
    value: float
    metric_type: MetricType
    timestamp: datetime = field(default_factory=datetime.utcnow)
    labels: Dict[str, str] = field(default_factory=dict)
    unit: str = ""
    description: str = ""

@dataclass
class Alert:
    """Alert data structure."""
    id: str
    name: str
    severity: AlertSeverity
    message: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    labels: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AlertRule:
    """Alert rule definition."""
    id: str
    name: str
    condition: str  # Metric condition expression
    severity: AlertSeverity
    enabled: bool = True
    cooldown: int = 300  # Cooldown period in seconds
    last_triggered: Optional[datetime] = None
    notification_channels: List[str] = field(default_factory=list)

class MetricsCollector:
    """Collects and manages metrics."""
    
    def __init__(self):
        self.metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.counters: Dict[str, float] = defaultdict(float)
        self.gauges: Dict[str, float] = defaultdict(float)
        self.histograms: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.timers: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
    
    def increment_counter(self, name: str, value: float = 1.0, labels: Dict[str, str] = None):
        """Increment counter metric."""
        key = self._make_key(name, labels)
        self.counters[key] += value
        
        metric = Metric(
            name=name,
            value=self.counters[key],
            metric_type=MetricType.COUNTER,
            labels=labels or {}
        )
        self.metrics[key].append(metric)
    
    def set_gauge(self, name: str, value: float, labels: Dict[str, str] = None):
        """Set gauge metric."""
        key = self._make_key(name, labels)
        self.gauges[key] = value
        
        metric = Metric(
            name=name,
            value=value,
            metric_type=MetricType.GAUGE,
            labels=labels or {}
        )
        self.metrics[key].append(metric)
    
    def observe_histogram(self, name: str, value: float, labels: Dict[str, str] = None):
        """Observe histogram metric."""
        key = self._make_key(name, labels)
        self.histograms[key].append(value)
        
        metric = Metric(
            name=name,
            value=value,
            metric_type=MetricType.HISTOGRAM,
            labels=labels or {}
        )
        self.metrics[key].append(metric)
    
    def record_timer(self, name: str, duration: float, labels: Dict[str, str] = None):
        """Record timer metric."""
        key = self._make_key(name, labels)
        self.timers[key].append(duration)
        
        metric = Metric(
            name=name,
            value=duration,
            metric_type=MetricType.TIMER,
            unit="seconds",
            labels=labels or {}
        )
        self.metrics[key].append(metric)
    
    def get_metric(self, name: str, labels: Dict[str, str] = None) -> Optional[Metric]:
        """Get latest metric value."""
        key = self._make_key(name, labels)
        if key in self.metrics and self.metrics[key]:
            return self.metrics[key][-1]
        return None
    
    def get_metrics_history(
        self,
        name: str,
        labels: Dict[str, str] = None,
        from_time: Optional[datetime] = None,
        to_time: Optional[datetime] = None
    ) -> List[Metric]:
        """Get metrics history."""
        key = self._make_key(name, labels)
        if key not in self.metrics:
            return []
        
        metrics = list(self.metrics[key])
        
        # Filter by time range
        if from_time:
            metrics = [m for m in metrics if m.timestamp >= from_time]
        if to_time:
            metrics = [m for m in metrics if m.timestamp <= to_time]
        
        return metrics
    
    def get_statistics(self, name: str, labels: Dict[str, str] = None) -> Dict[str, float]:
        """Get statistical summary for histogram/timer metrics."""
        key = self._make_key(name, labels)
        
        if key in self.histograms and self.histograms[key]:
            values = list(self.histograms[key])
            return {
                "count": len(values),
                "sum": sum(values),
                "avg": sum(values) / len(values),
                "min": min(values),
                "max": max(values),
                "p50": self._percentile(values, 50),
                "p95": self._percentile(values, 95),
                "p99": self._percentile(values, 99)
            }
        elif key in self.timers and self.timers[key]:
            values = list(self.timers[key])
            return {
                "count": len(values),
                "sum": sum(values),
                "avg": sum(values) / len(values),
                "min": min(values),
                "max": max(values),
                "p50": self._percentile(values, 50),
                "p95": self._percentile(values, 95),
                "p99": self._percentile(values, 99)
            }
        
        return {}
    
    def _make_key(self, name: str, labels: Dict[str, str] = None) -> str:
        """Create metric key from name and labels."""
        if not labels:
            return name
        
        label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        return f"{name}{{{label_str}}}"
    
    def _percentile(self, values: List[float], percentile: float) -> float:
        """Calculate percentile."""
        if not values:
            return 0.0
        
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile / 100)
        return sorted_values[min(index, len(sorted_values) - 1)]

class AlertManager:
    """Manages alerts and alert rules."""
    
    def __init__(self):
        self.rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: deque = deque(maxlen=1000)
        self.notification_handlers: Dict[str, Callable] = {}
    
    def add_rule(self, rule: AlertRule):
        """Add alert rule."""
        self.rules[rule.id] = rule
        logger.info(f"Alert rule added: {rule.name}")
    
    def remove_rule(self, rule_id: str):
        """Remove alert rule."""
        if rule_id in self.rules:
            del self.rules[rule_id]
            logger.info(f"Alert rule removed: {rule_id}")
    
    def add_notification_handler(self, channel: str, handler: Callable):
        """Add notification handler."""
        self.notification_handlers[channel] = handler
        logger.info(f"Notification handler added for channel: {channel}")
    
    async def evaluate_rules(self, metrics_collector: MetricsCollector):
        """Evaluate all alert rules."""
        for rule in self.rules.values():
            if not rule.enabled:
                continue
            
            # Check cooldown
            if (rule.last_triggered and 
                datetime.utcnow() - rule.last_triggered < timedelta(seconds=rule.cooldown)):
                continue
            
            try:
                # Evaluate condition
                triggered = await self._evaluate_condition(rule.condition, metrics_collector)
                
                if triggered:
                    await self._trigger_alert(rule)
                else:
                    await self._resolve_alert(rule.id)
                    
            except Exception as e:
                logger.error(f"Error evaluating alert rule {rule.name}: {e}")
    
    async def _evaluate_condition(self, condition: str, metrics_collector: MetricsCollector) -> bool:
        """Evaluate alert condition."""
        # Simple condition parser (can be enhanced with proper expression parsing)
        # Examples: "cpu_usage > 80", "error_rate > 5"
        
        # Extract metric name and threshold
        if ">" in condition:
            metric_name, threshold = condition.split(">", 1)
            threshold = float(threshold.strip())
            
            metric = metrics_collector.get_metric(metric_name.strip())
            if metric:
                return metric.value > threshold
        
        elif "<" in condition:
            metric_name, threshold = condition.split("<", 1)
            threshold = float(threshold.strip())
            
            metric = metrics_collector.get_metric(metric_name.strip())
            if metric:
                return metric.value < threshold
        
        return False
    
    async def _trigger_alert(self, rule: AlertRule):
        """Trigger alert."""
        alert_id = f"alert_{rule.id}_{int(time.time())}"
        
        alert = Alert(
            id=alert_id,
            name=rule.name,
            severity=rule.severity,
            message=f"Alert triggered: {rule.condition}",
            labels={"rule_id": rule.id}
        )
        
        self.active_alerts[rule.id] = alert
        self.alert_history.append(alert)
        rule.last_triggered = datetime.utcnow()
        
        # Send notifications
        for channel in rule.notification_channels:
            if channel in self.notification_handlers:
                try:
                    await self.notification_handlers[channel](alert)
                except Exception as e:
                    logger.error(f"Notification failed for channel {channel}: {e}")
        
        logger.warning(f"Alert triggered: {rule.name} ({alert_id})")
    
    async def _resolve_alert(self, rule_id: str):
        """Resolve alert."""
        if rule_id in self.active_alerts:
            alert = self.active_alerts[rule_id]
            alert.resolved = True
            alert.resolved_at = datetime.utcnow()
            
            del self.active_alerts[rule_id]
            logger.info(f"Alert resolved: {alert.name}")
    
    def get_active_alerts(self) -> List[Alert]:
        """Get active alerts."""
        return list(self.active_alerts.values())
    
    def get_alert_history(
        self,
        severity: Optional[AlertSeverity] = None,
        from_time: Optional[datetime] = None,
        to_time: Optional[datetime] = None
    ) -> List[Alert]:
        """Get alert history."""
        alerts = list(self.alert_history)
        
        # Filter by severity
        if severity:
            alerts = [a for a in alerts if a.severity == severity]
        
        # Filter by time range
        if from_time:
            alerts = [a for a in alerts if a.timestamp >= from_time]
        if to_time:
            alerts = [a for a in alerts if a.timestamp <= to_time]
        
        return alerts

class PerformanceMonitor:
    """Performance monitoring and analytics."""
    
    def __init__(self):
        self.metrics_collector = MetricsCollector()
        self.alert_manager = AlertManager()
        self.running = False
        self.monitor_task: Optional[asyncio.Task] = None
        
        # Setup default alert rules
        self._setup_default_alerts()
        
        # Setup default notification handlers
        self._setup_notification_handlers()
    
    def _setup_default_alerts(self):
        """Setup default alert rules."""
        # High CPU usage alert
        self.alert_manager.add_rule(AlertRule(
            id="high_cpu",
            name="High CPU Usage",
            condition="cpu_usage > 80",
            severity=AlertSeverity.WARNING,
            notification_channels=["log"]
        ))
        
        # High memory usage alert
        self.alert_manager.add_rule(AlertRule(
            id="high_memory",
            name="High Memory Usage",
            condition="memory_usage > 90",
            severity=AlertSeverity.ERROR,
            notification_channels=["log"]
        ))
        
        # High error rate alert
        self.alert_manager.add_rule(AlertRule(
            id="high_error_rate",
            name="High Error Rate",
            condition="error_rate > 5",
            severity=AlertSeverity.CRITICAL,
            notification_channels=["log"]
        ))
        
        # Service downtime alert
        self.alert_manager.add_rule(AlertRule(
            id="service_down",
            name="Service Down",
            condition="service_availability < 100",
            severity=AlertSeverity.CRITICAL,
            notification_channels=["log"]
        ))
    
    def _setup_notification_handlers(self):
        """Setup default notification handlers."""
        async def log_notification(alert: Alert):
            """Log notification handler."""
            logger.warning(
                f"ALERT: {alert.name} - {alert.message} "
                f"(Severity: {alert.severity.value}, ID: {alert.id})"
            )
        
        self.alert_manager.add_notification_handler("log", log_notification)
    
    async def start(self):
        """Start performance monitoring."""
        self.running = True
        self.monitor_task = asyncio.create_task(self._monitor_loop())
        logger.info("Performance monitoring started")
    
    async def stop(self):
        """Stop performance monitoring."""
        self.running = False
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        logger.info("Performance monitoring stopped")
    
    async def _monitor_loop(self):
        """Main monitoring loop."""
        while self.running:
            try:
                # Collect system metrics
                await self._collect_system_metrics()
                
                # Evaluate alert rules
                await self.alert_manager.evaluate_rules(self.metrics_collector)
                
                # Wait for next collection
                await asyncio.sleep(30)  # Collect every 30 seconds
                
            except Exception as e:
                logger.error(f"Monitor loop error: {e}")
                await asyncio.sleep(5)
    
    async def _collect_system_metrics(self):
        """Collect system metrics."""
        import psutil
        
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        self.metrics_collector.set_gauge("cpu_usage", cpu_percent)
        
        # Memory usage
        memory = psutil.virtual_memory()
        self.metrics_collector.set_gauge("memory_usage", memory.percent)
        
        # Disk usage
        disk = psutil.disk_usage('/')
        self.metrics_collector.set_gauge("disk_usage", disk.percent)
        
        # Network I/O
        net_io = psutil.net_io_counters()
        self.metrics_collector.increment_counter("bytes_sent", net_io.bytes_sent)
        self.metrics_collector.increment_counter("bytes_received", net_io.bytes_recv)
        
        # Process count
        process_count = len(psutil.pids())
        self.metrics_collector.set_gauge("process_count", float(process_count))
    
    def record_request(
        self,
        service_name: str,
        method: str,
        status_code: int,
        duration: float
    ):
        """Record HTTP request metrics."""
        labels = {
            "service": service_name,
            "method": method,
            "status": str(status_code)
        }
        
        # Request count
        self.metrics_collector.increment_counter("http_requests_total", 1.0, labels)
        
        # Request duration
        self.metrics_collector.record_timer("http_request_duration", duration, labels)
        
        # Error tracking
        if status_code >= 400:
            self.metrics_collector.increment_counter("http_errors_total", 1.0, labels)
    
    def record_service_call(
        self,
        service_name: str,
        instance_id: str,
        success: bool,
        duration: float
    ):
        """Record service call metrics."""
        labels = {
            "service": service_name,
            "instance": instance_id
        }
        
        # Service calls
        self.metrics_collector.increment_counter("service_calls_total", 1.0, labels)
        
        # Call duration
        self.metrics_collector.record_timer("service_call_duration", duration, labels)
        
        # Success/failure
        success_label = {**labels, "result": "success" if success else "failure"}
        self.metrics_collector.increment_counter("service_call_results", 1.0, success_label)
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get dashboard data."""
        return {
            "metrics": {
                "cpu_usage": self.metrics_collector.get_metric("cpu_usage"),
                "memory_usage": self.metrics_collector.get_metric("memory_usage"),
                "disk_usage": self.metrics_collector.get_metric("disk_usage"),
                "http_requests": self.metrics_collector.get_metric("http_requests_total"),
                "http_errors": self.metrics_collector.get_metric("http_errors_total")
            },
            "active_alerts": [
                {
                    "id": alert.id,
                    "name": alert.name,
                    "severity": alert.severity.value,
                    "message": alert.message,
                    "timestamp": alert.timestamp.isoformat()
                }
                for alert in self.alert_manager.get_active_alerts()
            ],
            "statistics": {
                "http_requests": self.metrics_collector.get_statistics("http_request_duration"),
                "service_calls": self.metrics_collector.get_statistics("service_call_duration")
            }
        }

# Global performance monitor instance
performance_monitor = PerformanceMonitor()