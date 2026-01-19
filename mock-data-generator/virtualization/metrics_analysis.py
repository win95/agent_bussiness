"""
Performance Metrics Collection and Analysis System for Hotel AI Virtualization
Comprehensive metrics collection, analysis, and reporting system
"""

import asyncio
import time
import statistics
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import logging

logger = logging.getLogger(__name__)

class MetricCategory(Enum):
    """Categories of metrics"""
    SYSTEM_PERFORMANCE = "system_performance"
    AGENT_COORDINATION = "agent_coordination"
    GUEST_INTERACTIONS = "guest_interactions"
    SCALABILITY = "scalability"
    BUSINESS_OPERATIONS = "business_operations"
    USER_EXPERIENCE = "user_experience"
    RESOURCE_UTILIZATION = "resource_utilization"
    DATABASE_PERFORMANCE = "database_performance"

class MetricType(Enum):
    """Types of metrics"""
    COUNTER = "counter"          # Cumulative count
    GAUGE = "gauge"              # Current value
    HISTOGRAM = "histogram"       # Distribution of values
    TIMER = "timer"              # Duration measurements
    RATE = "rate"                # Rate per time unit

class AggregationType(Enum):
    """Types of metric aggregation"""
    SUM = "sum"
    AVERAGE = "average"
    MIN = "min"
    MAX = "max"
    P50 = "p50"                 # Median
    P95 = "p95"
    P99 = "p99"
    STD_DEV = "std_dev"

@dataclass
class MetricDefinition:
    """Definition of a metric"""
    name: str
    category: MetricCategory
    metric_type: MetricType
    unit: str
    description: str
    aggregation_types: List[AggregationType] = field(default_factory=list)
    tags: Dict[str, str] = field(default_factory=dict)
    enabled: bool = True

@dataclass
class MetricValue:
    """Individual metric value"""
    metric_name: str
    value: float
    tags: Dict[str, str] = field(default_factory=dict)
    unit: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    
@dataclass
class AggregatedMetric:
    """Aggregated metric value over time period"""
    metric_name: str
    period_start: datetime
    period_end: datetime
    aggregation_type: AggregationType
    value: float
    sample_count: int
    tags: Dict[str, str] = field(default_factory=dict)
    unit: str = ""

class MetricsCollector:
    """Collects and manages metrics from various sources"""
    
    def __init__(self):
        self.metric_definitions: Dict[str, MetricDefinition] = {}
        self.metric_values: defaultdict[str, deque] = defaultdict(lambda: deque(maxlen=10000))
        self.aggregated_metrics: defaultdict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        
        # Collection state
        self.collection_active = False
        self.collection_interval = timedelta(seconds=1)
        self.aggregation_intervals = [
            timedelta(minutes=1),
            timedelta(minutes=5),
            timedelta(hours=1),
            timedelta(days=1)
        ]
        
        # Background tasks
        self.collection_task = None
        self.aggregation_task = None
        
        # Initialize built-in metrics
        self._initialize_builtin_metrics()
    
    def _initialize_builtin_metrics(self):
        """Initialize built-in metric definitions"""
        builtin_metrics = [
            # System Performance Metrics
            MetricDefinition(
                name="cpu_usage_percent",
                category=MetricCategory.SYSTEM_PERFORMANCE,
                metric_type=MetricType.GAUGE,
                unit="percent",
                description="CPU utilization percentage",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MAX, AggregationType.P95]
            ),
            MetricDefinition(
                name="memory_usage_percent",
                category=MetricCategory.SYSTEM_PERFORMANCE,
                metric_type=MetricType.GAUGE,
                unit="percent",
                description="Memory utilization percentage",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MAX]
            ),
            MetricDefinition(
                name="disk_io_bytes",
                category=MetricCategory.SYSTEM_PERFORMANCE,
                metric_type=MetricType.COUNTER,
                unit="bytes",
                description="Disk I/O bytes",
                aggregation_types=[AggregationType.SUM, AggregationType.RATE]
            ),
            
            # Agent Coordination Metrics
            MetricDefinition(
                name="active_agents_count",
                category=MetricCategory.AGENT_COORDINATION,
                metric_type=MetricType.GAUGE,
                unit="count",
                description="Number of active agents",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MIN, AggregationType.MAX]
            ),
            MetricDefinition(
                name="coordination_tasks_total",
                category=MetricCategory.AGENT_COORDINATION,
                metric_type=MetricType.COUNTER,
                unit="count",
                description="Total coordination tasks",
                aggregation_types=[AggregationType.SUM, AggregationType.RATE]
            ),
            MetricDefinition(
                name="task_completion_time",
                category=MetricCategory.AGENT_COORDINATION,
                metric_type=MetricType.TIMER,
                unit="seconds",
                description="Time to complete coordination tasks",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.P95, AggregationType.MAX]
            ),
            MetricDefinition(
                name="coordination_efficiency",
                category=MetricCategory.AGENT_COORDINATION,
                metric_type=MetricType.GAUGE,
                unit="percent",
                description="Agent coordination efficiency",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MIN]
            ),
            
            # Guest Interaction Metrics
            MetricDefinition(
                name="active_guests_count",
                category=MetricCategory.GUEST_INTERACTIONS,
                metric_type=MetricType.GAUGE,
                unit="count",
                description="Number of active guests",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MAX]
            ),
            MetricDefinition(
                name="guest_satisfaction_score",
                category=MetricCategory.GUEST_INTERACTIONS,
                metric_type=MetricType.GAUGE,
                unit="score",
                description="Average guest satisfaction score",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MIN]
            ),
            MetricDefinition(
                name="service_requests_total",
                category=MetricCategory.GUEST_INTERACTIONS,
                metric_type=MetricType.COUNTER,
                unit="count",
                description="Total service requests",
                aggregation_types=[AggregationType.SUM, AggregationType.RATE]
            ),
            MetricDefinition(
                name="service_response_time",
                category=MetricCategory.GUEST_INTERACTIONS,
                metric_type=MetricType.TIMER,
                unit="seconds",
                description="Service request response time",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.P95, AggregationType.MAX]
            ),
            
            # Scalability Metrics
            MetricDefinition(
                name="concurrent_users",
                category=MetricCategory.SCALABILITY,
                metric_type=MetricType.GAUGE,
                unit="count",
                description="Number of concurrent users",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MAX]
            ),
            MetricDefinition(
                name="requests_per_second",
                category=MetricCategory.SCALABILITY,
                metric_type=MetricType.GAUGE,
                unit="rps",
                description="Requests per second",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MAX]
            ),
            MetricDefinition(
                name="response_time_p95",
                category=MetricCategory.SCALABILITY,
                metric_type=MetricType.GAUGE,
                unit="seconds",
                description="95th percentile response time",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MAX]
            ),
            
            # Business Operations Metrics
            MetricDefinition(
                name="occupancy_rate",
                category=MetricCategory.BUSINESS_OPERATIONS,
                metric_type=MetricType.GAUGE,
                unit="percent",
                description="Hotel occupancy rate",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MIN, AggregationType.MAX]
            ),
            MetricDefinition(
                name="daily_revenue",
                category=MetricCategory.BUSINESS_OPERATIONS,
                metric_type=MetricType.GAUGE,
                unit="currency",
                description="Daily revenue",
                aggregation_types=[AggregationType.SUM, AggregationType.AVERAGE]
            ),
            MetricDefinition(
                name="booking_conversion_rate",
                category=MetricCategory.BUSINESS_OPERATIONS,
                metric_type=MetricType.GAUGE,
                unit="percent",
                description="Booking conversion rate",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MIN]
            ),
            
            # Database Performance Metrics
            MetricDefinition(
                name="database_query_time",
                category=MetricCategory.DATABASE_PERFORMANCE,
                metric_type=MetricType.TIMER,
                unit="seconds",
                description="Database query execution time",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.P95, AggregationType.MAX]
            ),
            MetricDefinition(
                name="database_connections_active",
                category=MetricCategory.DATABASE_PERFORMANCE,
                metric_type=MetricType.GAUGE,
                unit="count",
                description="Active database connections",
                aggregation_types=[AggregationType.AVERAGE, AggregationType.MAX]
            )
        ]
        
        for metric_def in builtin_metrics:
            self.register_metric(metric_def)
    
    def register_metric(self, metric_def: MetricDefinition):
        """Register a new metric definition"""
        self.metric_definitions[metric_def.name] = metric_def
        logger.debug(f"Registered metric: {metric_def.name}")
    
    async def record_metric(self, metric_name: str, value: float, 
                           tags: Dict[str, str] = None, timestamp: datetime = None):
        """Record a metric value"""
        if metric_name not in self.metric_definitions:
            logger.warning(f"Unknown metric: {metric_name}")
            return
        
        metric_def = self.metric_definitions[metric_name]
        if not metric_def.enabled:
            return
        
        metric_value = MetricValue(
            timestamp=timestamp or datetime.now(),
            metric_name=metric_name,
            value=value,
            tags=tags or {},
            unit=metric_def.unit
        )
        
        self.metric_values[metric_name].append(metric_value)
        
        # Trigger aggregation if needed
        await self._trigger_aggregation(metric_name, metric_value)
    
    async def increment_counter(self, metric_name: str, increment: float = 1.0,
                               tags: Dict[str, str] = None):
        """Increment a counter metric"""
        if metric_name not in self.metric_definitions:
            logger.warning(f"Unknown metric: {metric_name}")
            return
        
        metric_def = self.metric_definitions[metric_name]
        if metric_def.metric_type != MetricType.COUNTER:
            logger.warning(f"Metric {metric_name} is not a counter")
            return
        
        # Get current value or start from 0
        current_values = self.metric_values[metric_name]
        current_value = current_values[-1].value if current_values else 0.0
        
        await self.record_metric(metric_name, current_value + increment, tags)
    
    async def record_timer(self, metric_name: str, duration: float,
                          tags: Dict[str, str] = None):
        """Record a timer metric (duration)"""
        if metric_name not in self.metric_definitions:
            logger.warning(f"Unknown metric: {metric_name}")
            return
        
        metric_def = self.metric_definitions[metric_name]
        if metric_def.metric_type != MetricType.TIMER:
            logger.warning(f"Metric {metric_name} is not a timer")
            return
        
        await self.record_metric(metric_name, duration, tags)
    
    async def start_collection(self):
        """Start metrics collection"""
        self.collection_active = True
        self.collection_task = asyncio.create_task(self._collection_loop())
        self.aggregation_task = asyncio.create_task(self._aggregation_loop())
        logger.info("Metrics collection started")
    
    async def stop_collection(self):
        """Stop metrics collection"""
        self.collection_active = False
        
        if self.collection_task:
            self.collection_task.cancel()
        
        if self.aggregation_task:
            self.aggregation_task.cancel()
        
        logger.info("Metrics collection stopped")
    
    async def _collection_loop(self):
        """Main collection loop"""
        while self.collection_active:
            try:
                # Collect system metrics
                await self._collect_system_metrics()
                
                # Collect virtualization metrics
                await self._collect_virtualization_metrics()
                
                await asyncio.sleep(self.collection_interval.total_seconds())
            except Exception as e:
                logger.error(f"Error in metrics collection: {e}")
                await asyncio.sleep(1)
    
    async def _aggregation_loop(self):
        """Aggregation loop for computing aggregates"""
        while self.collection_active:
            try:
                current_time = datetime.now()
                
                for interval in self.aggregation_intervals:
                    await self._compute_aggregates(interval, current_time)
                
                await asyncio.sleep(60)  # Aggregate every minute
            except Exception as e:
                logger.error(f"Error in metrics aggregation: {e}")
                await asyncio.sleep(10)
    
    async def _collect_system_metrics(self):
        """Collect system performance metrics"""
        if psutil:
            try:
                # CPU usage
                cpu_percent = psutil.cpu_percent(interval=None)
                await self.record_metric("cpu_usage_percent", cpu_percent)
                
                # Memory usage
                memory = psutil.virtual_memory()
                await self.record_metric("memory_usage_percent", memory.percent)
                
                # Disk I/O
                disk_io = psutil.disk_io_counters()
                if disk_io:
                    await self.record_metric("disk_io_bytes", disk_io.read_bytes + disk_io.write_bytes)
            except Exception as e:
                logger.error(f"Error collecting system metrics: {e}")
        else:
            # Simulate system metrics when psutil not available
            import random
            await self.record_metric("cpu_usage_percent", random.uniform(20, 80))
            await self.record_metric("memory_usage_percent", random.uniform(30, 70))
    
    async def _collect_virtualization_metrics(self):
        """Collect virtualization-specific metrics"""
        # This would be called by other components
        pass
    
    async def _trigger_aggregation(self, metric_name: str, metric_value: MetricValue):
        """Trigger immediate aggregation if needed"""
        # Real-time aggregation for critical metrics
        critical_metrics = ["cpu_usage_percent", "memory_usage_percent", "response_time_p95"]
        
        if metric_name in critical_metrics:
            await self._compute_realtime_aggregate(metric_name)
    
    async def _compute_realtime_aggregate(self, metric_name: str):
        """Compute real-time aggregation for a metric"""
        values = self.metric_values[metric_name]
        if len(values) < 2:
            return
        
        recent_values = [v.value for v in list(values)[-60:]]  # Last 60 values
        
        if recent_values:
            avg_value = statistics.mean(recent_values)
            await self._store_aggregated_metric(
                metric_name,
                AggregationType.AVERAGE,
                avg_value,
                len(recent_values),
                datetime.now() - timedelta(minutes=1),
                datetime.now()
            )
    
    async def _compute_aggregates(self, interval: timedelta, current_time: datetime):
        """Compute aggregates for all metrics over given interval"""
        period_start = current_time - interval
        
        for metric_name, values in self.metric_values.items():
            if not values:
                continue
            
            # Filter values within the interval
            interval_values = [
                v for v in values
                if v.timestamp >= period_start
            ]
            
            if not interval_values:
                continue
            
            metric_def = self.metric_definitions[metric_name]
            
            # Compute aggregates based on metric definition
            for agg_type in metric_def.aggregation_types:
                if agg_type in [AggregationType.SUM, AggregationType.AVERAGE, 
                                AggregationType.MIN, AggregationType.MAX]:
                    agg_value = self._compute_basic_aggregate(
                        [v.value for v in interval_values], agg_type
                    )
                elif agg_type in [AggregationType.P50, AggregationType.P95, AggregationType.P99]:
                    agg_value = self._compute_percentile(
                        [v.value for v in interval_values], agg_type
                    )
                elif agg_type == AggregationType.STD_DEV:
                    if len(interval_values) > 1:
                        agg_value = statistics.stdev([v.value for v in interval_values])
                    else:
                        agg_value = 0.0
                else:
                    continue
                
                await self._store_aggregated_metric(
                    metric_name,
                    agg_type,
                    agg_value,
                    len(interval_values),
                    period_start,
                    current_time
                )
    
    def _compute_basic_aggregate(self, values: List[float], agg_type: AggregationType) -> float:
        """Compute basic aggregation"""
        if not values:
            return 0.0
        
        if agg_type == AggregationType.SUM:
            return sum(values)
        elif agg_type == AggregationType.AVERAGE:
            return statistics.mean(values)
        elif agg_type == AggregationType.MIN:
            return min(values)
        elif agg_type == AggregationType.MAX:
            return max(values)
        else:
            return 0.0
    
    def _compute_percentile(self, values: List[float], agg_type: AggregationType) -> float:
        """Compute percentile aggregation"""
        if not values:
            return 0.0
        
        sorted_values = sorted(values)
        
        if agg_type == AggregationType.P50:
            return statistics.median(sorted_values)
        elif agg_type == AggregationType.P95:
            index = int(0.95 * len(sorted_values))
            return sorted_values[min(index, len(sorted_values) - 1)]
        elif agg_type == AggregationType.P99:
            index = int(0.99 * len(sorted_values))
            return sorted_values[min(index, len(sorted_values) - 1)]
        else:
            return 0.0
    
    async def _store_aggregated_metric(self, metric_name: str, agg_type: AggregationType,
                                      value: float, sample_count: int, period_start: datetime,
                                      period_end: datetime):
        """Store aggregated metric"""
        metric_def = self.metric_definitions[metric_name]
        
        aggregated = AggregatedMetric(
            metric_name=metric_name,
            period_start=period_start,
            period_end=period_end,
            aggregation_type=agg_type,
            value=value,
            sample_count=sample_count,
            unit=metric_def.unit
        )
        
        self.aggregated_metrics[f"{metric_name}_{agg_type.value}"].append(aggregated)
    
    async def get_metric_values(self, metric_name: str, 
                               start_time: datetime = None,
                               end_time: datetime = None,
                               tags: Dict[str, str] = None) -> List[MetricValue]:
        """Get metric values with optional filtering"""
        if metric_name not in self.metric_values:
            return []
        
        values = list(self.metric_values[metric_name])
        
        # Filter by time range
        if start_time:
            values = [v for v in values if v.timestamp >= start_time]
        if end_time:
            values = [v for v in values if v.timestamp <= end_time]
        
        # Filter by tags
        if tags:
            for tag_key, tag_value in tags.items():
                values = [v for v in values if v.tags.get(tag_key) == tag_value]
        
        return values
    
    async def get_aggregated_metrics(self, metric_name: str = None,
                                   aggregation_type: AggregationType = None,
                                   period_start: datetime = None,
                                   period_end: datetime = None) -> List[AggregatedMetric]:
        """Get aggregated metrics with optional filtering"""
        results = []
        
        for key, aggregates in self.aggregated_metrics.items():
            if metric_name and not key.startswith(metric_name):
                continue
            
            if aggregation_type and not key.endswith(aggregation_type.value):
                continue
            
            for agg in aggregates:
                if period_start and agg.period_start < period_start:
                    continue
                if period_end and agg.period_end > period_end:
                    continue
                
                results.append(agg)
        
        return results

class MetricsAnalyzer:
    """Analyze metrics and generate insights"""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
        self.analysis_cache = {}
        self.alert_thresholds = {}
        
    async def analyze_performance_trends(self, metric_names: List[str] = None,
                                        period_hours: int = 24) -> Dict[str, Any]:
        """Analyze performance trends over specified period"""
        if metric_names is None:
            metric_names = ["cpu_usage_percent", "memory_usage_percent", "response_time_p95"]
        
        period_start = datetime.now() - timedelta(hours=period_hours)
        
        trends = {}
        for metric_name in metric_names:
            values = await self.metrics_collector.get_metric_values(
                metric_name, start_time=period_start
            )
            
            if len(values) < 2:
                trends[metric_name] = {"trend": "insufficient_data"}
                continue
            
            # Calculate trend
            numeric_values = [v.value for v in values]
            trend_slope = self._calculate_trend_slope(numeric_values)
            
            # Classify trend
            if trend_slope > 0.1:
                trend_direction = "increasing"
            elif trend_slope < -0.1:
                trend_direction = "decreasing"
            else:
                trend_direction = "stable"
            
            trends[metric_name] = {
                "trend": trend_direction,
                "slope": trend_slope,
                "data_points": len(values),
                "period_hours": period_hours,
                "current_value": numeric_values[-1],
                "average_value": statistics.mean(numeric_values),
                "min_value": min(numeric_values),
                "max_value": max(numeric_values)
            }
        
        return {
            "analysis_timestamp": datetime.now().isoformat(),
            "period_hours": period_hours,
            "trends": trends
        }
    
    async def detect_anomalies(self, metric_names: List[str] = None,
                               threshold_std: float = 2.0) -> List[Dict[str, Any]]:
        """Detect anomalies in metrics using statistical methods"""
        if metric_names is None:
            metric_names = ["cpu_usage_percent", "memory_usage_percent", "response_time_p95"]
        
        anomalies = []
        
        for metric_name in metric_names:
            values = await self.metrics_collector.get_metric_values(metric_name)
            
            if len(values) < 10:
                continue
            
            numeric_values = [v.value for v in values]
            mean_val = statistics.mean(numeric_values)
            std_val = statistics.stdev(numeric_values)
            
            # Detect outliers
            for i, value in enumerate(values):
                z_score = abs(value.value - mean_val) / std_val if std_val > 0 else 0
                
                if z_score > threshold_std:
                    anomalies.append({
                        "metric_name": metric_name,
                        "timestamp": value.timestamp.isoformat(),
                        "value": value.value,
                        "z_score": z_score,
                        "threshold": threshold_std,
                        "severity": "high" if z_score > 3 else "medium",
                        "expected_range": {
                            "min": mean_val - threshold_std * std_val,
                            "max": mean_val + threshold_std * std_val
                        }
                    })
        
        return {
            "analysis_timestamp": datetime.now().isoformat(),
            "anomaly_count": len(anomalies),
            "threshold_std": threshold_std,
            "anomalies": anomalies
        }
    
    async def generate_performance_score(self) -> Dict[str, Any]:
        """Generate overall performance score"""
        # Get recent metrics
        period_start = datetime.now() - timedelta(hours=1)
        
        scores = {}
        
        # System performance score
        cpu_values = await self.metrics_collector.get_metric_values(
            "cpu_usage_percent", start_time=period_start
        )
        memory_values = await self.metrics_collector.get_metric_values(
            "memory_usage_percent", start_time=period_start
        )
        
        if cpu_values and memory_values:
            cpu_avg = statistics.mean([v.value for v in cpu_values])
            memory_avg = statistics.mean([v.value for v in memory_values])
            
            # Lower resource usage = better score
            system_score = max(0, 100 - (cpu_avg + memory_avg) / 2)
            scores["system"] = system_score
        else:
            scores["system"] = 50.0  # Default score
        
        # Response time score
        response_values = await self.metrics_collector.get_metric_values(
            "response_time_p95", start_time=period_start
        )
        
        if response_values:
            response_avg = statistics.mean([v.value for v in response_values])
            # Lower response time = better score (assuming 1 second as baseline)
            response_score = max(0, 100 - (response_avg * 100))
            scores["response_time"] = response_score
        else:
            scores["response_time"] = 50.0
        
        # Coordination efficiency score
        efficiency_values = await self.metrics_collector.get_metric_values(
            "coordination_efficiency", start_time=period_start
        )
        
        if efficiency_values:
            efficiency_avg = statistics.mean([v.value for v in efficiency_values])
            scores["coordination"] = efficiency_avg * 100
        else:
            scores["coordination"] = 50.0
        
        # Guest satisfaction score
        satisfaction_values = await self.metrics_collector.get_metric_values(
            "guest_satisfaction_score", start_time=period_start
        )
        
        if satisfaction_values:
            satisfaction_avg = statistics.mean([v.value for v in satisfaction_values])
            scores["guest_satisfaction"] = satisfaction_avg * 100
        else:
            scores["guest_satisfaction"] = 50.0
        
        # Calculate overall score
        if scores:
            overall_score = statistics.mean(scores.values())
        else:
            overall_score = 50.0
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_score": overall_score,
            "component_scores": scores,
            "grade": self._calculate_grade(overall_score)
        }
    
    async def generate_capacity_recommendations(self) -> Dict[str, Any]:
        """Generate capacity planning recommendations"""
        recommendations = []
        
        # Analyze CPU trends
        cpu_trend = await self.analyze_performance_trends(["cpu_usage_percent"], 24)
        if "cpu_usage_percent" in cpu_trend["trends"]:
            trend_data = cpu_trend["trends"]["cpu_usage_percent"]
            if trend_data["trend"] == "increasing" and trend_data["current_value"] > 80:
                recommendations.append({
                    "type": "cpu_scaling",
                    "priority": "high",
                    "message": "CPU usage trending upward and above 80%. Consider scaling CPU resources.",
                    "current_usage": trend_data["current_value"],
                    "trend_slope": trend_data["slope"]
                })
        
        # Analyze memory trends
        memory_trend = await self.analyze_performance_trends(["memory_usage_percent"], 24)
        if "memory_usage_percent" in memory_trend["trends"]:
            trend_data = memory_trend["trends"]["memory_usage_percent"]
            if trend_data["trend"] == "increasing" and trend_data["current_value"] > 85:
                recommendations.append({
                    "type": "memory_scaling",
                    "priority": "high",
                    "message": "Memory usage trending upward and above 85%. Consider adding more memory.",
                    "current_usage": trend_data["current_value"],
                    "trend_slope": trend_data["slope"]
                })
        
        # Analyze response times
        response_trend = await self.analyze_performance_trends(["response_time_p95"], 24)
        if "response_time_p95" in response_trend["trends"]:
            trend_data = response_trend["trends"]["response_time_p95"]
            if trend_data["trend"] == "increasing" and trend_data["current_value"] > 2.0:
                recommendations.append({
                    "type": "performance_optimization",
                    "priority": "medium",
                    "message": "Response times degrading. Consider performance optimization or load balancing.",
                    "current_response_time": trend_data["current_value"],
                    "trend_slope": trend_data["slope"]
                })
        
        return {
            "timestamp": datetime.now().isoformat(),
            "recommendation_count": len(recommendations),
            "recommendations": recommendations
        }
    
    def _calculate_trend_slope(self, values: List[float]) -> float:
        """Calculate linear trend slope"""
        if len(values) < 2:
            return 0.0
        
        n = len(values)
        x = list(range(n))
        y = values
        
        # Calculate slope using linear regression
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(x[i] * y[i] for i in range(n))
        sum_x2 = sum(x[i] * x[i] for i in range(n))
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
        
        return slope
    
    def _calculate_grade(self, score: float) -> str:
        """Calculate letter grade from score"""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"

class MetricsReporter:
    """Generate various types of reports from metrics"""
    
    def __init__(self, metrics_collector: MetricsCollector, analyzer: MetricsAnalyzer):
        self.metrics_collector = metrics_collector
        self.analyzer = analyzer
    
    async def generate_real_time_dashboard(self) -> Dict[str, Any]:
        """Generate real-time dashboard data"""
        # Get current values for key metrics
        current_metrics = {}
        key_metrics = [
            "cpu_usage_percent", "memory_usage_percent", "active_agents_count",
            "active_guests_count", "coordination_efficiency", "guest_satisfaction_score"
        ]
        
        for metric_name in key_metrics:
            values = await self.metrics_collector.get_metric_values(metric_name)
            if values:
                current_metrics[metric_name] = values[-1].value
            else:
                current_metrics[metric_name] = 0.0
        
        # Get performance score
        performance_score = await self.analyzer.generate_performance_score()
        
        # Get recent anomalies
        anomalies = await self.analyzer.detect_anomalies()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "current_metrics": current_metrics,
            "performance_score": performance_score,
            "recent_anomalies": anomalies["anomalies"][:5],  # Last 5 anomalies
            "system_status": "healthy" if performance_score["overall_score"] > 70 else "degraded"
        }
    
    async def generate_hourly_report(self) -> Dict[str, Any]:
        """Generate hourly performance report"""
        period_start = datetime.now() - timedelta(hours=1)
        
        # Get aggregates for the hour
        report = {
            "report_type": "hourly",
            "period_start": period_start.isoformat(),
            "period_end": datetime.now().isoformat(),
            "metrics": {}
        }
        
        for metric_name in ["cpu_usage_percent", "memory_usage_percent", "coordination_tasks_total"]:
            values = await self.metrics_collector.get_metric_values(
                metric_name, start_time=period_start
            )
            
            if values:
                numeric_values = [v.value for v in values]
                report["metrics"][metric_name] = {
                    "average": statistics.mean(numeric_values),
                    "min": min(numeric_values),
                    "max": max(numeric_values),
                    "data_points": len(numeric_values)
                }
            else:
                report["metrics"][metric_name] = {
                    "average": 0.0, "min": 0.0, "max": 0.0, "data_points": 0
                }
        
        return report
    
    async def generate_daily_summary(self) -> Dict[str, Any]:
        """Generate daily performance summary"""
        period_start = datetime.now() - timedelta(days=1)
        
        # Performance trends
        trends = await self.analyzer.analyze_performance_trends(period_hours=24)
        
        # Performance score
        performance_score = await self.analyzer.generate_performance_score()
        
        # Capacity recommendations
        recommendations = await self.analyzer.generate_capacity_recommendations()
        
        # Anomaly summary
        anomalies = await self.analyzer.detect_anomalies()
        
        return {
            "report_type": "daily_summary",
            "date": datetime.now().date().isoformat(),
            "performance_trends": trends,
            "performance_score": performance_score,
            "capacity_recommendations": recommendations,
            "anomaly_summary": {
                "total_anomalies": len(anomalies["anomalies"]),
                "high_severity": len([a for a in anomalies["anomalies"] if a["severity"] == "high"]),
                "medium_severity": len([a for a in anomalies["anomalies"] if a["severity"] == "medium"])
            }
        }
    
    async def export_metrics(self, format_type: str = "json",
                           start_time: datetime = None,
                           end_time: datetime = None) -> str:
        """Export metrics in specified format"""
        if start_time is None:
            start_time = datetime.now() - timedelta(hours=24)
        if end_time is None:
            end_time = datetime.now()
        
        # Get all metric values in range
        all_metrics = {}
        for metric_name in self.metrics_collector.metric_definitions.keys():
            values = await self.metrics_collector.get_metric_values(
                metric_name, start_time=start_time, end_time=end_time
            )
            if values:
                all_metrics[metric_name] = [
                    {
                        "timestamp": v.timestamp.isoformat(),
                        "value": v.value,
                        "tags": v.tags
                    }
                    for v in values
                ]
        
        if format_type.lower() == "json":
            return json.dumps({
                "export_timestamp": datetime.now().isoformat(),
                "period_start": start_time.isoformat(),
                "period_end": end_time.isoformat(),
                "metrics": all_metrics
            }, indent=2)
        elif format_type.lower() == "csv":
            # Generate CSV format (simplified)
            csv_lines = ["timestamp,metric_name,value,tags"]
            for metric_name, values in all_metrics.items():
                for value in values:
                    tags_str = json.dumps(value["tags"]).replace('"', '""')
                    csv_lines.append(f"{value['timestamp']},{metric_name},{value['value']},\"{tags_str}\"")
            return "\\n".join(csv_lines)
        else:
            raise ValueError(f"Unsupported export format: {format_type}")

if __name__ == "__main__":
    # Example usage
    async def test_metrics():
        collector = MetricsCollector()
        analyzer = MetricsAnalyzer(collector)
        reporter = MetricsReporter(collector, analyzer)
        
        await collector.start_collection()
        
        # Record some test metrics
        for i in range(10):
            await collector.record_metric("cpu_usage_percent", 50 + i * 3)
            await collector.record_metric("memory_usage_percent", 60 + i * 2)
            await asyncio.sleep(0.1)
        
        # Generate reports
        dashboard = await reporter.generate_real_time_dashboard()
        print("Real-time Dashboard:", json.dumps(dashboard, indent=2))
        
        trends = await analyzer.analyze_performance_trends()
        print("Performance Trends:", json.dumps(trends, indent=2))
        
        score = await analyzer.generate_performance_score()
        print("Performance Score:", json.dumps(score, indent=2))
        
        await collector.stop_collection()
    
    asyncio.run(test_metrics())