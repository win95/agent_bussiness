# hotel-ai-app/app/core/graphiti_monitoring.py
"""
Monitoring and metrics for Graphiti knowledge graph operations.
Provides performance tracking and health checks.
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from collections import defaultdict

logger = logging.getLogger(__name__)

@dataclass
class GraphitiMetrics:
    """Metrics for Graphiti operations"""
    operation_type: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: Optional[float] = None
    success: bool = False
    error_message: Optional[str] = None
    query: Optional[str] = None
    result_count: int = 0
    cache_hit: bool = False
    confidence_score: Optional[float] = None

class GraphitiMonitor:
    """Monitor Graphiti performance and health"""
    
    def __init__(self):
        self.metrics_history: List[GraphitiMetrics] = []
        self.operation_counts = defaultdict(int)
        self.error_counts = defaultdict(int)
        self.performance_stats = defaultdict(list)
        self.cache_stats = {
            "hits": 0,
            "misses": 0,
            "total": 0
        }
        self.start_time = datetime.utcnow()
    
    def start_operation(self, operation_type: str, query: Optional[str] = None) -> str:
        """Start monitoring an operation"""
        operation_id = f"{operation_type}_{int(time.time() * 1000)}"
        
        metric = GraphitiMetrics(
            operation_type=operation_type,
            start_time=datetime.utcnow(),
            query=query
        )
        
        # Store in active operations
        if not hasattr(self, '_active_operations'):
            self._active_operations = {}
        self._active_operations[operation_id] = metric
        
        self.operation_counts[operation_type] += 1
        
        return operation_id
    
    def end_operation(self, operation_id: str, success: bool, result_count: int = 0, 
                      error_message: Optional[str] = None, cache_hit: bool = False,
                      confidence_score: Optional[float] = None) -> GraphitiMetrics:
        """End monitoring an operation"""
        if operation_id not in getattr(self, '_active_operations', {}):
            logger.warning(f"Operation {operation_id} not found in active operations")
            return None
        
        metric = self._active_operations[operation_id]
        metric.end_time = datetime.utcnow()
        metric.duration_ms = (metric.end_time - metric.start_time).total_seconds() * 1000
        metric.success = success
        metric.result_count = result_count
        metric.error_message = error_message
        metric.cache_hit = cache_hit
        metric.confidence_score = confidence_score
        
        # Update cache stats
        if cache_hit:
            self.cache_stats["hits"] += 1
        else:
            self.cache_stats["misses"] += 1
        self.cache_stats["total"] += 1
        
        # Update error counts
        if not success:
            self.error_counts[metric.operation_type] += 1
        
        # Store in history
        self.metrics_history.append(metric)
        
        # Update performance stats
        self.performance_stats[metric.operation_type].append(metric.duration_ms)
        
        # Remove from active operations
        del self._active_operations[operation_id]
        
        # Log performance issues
        if metric.duration_ms > 5000:  # 5 seconds threshold
            logger.warning(f"Slow operation detected: {metric.operation_type} took {metric.duration_ms:.2f}ms")
        
        return metric
    
    def get_performance_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get performance summary for the last N hours"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        recent_metrics = [m for m in self.metrics_history if m.start_time > cutoff_time]
        
        if not recent_metrics:
            return {"message": "No operations in the specified time period"}
        
        # Calculate statistics
        total_operations = len(recent_metrics)
        successful_operations = len([m for m in recent_metrics if m.success])
        failed_operations = total_operations - successful_operations
        
        # Calculate average duration by operation type
        avg_durations = {}
        for op_type in set(m.operation_type for m in recent_metrics):
            op_metrics = [m for m in recent_metrics if m.operation_type == op_type]
            if op_metrics:
                avg_durations[op_type] = sum(m.duration_ms for m in op_metrics) / len(op_metrics)
        
        # Calculate percentiles
        durations = [m.duration_ms for m in recent_metrics if m.duration_ms is not None]
        if durations:
            durations.sort()
            p50 = durations[len(durations) // 2]
            p95 = durations[int(len(durations) * 0.95)]
            p99 = durations[int(len(durations) * 0.99)] if len(durations) > 100 else max(durations)
        else:
            p50 = p95 = p99 = 0
        
        # Calculate cache hit rate
        cache_hit_rate = (self.cache_stats["hits"] / max(self.cache_stats["total"], 1)) * 100
        
        return {
            "time_period_hours": hours,
            "total_operations": total_operations,
            "successful_operations": successful_operations,
            "failed_operations": failed_operations,
            "success_rate": (successful_operations / total_operations) * 100,
            "average_duration_ms": sum(m.duration_ms for m in recent_metrics if m.duration_ms) / len(recent_metrics),
            "p50_duration_ms": p50,
            "p95_duration_ms": p95,
            "p99_duration_ms": p99,
            "cache_hit_rate": cache_hit_rate,
            "cache_hits": self.cache_stats["hits"],
            "cache_misses": self.cache_stats["misses"],
            "cache_total": self.cache_stats["total"],
            "operation_counts": dict(self.operation_counts),
            "error_counts": dict(self.error_counts),
            "avg_durations_by_type": avg_durations,
            "slow_operations": [m for m in recent_metrics if m.duration_ms > 5000]
        }
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get overall health status"""
        # Get recent performance
        recent_summary = self.get_performance_summary(1)  # Last hour
        
        if "message" in recent_summary:
            return {
                "status": "unknown",
                "message": "No recent operations"
            }
        
        # Determine health status
        success_rate = recent_summary["success_rate"]
        avg_duration = recent_summary["average_duration_ms"]
        cache_hit_rate = recent_summary["cache_hit_rate"]
        
        if success_rate >= 95 and avg_duration < 1000 and cache_hit_rate > 70:
            status = "healthy"
            status_level = "good"
        elif success_rate >= 90 and avg_duration < 2000 and cache_hit_rate > 50:
            status = "degraded"
            status_level = "warning"
        else:
            status = "unhealthy"
            status_level = "critical"
        
        return {
            "status": status,
            "status_level": status_level,
            "success_rate": success_rate,
            "average_duration_ms": avg_duration,
            "cache_hit_rate": cache_hit_rate,
            "total_operations": recent_summary["total_operations"],
            "recommendations": self._get_health_recommendations(recent_summary)
        }
    
    def _get_health_recommendations(self, summary: Dict[str, Any]) -> List[str]:
        """Generate health recommendations"""
        recommendations = []
        
        if summary["success_rate"] < 90:
            recommendations.append("Investigate high failure rate")
        
        if summary["average_duration_ms"] > 2000:
            recommendations.append("Optimize slow queries")
        
        if summary["cache_hit_rate"] < 50:
            recommendations.append("Improve cache utilization")
        
        if summary["failed_operations"] > 10:
            recommendations.append("Address frequent errors")
        
        if len(summary["slow_operations"]) > 5:
            recommendations.append("Review slow operations")
        
        return recommendations
    
    def get_operation_trends(self, days: int = 7) -> Dict[str, Any]:
        """Get operation trends over time"""
        cutoff_time = datetime.utcnow() - timedelta(days=days)
        recent_metrics = [m for m in self.metrics_history if m.start_time > cutoff_time]
        
        if not recent_metrics:
            return {"message": "No operations in the specified time period"}
        
        # Group by day
        daily_stats = defaultdict(lambda: defaultdict(list))
        for metric in recent_metrics:
            day = metric.start_time.date()
            daily_stats[day][metric.operation_type].append(metric)
        
        # Calculate trends
        trends = {}
        for day, operations in daily_stats.items():
            day_trends = {}
            for op_type, op_metrics in operations.items():
                if op_metrics:
                    day_trends[op_type] = {
                        "count": len(op_metrics),
                        "success_rate": (len([m for m in op_metrics if m.success]) / len(op_metrics)) * 100,
                        "avg_duration": sum(m.duration_ms for m in op_metrics if m.duration_ms) / len(op_metrics),
                        "cache_hit_rate": (len([m for m in op_metrics if m.cache_hit]) / len(op_metrics)) * 100
                    }
            trends[day.isoformat()] = day_trends
        
        return {
            "time_period_days": days,
            "daily_trends": trends,
            "total_days": len(trends),
            "operation_types": list(set(m.operation_type for m in recent_metrics))
        }
    
    def get_top_slow_operations(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get the slowest operations"""
        slow_ops = sorted(
            [m for m in self.metrics_history if m.duration_ms is not None],
            key=lambda x: x.duration_ms,
            reverse=True
        )[:limit]
        
        return [
            {
                "operation_type": op.operation_type,
                "duration_ms": op.duration_ms,
                "query": op.query,
                "timestamp": op.start_time.isoformat(),
                "success": op.success,
                "error_message": op.error_message,
                "result_count": op.result_count
            }
            for op in slow_ops
        ]
    
    def get_error_analysis(self, hours: int = 24) -> Dict[str, Any]:
        """Get error analysis"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        recent_errors = [m for m in self.metrics_history if m.start_time > cutoff_time and not m.success]
        
        if not recent_errors:
            return {"message": "No errors in the specified time period"}
        
        # Group errors by type
        error_types = defaultdict(list)
        for error in recent_errors:
            error_types[error.operation_type].append(error)
        
        # Analyze error patterns
        error_analysis = {}
        for op_type, errors in error_types.items():
            error_analysis[op_type] = {
                "count": len(errors),
                "error_rate": (len(errors) / max(self.operation_counts.get(op_type, 1), 1)) * 100,
                "common_errors": self._get_common_errors(errors),
                "avg_duration": sum(m.duration_ms for m in errors if m.duration_ms) / len(errors),
                "recent_errors": [e.error_message for e in errors[-5:]]  # Last 5 errors
            }
        
        return {
            "time_period_hours": hours,
            "total_errors": len(recent_errors),
            "error_rate": (len(recent_errors) / max(len(self.metrics_history), 1)) * 100,
            "error_types": error_analysis,
            "most_common_error": self._get_most_common_error(recent_errors)
        }
    
    def _get_common_errors(self, errors: List[GraphitiMetrics]) -> List[str]:
        """Get most common error messages"""
        error_messages = [e.error_message for e in errors if e.error_message]
        error_counts = defaultdict(int)
        
        for msg in error_messages:
            error_counts[msg] += 1
        
        # Return top 5 most common errors
        return [msg for msg, count in sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]]
    
    def _get_most_common_error(self, errors: List[GraphitiMetrics]) -> Optional[str]:
        """Get the most common error message"""
        error_messages = [e.error_message for e in errors if e.error_message]
        if not error_messages:
            return None
        
        error_counts = defaultdict(int)
        for msg in error_messages:
            error_counts[msg] += 1
        
        return max(error_counts.items(), key=lambda x: x[1])[0]
    
    def reset_metrics(self):
        """Reset all metrics"""
        self.metrics_history.clear()
        self.operation_counts.clear()
        self.error_counts.clear()
        self.performance_stats.clear()
        self.cache_stats = {"hits": 0, "misses": 0, "total": 0}
        self.start_time = datetime.utcnow()
        logger.info("Graphiti metrics reset")

# Global monitor instance
graphiti_monitor = GraphitiMonitor()