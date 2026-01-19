"""
Trace Context Management for Distributed Tracing

Provides W3C Trace-Context header management and context propagation
across async boundaries in the Hotel AI system.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
import logging
from contextvars import ContextVar, copy_context
import uuid
import json

logger = logging.getLogger(__name__)

# Context variable for trace propagation
trace_context: ContextVar[Dict[str, Any]] = ContextVar('trace_context', default={})

class TraceContext:
    """Trace context for distributed tracing."""
    
    def __init__(
        self,
        trace_id: str,
        span_id: Optional[str] = None,
        parent_span_id: Optional[str] = None,
        baggage: Dict[str, str] = field(default_factory=dict),
        headers: Dict[str, str] = field(default_factory=dict),
        sampling_decision: Optional[str] = None
        flags: Dict[str, str] = field(default_factory=dict)
        is_sampled: bool = False
        start_time: Optional[datetime] = None
        tags: Dict[str, Any] = field(default_factory=dict)
        links: List[Dict[str, Any]] = field(default_factory=list)
        service_name: Optional[str] = None,
        operation_name: Optional[str] = None
        resource_name: Optional[str] = None
        user_id: Optional[str] = None
        session_id: Optional[str] = None
        client_id: Optional[str] = None
        request_id: Optional[str] = None
        customer_id: Optional[str] = None
        environment: str = "development"
        component: Optional[str] = None
        peer_service: Optional[str] = None
        remote_service: Optional[str] = None
        workflow_name: Optional[str] = None,
        step_name: Optional[str] = None,
        error: Optional[Dict[str, Any]] = None
        annotations: Dict[str, Any] = field(default_factory=dict)
        correlation_id: Optional[str] = None,
        causation_id: Optional[str] None
        message_id: Optional[str] = None,
        conversation_id: Optional[str] None
        span_name: Optional[str] = None
        span_kind: Optional[str] = None
        span_start_time: Optional[datetime] = None,
        span_end_time: Optional[datetime] = None,
        span_duration: Optional[float] = None,
        status_code: Optional[int] = None,
        status_text: Optional[str] None
        error_message: Optional[str] = None
        success: bool = False
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert trace context to dictionary."""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "baggage": self.baggage,
            "headers": self.headers,
            "sampling_decision": self.sampling_decision,
            "flags": self.flags,
            "is_sampled": self.is_sampled,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "tags": self.tags,
            "links": self.links,
            "service_name": self.service_name,
            "operation_name": self.operation_name,
            "resource_name": self.resource_name,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "client_id": self.client_id,
            "request_id": self.request_id,
            "customer_id": self.customer_id,
            "environment": self.environment,
            "component": self.component,
            "peer_service": self.peer_service,
            "remote_service": self.remote_service,
            "workflow_name": self.workflow_name,
            "step_name": self.step_name,
            "error": self.error,
            "annotations": self.annotations,
            "correlation_id": self.correlation_id,
            "causation_id": self.causation_id,
            "message_id": self.message_id,
            "conversation_id": self.conversation_id,
            "span_name": self.span_name,
            "span_kind": self.span_kind,
            "span_start_time": self.span_start_time.isoformat() if self.span_start_time else None,
            "span_end_time": self.span_end_time.isoformat() if self.span_end_time else None,
            "span_duration": self.span_duration,
            "status_code": self.status_code,
            "status_text": self.status_text,
            "error_message": self.error_message,
            "success": self.success
        }

class TraceBaggage:
    """W3C Trace-Context baggage management."""
    
    def __init__(self, items: Optional[Dict[str, str]] = None):
        self.items = items or {}
    
    def add(self, key: str, value: str):
        """Add baggage item."""
        self.items[key] = value
    
    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get baggage item."""
        return self.items.get(key, default)
    
    def remove(self, key: str):
        """Remove baggage item."""
        if key in self.items:
            del self.items[key]
    
    def to_dict(self) -> Dict[str, str]:
        """Convert baggage to dictionary."""
        return self.items.copy()
    
    def clear(self):
        """Clear all baggage items."""
        self.items.clear()

class TraceHeaders:
    """W3C Trace-Context header management."""
    
    W3C_TRACEPARENT = "traceparent"
    W3C_TRACESTATE = "tracestate"
    W3C_TRACE_FLAGS = "traceflags"
    W3C_BAGGAGE_PREFIX = "baggage-"
    W3C_CORRELATION_ID = "correlation-id"
    W3C_CAUSATION_ID = "causation-id"
    
    HEADERS_MAP = {
        W3C_TRACEPARENT: W3C_TRACEPARENT,
        W3C_TRACESTATE: W3C_TRACESTATE,
        W3C_TRACE_FLAGS: W3C_TRACE_FLAGS,
    }
    
    def __init__(self, headers: Optional[Dict[str, str]] = None):
        self.headers = headers or {}
    
    @classmethod
    def from_headers(cls, headers: Dict[str, str]) -> "TraceHeaders":
        """Create TraceHeaders from HTTP headers."""
        baggage = TraceBaggage()
        
        # Extract W3C headers
        for header_name, header_value in headers.items():
            if header_name.lower() == cls.W3C_BAGGAGE_PREFIX and header_value:
                # Parse baggage items
                for item in header_value.split(","):
                    if "=" in item:
                        key, value = item.split("=", 1)
                        baggage.add(key.strip(), value.strip())
        
        return TraceHeaders(baggage)
    
    def to_dict(self) -> Dict[str, str]:
        """Convert headers to dictionary."""
        return {
            **{key.lower(): value for key, value in self.HEADERS_MAP.items()}
            for key, value in self.headers.items()
            if key.startswith(W3C_BAGGAGE_PREFIX):
                for baggage_key, baggage_value in value.split(","):
                    return f"{key}{baggage_key}={baggage_value}"
        }

class TraceContextManager:
    """Manages trace context propagation and lifecycle."""
    
    def __init__(self):
        self.contexts: Dict[str, TraceContext] = {}
        self.max_contexts_per_service: int = 1000
        self.context_cleanup_interval: int = 300  # 5 minutes
        self.last_cleanup: Optional[datetime] = None
        self.global_headers: Dict[str, str] = {}
        
    def create_context(
        self,
        trace_id: str,
        span_id: Optional[str] = None,
        baggage: Optional[Dict[str, str]] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> TraceContext:
        """Create a new trace context."""
        context = TraceContext(
            trace_id=trace_id,
            span_id=span_id,
            baggage=TraceBaggage(baggage),
            headers=headers or {},
            **kwargs
        )
        
        # Store context
        self.contexts[trace_id] = context
        
        # Update global context for trace-id
        trace_context.set(context)
        
        return context
    
    def get_context(self, trace_id: str) -> Optional[TraceContext]:
        """Get trace context by trace ID."""
        return self.contexts.get(trace_id)
    
    def remove_context(self, trace_id: str):
        """Remove trace context."""
        if trace_id in self.contexts:
            del self.contexts[trace_id]
        
        # Clear from context variable
        current_context = trace_context.get()
        if current_context and current_context.get("trace_id") == trace_id:
            trace_context.set({})
    
    def update_context(self, trace_id: str, **updates):
        """Update trace context."""
        context = self.get_context(trace_id)
        if context:
            for key, value in updates.items():
                if hasattr(context, key):
                    setattr(context, key, value)
        
        return context
    
    def inject_context(self, trace_id: str, headers: Dict[str, str]) -> Dict[str, Any]:
        """Inject context from headers into current context."""
        context = self.get_context(trace_id)
        if not context:
            context = TraceContext(trace_id=trace_id)
            self.contexts[trace_id] = context
            trace_context.set(context)
        
        try:
            trace_headers = TraceHeaders.from_headers(headers)
            
            # Merge baggage from headers
            for key, value in trace_headers.to_dict().items():
                if key.startswith(TraceHeaders.W3C_BAGGAGE_PREFIX):
                    actual_key = key[len(TraceHeaders.W3C_BAGGAGE_PREFIX):]
                    context.baggage.add(actual_key, value)
            
            # Set trace-id
            trace_context.set({"trace_id": trace_id})
            
            # Update global headers
            for key, value in trace_headers.to_dict().items():
                self.global_headers[key] = value
                
            return trace_headers.to_dict()
        
        except Exception as e:
            logger.error(f"Failed to inject context: {e}")
            return {}
    
    def cleanup_expired_contexts(self):
        """Clean up expired trace contexts."""
        if (self.last_cleanup and 
            datetime.utcnow() - self.last_cleanup > timedelta(seconds=self.context_cleanup_interval)):
            
            expired_ids = [
                trace_id for trace_id, context in self.contexts.items()
                if (datetime.utcnow() - (context.end_time or context.start_time)) > timedelta(hours=1)
            ]
            
            for trace_id in expired_ids:
                self.remove_context(trace_id)
            
            self.last_cleanup = datetime.utcnow()
            logger.info(f"Cleaned up {len(expired_ids)} expired trace contexts")

# Global trace context manager
trace_context_manager = TraceContextManager()