"""
Usage Statistics and Billing Integration for OpenAI v1 API
Comprehensive usage tracking, cost calculation, and billing management
"""

import logging
import time
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json

from api.models.model_registry import enhanced_model_registry
from api.analytics.performance import performance_analytics
from core.config import settings

logger = logging.getLogger(__name__)


class BillingPlan(Enum):
    """Billing plan types"""
    TIERED = "tiered"
    USAGE_BASED = "usage_based"
    UNLIMITED = "unlimited"
    ENTERPRISE = "enterprise"


class QuotaType(Enum):
    """Quota types"""
    REQUESTS_PER_MINUTE = "requests_per_minute"
    REQUESTS_PER_HOUR = "requests_per_hour"
    REQUESTS_PER_DAY = "requests_per_day"
    TOKENS_PER_MONTH = "tokens_per_month"
    COST_PER_MONTH = "cost_per_month"
    CONCURRENT_REQUESTS = "concurrent_requests"


@dataclass
class BillingQuota:
    """Billing quota configuration"""
    quota_type: QuotaType
    limit: int
    current_usage: int = 0
    reset_frequency: str = "monthly"  # daily, weekly, monthly
    next_reset: datetime = field(default_factory=datetime.utcnow)
    overage_policy: str = "block"  # block, throttle, allow_with_overage
    warning_threshold: float = 0.8  # Warning at 80% of quota


@dataclass
class UserQuota:
    """User-specific quota tracking"""
    user_id: str
    billing_plan: BillingPlan
    quotas: Dict[str, BillingQuota] = field(default_factory=dict)
    custom_limits: Dict[str, Any] = field(default_factory=dict)
    usage_start_date: datetime = field(default_factory=datetime.utcnow)
    total_cost_usd: float = 0.0
    invoice_history: List[Dict[str, Any]] = field(default_factory=list)
    
    def get_quota_usage(self, quota_type: QuotaType) -> Tuple[float, bool]:
        """Get current usage percentage and if over limit"""
        quota = self.quotas.get(quota_type.value)
        if not quota:
            return 0.0, False
        
        usage_percentage = quota.current_usage / quota.limit if quota.limit > 0 else 1.0
        is_over = quota.current_usage > quota.limit
        
        return usage_percentage, is_over


@dataclass
class UsageStatistics:
    """Usage statistics for billing and analytics"""
    user_id: Optional[str] = None
    model_id: Optional[str] = None
    time_period: str = "24h"  # 1h, 24h, 7d, 30d
    start_time: datetime = field(default_factory=datetime.utcnow)
    end_time: datetime = field(default_factory=datetime.utcnow)
    
    # Request statistics
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    error_requests: int = 0
    
    # Token statistics
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    
    # Function calling statistics
    function_calls_total: int = 0
    function_calls_successful: int = 0
    parallel_function_calls: int = 0
    
    # Streaming statistics
    streaming_requests: int = 0
    streaming_tokens: int = 0
    
    # Performance statistics
    average_response_time_ms: float = 0.0
    p95_response_time_ms: float = 0.0
    p99_response_time_ms: float = 0.0
    
    # Cost statistics
    estimated_cost_usd: float = 0.0
    cost_breakdown: Dict[str, float] = field(default_factory=dict)
    
    # Cache statistics
    cache_hits: int = 0
    cache_misses: int = 0
    cache_hit_rate: float = 0.0
    
    # Session statistics
    unique_users: int = 0
    unique_sessions: int = 0
    average_session_duration_minutes: float = 0.0
    
    generated_at: datetime = field(default_factory=datetime.utcnow)


class UsageTracker:
    """
    Usage tracking and billing system for OpenAI v1 API
    Real-time usage monitoring with quota management and cost calculation
    """
    
    def __init__(self):
        self.model_registry = enhanced_model_registry
        self.performance_analytics = performance_analytics
        self.logger = logger
        self.user_quotas: Dict[str, UserQuota] = {}
        self.usage_statistics: Dict[str, UsageStatistics] = {}
        self.billing_settings = {
            "default_plan": BillingPlan.TIERED,
            "default_quotas": {
                QuotaType.REQUESTS_PER_MINUTE: BillingQuota(
                    quota_type=QuotaType.REQUESTS_PER_MINUTE,
                    limit=60,
                    warning_threshold=0.8
                ),
                QuotaType.REQUESTS_PER_HOUR: BillingQuota(
                    quota_type=QuotaType.REQUESTS_PER_HOUR,
                    limit=3600,
                    warning_threshold=0.8
                ),
                QuotaType.REQUESTS_PER_DAY: BillingQuota(
                    quota_type=QuotaType.REQUESTS_PER_DAY,
                    limit=86400,
                    warning_threshold=0.8
                ),
                QuotaType.TOKENS_PER_MONTH: BillingQuota(
                    quota_type=QuotaType.TOKENS_PER_MONTH,
                    limit=1000000,  # 1M tokens
                    warning_threshold=0.8
                ),
                QuotaType.CONCURRENT_REQUESTS: BillingQuota(
                    quota_type=QuotaType.CONCURRENT_REQUESTS,
                    limit=10,
                    warning_threshold=0.8
                )
            },
            "enterprise_quotas": {
                QuotaType.REQUESTS_PER_MINUTE: BillingQuota(
                    quota_type=QuotaType.REQUESTS_PER_MINUTE,
                    limit=120,
                    warning_threshold=0.8
                ),
                QuotaType.REQUESTS_PER_HOUR: BillingQuota(
                    quota_type=QuotaType.REQUESTS_PER_HOUR,
                    limit=7200,
                    warning_threshold=0.8
                ),
                QuotaType.TOKENS_PER_MONTH: BillingQuota(
                    quota_type=QuotaType.TOKENS_PER_MONTH,
                    limit=5000000,  # 5M tokens
                    warning_threshold=0.8
                )
            }
        }
        
        # Initialize system quotas
        self._initialize_default_quotas()
    
    def _initialize_default_quotas(self):
        """Initialize default user quotas for development"""
        
        # Create a default user for development
        default_user = UserQuota(
            user_id="default_user",
            billing_plan=self.billing_settings["default_plan"]
        )
        default_user.quotas = self.billing_settings["default_quotas"].copy()
        
        # Add to user quotas
        self.user_quotas["default_user"] = default_user
        
        self.logger.info("Initialized default user quotas for development")
    
    def track_usage(
        self,
        user_id: Optional[str] = None,
        model_id: str = "pms-agent",
        request_id: Optional[str] = None,
        tokens_used: int = 0,
        function_calls_count: int = 0,
        response_time_ms: float = 0.0,
        success: bool = True,
        error_type: Optional[str] = None,
        streaming: bool = False,
        cache_hit: bool = False,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Track usage and update quotas"""
        
        user_id = user_id or "default_user"
        
        # Get or create user quota
        if user_id not in self.user_quotas:
            self.user_quotas[user_id] = UserQuota(
                user_id=user_id,
                billing_plan=self.billing_settings["default_plan"]
            )
            self.user_quotas[user_id].quotas = self.billing_settings["default_quotas"].copy()
        
        user_quota = self.user_quotas[user_id]
        
        # Calculate costs
        model_config = self.model_registry.models.get(model_id)
        cost_usd = 0.0
        
        if model_config and model_config.pricing:
            input_cost = (tokens_used / 1000) * model_config.pricing.input_token_price
            output_cost = (tokens_used / 1000) * model_config.pricing.output_token_price
            cost_usd = input_cost + output_cost
            
            # Add function calling costs
            if function_calls_count > 0:
                function_cost = function_calls_count * model_config.pricing.function_call_price
                cost_usd += function_cost
        
        user_quota.total_cost_usd += cost_usd
        
        # Update quotas
        for quota_type, quota in user_quota.quotas.items():
            quota.current_usage += 1
            
            # Check if quota is exceeded
            usage_pct, is_over = user_quota.get_quota_usage(quota_type)
            if is_over and quota.overage_policy == "block":
                return {
                    "blocked": True,
                    "reason": f"Quota exceeded for {quota_type.value}",
                    "quota_type": quota_type.value,
                    "current_usage": quota.current_usage,
                    "limit": quota.limit
                }
        
        # Track performance analytics
        self.performance_analytics.track_request(
            model_id=model_id,
            request_id=request_id or str(uuid4()),
            start_time=time.time() - response_time_ms / 1000,
            success=success,
            error_type=error_type,
            tokens_processed=tokens_used,
            function_calls_count=function_calls_count,
            streaming=streaming,
            cache_hit=cache_hit,
            user_id=user_id,
            session_id=session_id
        )
        
        return {
            "tracked": True,
            "user_id": user_id,
            "cost_usd": cost_usd,
            "quotas_remaining": {
                quota_type.value: {
                    "remaining": quota.limit - quota.current_usage,
                    "percentage": usage_pct
                }
                for quota_type, quota in user_quota.quotas.items()
            }
        }
    
    def get_user_quota_status(self, user_id: str) -> Dict[str, Any]:
        """Get current quota status for a user"""
        
        user_quota = self.user_quotas.get(user_id)
        if not user_quota:
            return {"error": "User not found"}
        
        quota_status = {}
        for quota_type, quota in user_quota.quotas.items():
            usage_pct, is_over = user_quota.get_quota_usage(quota_type)
            
            quota_status[quota_type.value] = {
                "limit": quota.limit,
                "current_usage": quota.current_usage,
                "remaining": max(0, quota.limit - quota.current_usage),
                "usage_percentage": usage_pct,
                "is_over_limit": is_over,
                "is_warning": usage_pct >= quota.warning_threshold,
                "next_reset": quota.next_reset.isoformat(),
                "policy": quota.overage_policy
            }
        
        return {
            "user_id": user_id,
            "billing_plan": user_quota.billing_plan.value,
            "quotas": quota_status,
            "total_cost_usd": user_quota.total_cost_usd,
            "invoice_history": user_quota.invoice_history
        }
    
    def generate_invoice(self, user_id: str, period_start: datetime, period_end: datetime) -> Dict[str, Any]:
        """Generate invoice for billing period"""
        
        user_quota = self.user_quotas.get(user_id)
        if not user_quota:
            return {"error": "User not found"}
        
        # Calculate usage for the period
        period_stats = self.get_usage_statistics(
            user_id=user_id,
            start_time=period_start,
            end_time=period_end
        )
        
        # Create invoice
        invoice = {
            "invoice_id": f"INV_{user_id}_{int(time.time())}",
            "user_id": user_id,
            "billing_plan": user_quota.billing_plan.value,
            "period": {
                "start": period_start.isoformat(),
                "end": period_end.isoformat(),
                "days": (period_end - period_start).days
            },
            "usage_summary": {
                "total_requests": period_stats.total_requests,
                "successful_requests": period_stats.successful_requests,
                "failed_requests": period_stats.failed_requests,
                "total_tokens": period_stats.total_tokens,
                "input_tokens": period_stats.input_tokens,
                "output_tokens": period_stats.output_tokens,
                "function_calls": period_stats.function_calls_total,
                "streaming_requests": period_stats.streaming_requests,
                "cache_hit_rate": period_stats.cache_hit_rate,
                "estimated_cost_usd": period_stats.estimated_cost_usd
            },
            "cost_breakdown": period_stats.cost_breakdown,
            "total_cost_usd": period_stats.estimated_cost_usd,
            "generated_at": datetime.utcnow().isoformat(),
            "status": "pending"
        }
        
        # Add to user's invoice history
        user_quota.invoice_history.append(invoice)
        
        return invoice
    
    def get_usage_statistics(
        self,
        user_id: Optional[str] = None,
        model_id: Optional[str] = None,
        time_period: str = "24h",
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> UsageStatistics:
        """Generate comprehensive usage statistics"""
        
        user_id = user_id or "default_user"
        model_id = model_id or "pms-agent"
        
        # Calculate time range
        if not start_time:
            if time_period == "1h":
                start_time = datetime.utcnow() - timedelta(hours=1)
            elif time_period == "24h":
                start_time = datetime.utcnow() - timedelta(days=1)
            elif time_period == "7d":
                start_time = datetime.utcnow() - timedelta(days=7)
            elif time_period == "30d":
                start_time = datetime.utcnow() - timedelta(days=30)
        
        if not end_time:
            end_time = datetime.utcnow()
        
        # Get performance data
        perf_metrics = self.performance_analytics.get_model_performance(model_id)
        model_config = self.model_registry.models.get(model_id)
        
        # Initialize statistics
        stats = UsageStatistics(
            user_id=user_id,
            model_id=model_id,
            time_period=time_period,
            start_time=start_time,
            end_time=end_time
        )
        
        # Aggregate from recent requests
        recent_cutoff = datetime.utcnow() - timedelta(days=1) if time_period in ["24h", "7d"] else datetime.utcnow() - timedelta(days=30)
        
        user_quota = self.user_quotas.get(user_id)
        recent_requests = [req for req in self.performance_analytics.recent_requests 
                          if req.model_id == model_id and 
                          req.user_id == user_id and
                          req.timestamp >= recent_cutoff]
        
        if recent_requests:
            # Basic statistics
            stats.total_requests = len(recent_requests)
            stats.successful_requests = sum(1 for req in recent_requests if req.success)
            stats.failed_requests = sum(1 for req in recent_requests if not req.success)
            stats.error_requests = sum(1 for req in recent_requests if req.error_type)
            
            # Token statistics
            stats.input_tokens = sum(req.tokens_processed // 2 for req in recent_requests)  # Approximate input/output split
            stats.output_tokens = sum(req.tokens_processed // 2 for req in recent_requests)
            stats.total_tokens = stats.input_tokens + stats.output_tokens
            
            # Function calling
            stats.function_calls_total = sum(req.function_calls_count for req in recent_requests)
            stats.function_calls_successful = sum(1 for req in recent_requests if req.function_calls_count > 0)
            stats.parallel_function_calls = sum(1 for req in recent_requests if getattr(req, 'parallel_tool_calls', False))
            
            # Streaming
            stats.streaming_requests = sum(1 for req in recent_requests if getattr(req, 'streaming', False))
            stats.streaming_tokens = sum(req.tokens_processed for req in recent_requests if getattr(req, 'streaming', False))
            
            # Performance
            response_times = [req.response_time_ms for req in recent_requests if req.success]
            if response_times:
                stats.average_response_time_ms = statistics.mean(response_times)
                stats.p95_response_time_ms = self.performance_analytics._calculate_percentile(response_times, 95)
                stats.p99_response_time_ms = self.performance_analytics._calculate_percentile(response_times, 99)
            
            # Cache
            stats.cache_hits = sum(1 for req in recent_requests if getattr(req, 'cache_hit', False))
            stats.cache_misses = len(recent_requests) - stats.cache_hits
            stats.cache_hit_rate = stats.cache_hits / len(recent_requests) if recent_requests else 0
            
            # Sessions
            unique_sessions = len(set(getattr(req, 'session_id', None) for req in recent_requests))
            unique_users = len(set(req.user_id for req in recent_requests))
            
            # Cost calculation
            if model_config and model_config.pricing:
                input_cost = (stats.input_tokens / 1000) * model_config.pricing.input_token_price
                output_cost = (stats.output_tokens / 1000) * model_config.pricing.output_token_price
                function_cost = stats.function_calls_total * model_config.pricing.function_call_price
                stats.estimated_cost_usd = input_cost + output_cost + function_cost
                
                stats.cost_breakdown = {
                    "input_tokens_cost": input_cost,
                    "output_tokens_cost": output_cost,
                    "function_calls_cost": function_cost
                }
        
        stats.generated_at = datetime.utcnow()
        
        return stats
    
    def get_billing_report(self, user_id: str, period: str = "monthly") -> Dict[str, Any]:
        """Generate comprehensive billing report"""
        
        user_quota = self.user_quotas.get(user_id)
        if not user_quota:
            return {"error": "User not found"}
        
        # Calculate period
        if period == "monthly":
            start_date = datetime.utcnow().replace(day=1)
            end_date = datetime.utcnow()
        else:
            # Implement other periods as needed
            return {"error": "Period not supported yet"}
        
        # Generate statistics for the period
        usage_stats = self.get_usage_statistics(
            user_id=user_id,
            start_time=start_date,
            end_time=end_date
        )
        
        # Get current quotas
        quota_statuses = {}
        for quota_type, quota in user_quota.quotas.items():
            usage_pct, is_over = user_quota.get_quota_usage(quota_type)
            quota_statuses[quota_type.value] = {
                "limit": quota.limit,
                "current_usage": quota.current_usage,
                "remaining": max(0, quota.limit - quota.current_usage),
                "usage_percentage": usage_pct,
                "is_over_limit": is_over,
                "is_warning": usage_pct >= quota.warning_threshold
            }
        
        # Generate invoice if needed
        invoice = None
        if end_date >= datetime.utcnow().replace(day=1, month=end_date.month, year=end_date.year):
            invoice = self.generate_invoice(user_id, start_date, end_date)
        
        return {
            "user_id": user_id,
            "billing_plan": user_quota.billing_plan.value,
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
                "type": period
            },
            "usage_summary": usage_stats.__dict__,
            "quota_statuses": quota_statuses,
            "total_cost_usd": user_quota.total_cost_usd,
            "invoice": invoice,
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def update_user_quota(
        self,
        user_id: str,
        billing_plan: Optional[BillingPlan] = None,
        quotas: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Update user quota configuration"""
        
        if user_id not in self.user_quotas:
            self.user_quotas[user_id] = UserQuota(user_id=user_id)
        
        user_quota = self.user_quotas[user_id]
        
        if billing_plan:
            user_quota.billing_plan = billing_plan
        
        if quotas:
            # Update specific quotas
            for quota_type, quota_config in quotas.items():
                if quota_type in user_quota.quotas:
                    current_quota = user_quota.quotas[quota_type]
                    # Preserve current usage
                    updated_quota = BillingQuota(
                        quota_type=quota_config.quota_type,
                        limit=quota_config.limit,
                        current_usage=current_quota.current_usage,
                        warning_threshold=quota_config.warning_threshold,
                        overage_policy=quota_config.overage_policy,
                        next_reset=current_quota.next_reset
                    )
                    user_quota.quotas[quota_type] = updated_quota
        
        return {
            "user_id": user_id,
            "updated": True,
            "billing_plan": user_quota.billing_plan.value,
            "quotas": {
                quota_type.value: quota.__dict__ 
                for quota_type, quota in user_quota.quotas.items()
            }
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for usage tracking system"""
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "components": {
                "user_quota_tracking": "operational",
                "usage_statistics": "operational",
                "billing_integration": "operational",
                "performance_analytics": "operational"
            },
            "metrics": {
                "total_users": len(self.user_quotas),
                "total_quotas_configured": sum(len(uq.quotas) for uq in self.user_quotas.values()),
                "active_quotas": sum(1 for uq in self.user_quotas.values() if self._is_quota_active(uq))
            },
            "settings": self.billing_settings
        }
    
    def _is_quota_active(self, user_quota: UserQuota) -> bool:
        """Check if any quota is actively being used"""
        
        if not user_quota.billing_plan == BillingPlan.UNLIMITED:
            return True
        
        # For tiered/usage-based plans, check if there's been recent activity
        if hasattr(self, 'last_user_activity'):
            recent_activity = (datetime.utcnow() - self.last_user_activity).total_seconds() < 3600  # 1 hour
        else:
            recent_activity = False
        
        return recent_activity


# Global usage tracker instance
usage_tracker = UsageTracker()