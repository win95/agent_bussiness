"""
Performance Analytics and Metrics for OpenAI v1 API
Comprehensive analytics system for model performance, usage tracking, and business insights
"""

import logging
import time
import asyncio
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict, deque
import json
import statistics

from api.models.model_registry import enhanced_model_registry
from core.config import settings
from models.api.openai_v1 import ChatCompletionRequest, ChatCompletionResponse

logger = logging.getLogger(__name__)


@dataclass
class RequestMetrics:
    """Individual request metrics"""
    timestamp: datetime
    model_id: str
    request_id: str
    response_time_ms: float
    tokens_processed: int
    success: bool
    error_type: Optional[str] = None
    endpoint: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    function_calls_count: int = 0
    streaming: bool = False
    parallel_tool_calls: bool = False
    cache_hit: bool = False


@dataclass
class PerformanceMetrics:
    """Aggregated performance metrics"""
    time_window: timedelta
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    average_response_time_ms: float = 0.0
    median_response_time_ms: float = 0.0
    p95_response_time_ms: float = 0.0
    p99_response_time_ms: float = 0.0
    min_response_time_ms: float = float('inf')
    max_response_time_ms: float = 0.0
    total_tokens_processed: int = 0
    tokens_per_second: float = 0.0
    error_types: Dict[str, int] = field(default_factory=dict)
    endpoint_usage: Dict[str, int] = field(default_factory=dict)
    function_calling_stats: Dict[str, Any] = field(default_factory=dict)
    streaming_stats: Dict[str, Any] = field(default_factory=dict)
    cache_stats: Dict[str, Any] = field(default_factory=dict)
    cost_estimates: Dict[str, float] = field(default_factory=dict)
    last_updated: datetime = field(default_factory=datetime.utcnow)


@dataclass
class BusinessInsights:
    """Business intelligence insights"""
    peak_usage_hours: List[int] = field(default_factory=list)
    most_used_functions: List[Dict[str, Any]] = field(default_factory=list)
    user_satisfaction_scores: List[Dict[str, float]] = field(default_factory=list)
    conversion_funnel_metrics: Dict[str, Any] = field(default_factory=dict)
    agent_performance_metrics: Dict[str, Any] = field(default_factory=dict)
    cost_efficiency_metrics: Dict[str, Any] = field(default_factory=dict)
    quality_metrics: Dict[str, Any] = field(default_factory=dict)


class PerformanceAnalytics:
    """
    Performance analytics system for OpenAI v1 API
    Real-time monitoring, metrics aggregation, and business insights
    """
    
    def __init__(self):
        self.model_registry = enhanced_model_registry
        self.logger = logger
        self.recent_requests: deque = deque(maxlen=1000)  # Last 1000 requests
        self.request_metrics: List[RequestMetrics] = []
        self.performance_metrics: Dict[str, PerformanceMetrics] = {}
        self.business_insights: Dict[str, BusinessInsights] = {}
        self.analytics_callbacks: List[Callable] = []
        
        # Initialize metrics for each model
        for model_id in self.model_registry.models.keys():
            self.performance_metrics[model_id] = PerformanceMetrics(time_window=timedelta(minutes=5))
            self.business_insights[model_id] = BusinessInsights()
    
    def track_request(
        self,
        model_id: str,
        request_id: str,
        start_time: float,
        success: bool = True,
        error_type: Optional[str] = None,
        endpoint: str = "chat/completions",
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        tokens_processed: int = 0,
        function_calls_count: int = 0,
        streaming: bool = False,
        parallel_tool_calls: bool = False,
        cache_hit: bool = False
    ) -> None:
        """Track an individual request's performance"""
        
        end_time = time.time()
        response_time_ms = (end_time - start_time) * 1000
        
        request_metric = RequestMetrics(
            timestamp=datetime.utcnow(),
            model_id=model_id,
            request_id=request_id,
            response_time_ms=response_time_ms,
            tokens_processed=tokens_processed,
            success=success,
            error_type=error_type,
            endpoint=endpoint,
            user_id=user_id,
            session_id=session_id,
            function_calls_count=function_calls_count,
            streaming=streaming,
            parallel_tool_calls=parallel_tool_calls,
            cache_hit=cache_hit
        )
        
        # Add to recent requests
        self.recent_requests.append(request_metric)
        
        # Update model metrics
        if model_id not in self.performance_metrics:
            self.performance_metrics[model_id] = PerformanceMetrics(time_window=timedelta(minutes=5))
        
        self._update_model_metrics(model_id, request_metric)
        
        # Trigger analytics callbacks
        for callback in self.analytics_callbacks:
            try:
                callback(request_metric)
            except Exception as e:
                self.logger.error(f"Analytics callback error: {e}")
    
    def _update_model_metrics(self, model_id: str, request_metric: RequestMetrics) -> None:
        """Update performance metrics for a specific model"""
        
        metrics = self.performance_metrics[model_id]
        model_config = self.model_registry.models.get(model_id)
        
        if not model_config:
            return
        
        # Update basic metrics
        metrics.total_requests += 1
        if request_metric.success:
            metrics.successful_requests += 1
        else:
            metrics.failed_requests += 1
            
            # Track error types
            if request_metric.error_type:
                metrics.error_types[request_metric.error_type] = metrics.error_types.get(request_metric.error_type, 0) + 1
        
        # Update response time statistics
        response_times = [req.response_time_ms for req in self.recent_requests if req.model_id == model_id and req.success]
        if response_times:
            metrics.average_response_time_ms = statistics.mean(response_times)
            metrics.median_response_time_ms = statistics.median(response_times)
            metrics.p95_response_time_ms = self._calculate_percentile(response_times, 95)
            metrics.p99_response_time_ms = self._calculate_percentile(response_times, 99)
            metrics.min_response_time_ms = min(response_times)
            metrics.max_response_time_ms = max(response_times)
        
        # Update token metrics
        metrics.total_tokens_processed += request_metric.tokens_processed
        
        # Calculate tokens per second (last 5 minutes)
        recent_tokens = [req.tokens_processed for req in self.recent_requests 
                           if req.model_id == model_id and 
                           (datetime.utcnow() - req.timestamp).total_seconds() < 300]
        
        if recent_tokens:
            recent_time_span = sum(1 for req in self.recent_requests 
                               if req.model_id == model_id and 
                               (datetime.utcnow() - req.timestamp).total_seconds() < 300)
            if recent_time_span > 0:
                metrics.tokens_per_second = sum(recent_tokens) / recent_time_span
        
        # Update function calling stats
        metrics.function_calling_stats['total_function_calls'] += request_metric.function_calls_count
        metrics.function_calling_stats['successful_function_calls'] += 1 if request_metric.success else 0
        metrics.function_calling_stats['parallel_executions'] += 1 if request_metric.parallel_tool_calls else 0
        
        # Update streaming stats
        metrics.streaming_stats['streaming_requests'] += 1 if request_metric.streaming else 0
        
        # Update cache stats
        metrics.cache_stats['cache_hits'] += 1 if request_metric.cache_hit else 0
        
        # Update cost estimates
        if model_config.pricing:
            input_cost = (request_metric.tokens_processed / 1000) * model_config.pricing.input_token_price
            output_cost = (request_metric.tokens_processed / 1000) * model_config.pricing.output_token_price
            metrics.cost_estimates['total_cost_usd'] += input_cost + output_cost
        
        metrics.last_updated = datetime.utcnow()
    
    def _calculate_percentile(self, values: List[float], percentile: int) -> float:
        """Calculate percentile value"""
        if not values:
            return 0.0
        
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile / 100)
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    def get_model_performance(self, model_id: str) -> Dict[str, Any]:
        """Get performance metrics for a specific model"""
        
        metrics = self.performance_metrics.get(model_id)
        if not metrics:
            return {"error": "Model not found"}
        
        # Calculate additional metrics
        success_rate = (metrics.successful_requests / metrics.total_requests * 100) if metrics.total_requests > 0 else 0
        error_rate = (metrics.failed_requests / metrics.total_requests * 100) if metrics.total_requests > 0 else 0
        
        return {
            "model_id": model_id,
            "time_window_minutes": metrics.time_window.total_seconds() / 60,
            "total_requests": metrics.total_requests,
            "successful_requests": metrics.successful_requests,
            "failed_requests": metrics.failed_requests,
            "success_rate_percent": success_rate,
            "error_rate_percent": error_rate,
            "response_time": {
                "average_ms": round(metrics.average_response_time_ms, 2),
                "median_ms": round(metrics.median_response_time_ms, 2),
                "p95_ms": round(metrics.p95_response_time_ms, 2),
                "p99_ms": round(metrics.p99_response_time_ms, 2),
                "min_ms": round(metrics.min_response_time_ms, 2),
                "max_ms": round(metrics.max_response_time_ms, 2)
            },
            "tokens": {
                "total_processed": metrics.total_tokens_processed,
                "tokens_per_second": round(metrics.tokens_per_second, 2)
            },
            "function_calling": metrics.function_calling_stats,
            "streaming": metrics.streaming_stats,
            "cache_performance": metrics.cache_stats,
            "cost_estimates": metrics.cost_estimates,
            "error_types": metrics.error_types,
            "last_updated": metrics.last_updated.isoformat()
        }
    
    def get_real_time_metrics(self, model_id: Optional[str] = None) -> Dict[str, Any]:
        """Get real-time metrics across all models or specific model"""
        
        real_time_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "models": {},
            "system": {
                "total_requests_last_minute": 0,
                "active_requests": len(self.recent_requests),
                "memory_usage_mb": self._get_memory_usage(),
                "queue_depth": 0
            }
        }
        
        # Calculate requests in last minute
        one_minute_ago = datetime.utcnow() - timedelta(minutes=1)
        recent_minute_requests = [
            req for req in self.recent_requests 
            if req.timestamp >= one_minute_ago
        ]
        
        models_to_check = [model_id] if model_id else list(self.model_registry.models.keys())
        for model_id in models_to_check:
            model_requests = [req for req in recent_minute_requests if req.model_id == model_id]
            
            real_time_data["system"]["total_requests_last_minute"] += len(model_requests)
            
            if model_requests:
                response_times = [req.response_time_ms for req in model_requests]
                real_time_data["models"][model_id] = {
                    "requests_last_minute": len(model_requests),
                    "average_response_time_ms": round(statistics.mean(response_times), 2) if response_times else 0,
                    "success_rate_percent": 100,  # Real-time, assume 100% success
                    "active_requests": len(model_requests)
                }
        
        return real_time_data
    
    def _get_memory_usage(self) -> float:
        """Estimate current memory usage"""
        import psutil
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            return memory_info.rss / (1024 * 1024)  # Convert to MB
        except:
            return 0.0
    
    def get_business_insights(self, model_id: str, time_range: str = "24h") -> Dict[str, Any]:
        """Generate business intelligence insights"""
        
        insights = self.business_insights.get(model_id)
        if not insights:
            return {"error": "Model not found"}
        
        # Get time-based data
        time_delta = timedelta(hours=24) if time_range == "24h" else timedelta(days=7)
        cutoff_time = datetime.utcnow() - time_delta
        
        recent_requests = [
            req for req in self.recent_requests 
            if req.model_id == model_id and req.timestamp >= cutoff_time
        ]
        
        if not recent_requests:
            return {"message": "No data available for time range"}
        
        # Generate insights
        self._generate_usage_patterns(insights, recent_requests)
        self._generate_function_insights(insights, recent_requests)
        self._generate_performance_insights(insights, recent_requests)
        self._generate_cost_insights(insights, recent_requests, model_id)
        
        return {
            "model_id": model_id,
            "time_range": time_range,
            "insights": insights.__dict__,
            "data_points": len(recent_requests),
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def _generate_usage_patterns(self, insights: BusinessInsights, requests: List[RequestMetrics]) -> None:
        """Generate usage pattern insights"""
        
        # Hourly usage patterns
        hourly_usage = defaultdict(int)
        for req in requests:
            hour = req.timestamp.hour
            hourly_usage[hour] += 1
        
        # Peak hours
        sorted_hours = sorted(hourly_usage.items(), key=lambda x: x[1], reverse=True)
        insights.peak_usage_hours = [hour for hour, count in sorted_hours[:6]]
        
        # Day of week patterns
        weekday_usage = defaultdict(int)
        weekend_usage = defaultdict(int)
        for req in requests:
            if req.timestamp.weekday() < 5:  # Monday-Friday
                weekday_usage[req.timestamp.weekday()] += 1
            else:  # Saturday-Sunday
                weekend_usage[req.timestamp.weekday()] += 1
        
        insights.weekday_vs_weekend_ratio = {
            "weekday_total": sum(weekday_usage.values()),
            "weekend_total": sum(weekend_usage.values()),
            "peak_weekday": max(weekday_usage.values()) if weekday_usage else 0,
            "peak_weekend": max(weekend_usage.values()) if weekend_usage else 0
        }
    
    def _generate_function_insights(self, insights: BusinessInsights, requests: List[RequestMetrics]) -> None:
        """Generate function calling insights"""
        
        function_requests = [req for req in requests if req.function_calls_count > 0]
        
        if not function_requests:
            return
        
        # Most used functions
        function_usage = defaultdict(int)
        for req in function_requests:
            # Extract function names from request (would need to be passed in track_request)
            # For now, track basic function call metrics
            function_usage['function_calls'] += req.function_calls_count
        
        insights.most_used_functions = [
            {"function": func, "count": count} 
            for func, count in sorted(function_usage.items(), key=lambda x: x[1], reverse=True)[:5]
        ]
        
        # Function success rates
        successful_function_calls = [req for req in function_requests if req.success]
        insights.function_success_rate = len(successful_function_calls) / len(function_requests) * 100 if function_requests else 0
        
        # Parallel vs sequential execution
        parallel_calls = [req for req in function_requests if req.parallel_tool_calls]
        insights.parallel_execution_rate = len(parallel_calls) / len(function_requests) * 100 if function_requests else 0
    
    def _generate_performance_insights(self, insights: BusinessInsights, requests: List[RequestMetrics]) -> None:
        """Generate performance insights"""
        
        if not requests:
            return
        
        response_times = [req.response_time_ms for req in requests]
        
        # Performance classification
        if response_times:
            avg_time = statistics.mean(response_times)
            insights.response_performance_classification = self._classify_performance(avg_time)
            
            # Performance trends
            recent_times = response_times[-100:] if len(response_times) > 100 else response_times
            older_times = response_times[:-100] if len(response_times) > 100 else []
            
            if recent_times and older_times:
                recent_avg = statistics.mean(recent_times)
                older_avg = statistics.mean(older_times)
                insights.performance_trend = "improving" if recent_avg < older_avg else "degrading"
        
        # Anomalies detection
        if len(response_times) > 10:
            q1, q3 = statistics.quantiles(response_times, [0.25, 0.75])
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            
            outliers = [req for req in requests if req.response_time_ms < lower_bound or req.response_time_ms > upper_bound]
            insights.anomalies_detected = len(outliers) > 0
            insights.anomaly_count = len(outliers)
    
    def _classify_performance(self, avg_time_ms: float) -> str:
        """Classify performance based on response time"""
        if avg_time_ms < 500:
            return "excellent"
        elif avg_time_ms < 1000:
            return "good"
        elif avg_time_ms < 2000:
            return "acceptable"
        elif avg_time_ms < 5000:
            return "slow"
        else:
            return "very_slow"
    
    def _generate_cost_insights(self, insights: BusinessInsights, requests: List[RequestMetrics], model_id: str) -> None:
        """Generate cost analysis insights"""
        
        model_config = self.model_registry.models.get(model_id)
        if not model_config or not model_config.pricing:
            return
        
        # Calculate cost trends
        daily_costs = defaultdict(float)
        for req in requests:
            date_key = req.timestamp.date().isoformat()
            # Approximate cost (would need actual token counts)
            estimated_tokens = req.tokens_processed
            cost_per_request = (estimated_tokens / 1000) * (
                model_config.pricing.input_token_price + model_config.pricing.output_token_price
            )
            daily_costs[date_key] += cost_per_request
        
        if daily_costs:
            costs_list = sorted(daily_costs.values())
            insights.cost_analysis = {
                "daily_average": statistics.mean(costs_list),
                "daily_max": max(costs_list),
                "daily_min": min(costs_list),
                "cost_trend": self._calculate_trend(costs_list[-7:])  # Last 7 days
            }
    
    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend from recent values"""
        if len(values) < 2:
            return "stable"
        
        # Simple linear regression for trend
        n = len(values)
        x_mean = (n - 1) / 2
        y_mean = statistics.mean(values)
        
        numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            return "stable"
        
        slope = numerator / denominator
        
        if slope > 0.01:
            return "increasing"
        elif slope < -0.01:
            return "decreasing"
        else:
            return "stable"
    
    def add_analytics_callback(self, callback: Callable) -> None:
        """Add custom analytics callback"""
        self.analytics_callbacks.append(callback)
        self.logger.info(f"Added analytics callback: {callback.__name__}")
    
    def export_analytics_report(self, model_id: Optional[str] = None, format: str = "json") -> str:
        """Export comprehensive analytics report"""
        
        report_data = {
            "generated_at": datetime.utcnow().isoformat(),
            "report_version": "2.0.0",
            "models": {},
            "real_time_metrics": self.get_real_time_metrics(model_id),
            "business_insights": {}
        }
        
        models_to_export = [model_id] if model_id else list(self.model_registry.models.keys())
        for model_id in models_to_export:
            report_data["models"][model_id] = {
                "performance_metrics": self.get_model_performance(model_id),
                "business_insights": self.get_business_insights(model_id)
            }
        
        if format.lower() == "json":
            return json.dumps(report_data, indent=2, default=str)
        else:
            return json.dumps(report_data, indent=2, default=str)
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for analytics system"""
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "components": {
                "model_registry": "operational",
                "metrics_store": "operational",
                "analytics_engine": "operational",
                "memory_usage_mb": self._get_memory_usage(),
                "recent_requests_tracked": len(self.recent_requests),
                "models_tracked": len(self.performance_metrics)
            },
            "performance": {
                "requests_tracked_total": sum(len([req for req in self.recent_requests if req.model_id == model_id]) 
                                      for model_id in self.model_registry.models.keys()),
                "callback_count": len(self.analytics_callbacks)
            }
        }


# Global analytics instance
performance_analytics = PerformanceAnalytics()