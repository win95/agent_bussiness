"""
OpenTelemetry Tracer for Hotel AI System

Provides enterprise-grade distributed tracing with automatic instrumentation
and custom span creation for business operations.
"""

from typing import Dict, List, Any, Optional, Union
from datetime import datetime
import asyncio
import uuid
import json
import logging
from dataclasses import dataclass, field
from enum import Enum
from contextvars import ContextVar

# Try to import OpenTelemetry components
try:
    from opentelemetry import trace
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider, Tracer
    from opentelemetry.sdk.trace.sampler import TraceIdRatioBasedSampler
    from opentelemetry.sdk.trace.exporter import BatchSpanProcessor
    from opentelemetry.exporter.jaeger.thrift import JaegerExporter
    from opentelemetry.sdk.trace.propagation import (
        extract,
        inject,
        set_span_in_context,
        get_current_span
    )
    from opentelemetry.sdk.metrics import Counter, Histogram
    from opentelemetry.sdk.trace.status import StatusCode, Status
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.asyncio import AsyncioInstrumentor
    from opentelemetry.instrumentation.requests import RequestsInstrumentor
    OPENTELEMETRY_AVAILABLE = True
except ImportError:
    OPENTELEMETRY_AVAILABLE = False
    # Create mock components if OpenTelemetry is not available
    trace = None
    TracerProvider = None
    Resource = None
    Tracer = None
    TraceIdRatioBasedSampler = None
    JaegerExporter = None
    BatchSpanProcessor = None
    StatusCode = None
    Counter = None
    Histogram = None
    FastAPIInstrumentor = None
    AsyncioInstrumentor = None
    RequestsInstrumentor = None

logger = logging.getLogger(__name__)

class SpanKind(Enum):
    """Span kind enumeration."""
    INTERNAL = "internal"
    SERVER = "server"
    CLIENT = "client"
    PRODUCER = "producer"
    CONSUMER = "consumer"

@dataclass
class SpanAttributes:
    """Standard span attributes for OpenTelemetry."""
    SERVICE_NAME: str = "service.name"
    SERVICE_VERSION: str = "service.version"
    SERVICE_INSTANCE_ID: str = "service.instance.id"
    HTTP_METHOD: str = "http.method"
    HTTP_URL: str = "http.url"
    HTTP_STATUS_CODE: str = "http.status_code"
    HTTP_USER_AGENT: str = "http.user_agent"
    HTTP_HOST: str = "http.host"
    HTTP_SCHEME: str = "http.scheme"
    HTTP_TARGET: str = "http.target"
    PEER_SERVICE: str = "peer.service"
    PEER_ADDRESS: str = "peer.address"
    USER_ID: str = "user.id"
    USER_EMAIL: str = "user.email"
    BUSINESS_PROCESS_ID: str = "business.process.id"
    BUSINESS_PROCESS_NAME: str = "business.process.name"
    ERROR_TYPE: str = "error.type"
    ERROR_MESSAGE: str = "error.message"
    ERROR_STACKTRACE: str = "error.stacktrace"
    COMPONENT: str = "component"
    THREAD_ID: str = "thread.id"
    THREAD_NAME: str = "thread.name"

@dataclass
class HotelAISpanConfig:
    """Configuration for Hotel AI tracing."""
    service_name: str = "pms-agent-system"
    service_version: str = "1.0.0"
    jaeger_endpoint: str = "http://localhost:14268/api/traces"
    sample_rate: float = 0.1  # 10% sampling
    max_span_batch_size: int = 512
    max_export_batch_size: int = 512
    export_timeout_millis: int = 30000
    trace_export_timeout_millis: int = 30000
    enable_fastapi_instrumentation: bool = True
    enable_asyncio_instrumentation: bool = True
    enable_requests_instrumentation: bool = True
    environment: str = "development"

# Context variable for trace propagation
trace_context: ContextVar[Optional[Dict[str, Any]]] = ContextVar('trace_context', default=None)

class OpenTelemetryTracer:
    """Enterprise-grade OpenTelemetry tracer for Hotel AI system."""
    
    def __init__(self, config: HotelAISpanConfig):
        self.config = config
        self.tracer: Optional[Tracer] = None
        self.service_metrics: Dict[str, Counter] = {}
        self.histogram_metrics: Dict[str, Histogram] = {}
        self.initialized = False
        self._setup_metrics()
    
    def _setup_metrics(self):
        """Setup OpenTelemetry metrics."""
        if not OPENTELEMETRY_AVAILABLE:
            return
        
        # Service metrics
        self.service_metrics = {
            "http_requests_total": Counter(
                "http_requests_total",
                description="Total number of HTTP requests"
            ),
            "http_request_duration": Histogram(
                "http_request_duration",
                description="HTTP request duration",
                unit="ms"
            ),
            "business_operations_total": Counter(
                "business_operations_total",
                description="Total number of business operations"
            ),
            "business_operation_duration": Histogram(
                "business_operation_duration", 
                description="Business operation duration",
                unit="ms"
            )
        }
    
    async def initialize(self) -> bool:
        """Initialize OpenTelemetry tracer and exporters."""
        if self.initialized or not OPENTELEMETRY_AVAILABLE:
            return True
        
        try:
            logger.info("Initializing OpenTelemetry tracer...")
            
            # Create resource
            resource = Resource(
                attributes={
                    SpanAttributes.SERVICE_NAME: self.config.service_name,
                    SpanAttributes.SERVICE_VERSION: self.config.service_version,
                    SpanAttributes.SERVICE_INSTANCE_ID: f"{self.config.service_name}-1"
                }
            )
            
            # Create sampler
            sampler = TraceIdRatioBasedSampler(self.config.sample_rate)
            
            # Create Jaeger exporter
            exporter = JaegerExporter(
                endpoint=self.config.jaeger_endpoint,
                collector_endpoint=f"{self.config.jaeger_endpoint}/collector",
                max_export_batch_size=self.config.max_export_batch_size,
                export_timeout_millis=self.config.export_timeout_millis,
                insecure_skip_verify=True  # Development only
            )
            
            # Create span processor
            span_processor = BatchSpanProcessor(
                exporter=exporter,
                max_export_batch_size=self.config.max_export_batch_size,
                export_timeout_millis=self.config.export_timeout_millis
            )
            
            # Create tracer provider
            tracer_provider = TracerProvider(
                resource=resource,
                sampler=sampler,
                span_processor=span_processor
            )
            
            # Create tracer
            self.tracer = tracer_provider.get_tracer(__name__)
            
            self.initialized = True
            logger.info(f"OpenTelemetry tracer initialized for {self.config.service_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize OpenTelemetry tracer: {e}")
            return False
    
    def create_span(
        self,
        name: str,
        kind: SpanKind = SpanKind.INTERNAL,
        attributes: Optional[Dict[str, Any]] = None
        start_time: Optional[datetime] = None
        links: Optional[List[Dict[str, Any]] = None
        parent_span: Optional[Any] = None
    ) -> Optional[Any]:
        """Create a new span with optional parent."""
        if not OPENTELEMETRY_AVAILABLE or not self.tracer:
            return None
        
        try:
            span = self.tracer.start_span(
                name=name,
                kind=kind.value,
                start_time=start_time,
                links=links
            )
            
            # Set attributes
            if attributes:
                for key, value in attributes.items():
                    span.set_attribute(key, value)
            
            # Set parent span if provided
            if parent_span:
                span.set_parent(parent_span)
            
            return span
            
        except Exception as e:
            logger.error(f"Failed to create span {name}: {e}")
            return None
    
    def set_span_attributes(self, span, attributes: Dict[str, Any]):
        """Set attributes on a span."""
        if not OPENTELEMETRY_AVAILABLE or not span:
            return
        
        try:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        except Exception as e:
            logger.error(f"Failed to set span attributes: {e}")
    
    def add_span_event(self, span, name: str, attributes: Optional[Dict[str, Any]] = None):
        """Add an event to a span."""
        if not OPENTELEMETRY_AVAILABLE or not span:
            return
        
        try:
            if attributes:
                span.add_event(name, attributes=attributes)
            else:
                span.add_event(name)
        except Exception as e:
            logger.error(f"Failed to add span event {name}: {e}")
    
    def record_exception(self, span, exception: Exception, escaped: bool = False):
        """Record an exception on a span."""
        if not OPENTELEMETRY_AVAILABLE or not span:
            return
        
        try:
            span.record_exception(exception, escaped=escaped)
            
            # Set error attributes
            span.set_status(StatusCode.ERROR)
            span.set_attribute(SpanAttributes.ERROR_TYPE, type(exception).__name__)
            span.set_attribute(SpanAttributes.ERROR_MESSAGE, str(exception))
            
            # Add stack trace if not escaped
            if not escaped:
                import traceback
                span.set_attribute(SpanAttributes.ERROR_STACKTRACE, traceback.format_exc())
                
        except Exception as e:
            logger.error(f"Failed to record exception: {e}")
    
    def set_span_status(self, span, status_code: int, status_message: str = ""):
        """Set HTTP status on span."""
        if not OPENTELEMETRY_AVAILABLE or not span:
            return
        
        try:
            span.set_status(StatusCode(status_code))
            span.set_attribute(SpanAttributes.HTTP_STATUS_CODE, str(status_code))
            if status_message:
                span.set_attribute("http.status_message", status_message)
        except Exception as e:
            logger.error(f"Failed to set span status: {e}")
    
    def end_span(self, span, end_time: Optional[datetime] = None):
        """End a span."""
        if not OPENTELEMETRY_AVAILABLE or not span:
            return
        
        try:
            span.end(end_time=end_time)
        except Exception as e:
            logger.error(f"Failed to end span: {e}")
    
    def record_metric(self, metric_name: str, value: float, attributes: Optional[Dict[str, Any]] = None):
        """Record a counter metric."""
        if not OPENTELEMETRY_AVAILABLE or metric_name not in self.service_metrics:
            return
        
        try:
            metric = self.service_metrics[metric_name]
            metric.add(value, attributes or {})
            
            # Add standard attributes
            if attributes:
                for key, value in attributes.items():
                    metric.add_attribute(key, value)
                    
        except Exception as e:
            logger.error(f"Failed to record metric {metric_name}: {e}")
    
    def record_histogram(self, metric_name: str, value: float, attributes: Optional[Dict[str, Any]] = None):
        """Record a histogram metric."""
        if not OPENTELEMETRY_AVAILABLE or metric_name not in self.histogram_metrics:
            return
        
        try:
            histogram = self.histogram_metrics[metric_name]
            histogram.record(value, attributes or {})
            
            # Add standard attributes
            if attributes:
                for key, value in attributes.items():
                    histogram.add_attribute(key, value)
                    
        except Exception as e:
            logger.error(f"Failed to record histogram {metric_name}: {e}")
    
    def get_current_span(self) -> Optional[Any]:
        """Get the current span from context."""
        if not OPENTELEMETRY_AVAILABLE:
            return None
        return get_current_span()
    
    def inject_context(self, headers: Dict[str, str]) -> Dict[str, Any]:
        """Inject trace context from HTTP headers."""
        if not OPENTELEMETRY_AVAILABLE:
            return {}
        
        try:
            context = extract(headers)
            if context:
                # Store in context variable for later use
                trace_context.set(context)
                return context
        except Exception as e:
            logger.error(f"Failed to inject context: {e}")
            return {}
    
    def extract_context(self, headers: Dict[str, str]) -> Dict[str, Any]:
        """Extract trace context from headers."""
        if not OPENTELEMETRY_AVAILABLE:
            return {}
        
        try:
            context = extract(headers)
            if context:
                # Add to headers for downstream services
                inject(context)
                return context
        except Exception as e:
            logger.error(f"Failed to extract context: {e}")
            return {}
    
    def get_trace_headers(self, span: Optional[Any] = None) -> Dict[str, str]:
        """Get trace headers for context propagation."""
        if not OPENTELEMETRY_AVAILABLE or not span:
            return {}
        
        try:
            headers = {}
            inject(span, headers)
            return headers
        except Exception as e:
            logger.error(f"Failed to get trace headers: {e}")
            return {}
    
    async def shutdown(self):
        """Shutdown tracer and flush remaining spans."""
        if not OPENTELEMETRY_AVAILABLE:
            return
        
        try:
            logger.info("Shutting down OpenTelemetry tracer...")
            # Flush any remaining spans
            if hasattr(self.tracer.provider, 'force_flush'):
                self.tracer.provider.force_flush()
            
            logger.info("OpenTelemetry tracer shutdown complete")
        except Exception as e:
            logger.error(f"Failed to shutdown OpenTelemetry tracer: {e}")
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of recorded metrics."""
        summary = {
            "service_name": self.config.service_name,
            "service_version": self.config.service_version,
            "jaeger_endpoint": self.config.jaeger_endpoint,
            "sample_rate": self.config.sample_rate,
            "initialized": self.initialized,
            "opentelemetry_available": OPENTELEMETRY_AVAILABLE
        }
        
        if OPENTELEMETRY_AVAILABLE and self.tracer:
            # Add tracer provider info
            tracer_info = self.tracer.provider.__dict__ if hasattr(self.tracer.provider, '__dict__') else {}
            summary["tracer_provider"] = tracer_info
        
        return summary

# Global tracer instance
otel_tracer: Optional[OpenTelemetryTracer] = None

def get_otel_tracer(config: Optional[HotelAISpanConfig] = None) -> OpenTelemetryTracer:
    """Get or create the global OpenTelemetry tracer instance."""
    global otel_tracer
    
    if otel_tracer is None:
        if config is None:
            config = HotelAISpanConfig()
        
        otel_tracer = OpenTeTracer(config)
        logger.info(f"Created OpenTelemetry tracer for {config.service_name}")
    
    return otel_tracer

# Decorator for automatic tracing
def trace_method(
    operation_name: str,
    span_kind: SpanKind = SpanKind.INTERNAL,
    attributes: Optional[Dict[str, Any]] = None,
    include_args: bool = True,
    include_result: bool = True
    include_exception: bool = True
    ignore_args: List[str] = None
):
    """Decorator for automatic method tracing."""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            tracer = get_otel_tracer()
            if tracer is None:
                return await func(*args, **kwargs)
            
            # Create span
            span = tracer.create_span(
                name=operation_name,
                kind=span_kind,
                attributes=attributes
            )
            
            if span is None:
                return await func(*args, **kwargs)
            
            start_time = datetime.utcnow()
            
            try:
                # Set up context for argument logging
                if include_args:
                    for i, arg in enumerate(args):
                        tracer.set_span_attribute(
                            span,
                            f"arg.{i}",
                            str(arg)
                        )
                
                if include_kwargs:
                    for key, value in kwargs.items():
                        tracer.set_span_attribute(
                            span,
                            f"kwarg.{key}",
                            str(value)
                        )
                
                # Execute the function
                result = await func(*args, **kwargs)
                
                # Record result if requested
                if include_result:
                    tracer.set_span_attribute(
                        span,
                        "result",
                        str(result)
                    )
                
                # End span successfully
                tracer.end_span(span, start_time)
                return result
                
            except Exception as e:
                # Record exception if requested
                if include_exception:
                    tracer.record_exception(span, e)
                
                # End span with error
                tracer.end_span(span, start_time)
                raise e
        
        return wrapper
    
    return decorator

# Decorator for HTTP request tracing
def trace_http_request(
    operation_name: Optional[str] = None,
    include_headers: bool = True,
    include_response: bool = True
    include_request_body: bool = False
    max_body_size: int = 1000
):
    """Decorator for HTTP request tracing."""
    def decorator(func):
        async def wrapper(request, *args, **kwargs):
            tracer = get_otel_tracer()
            if tracer is None:
                return await func(request, *args, **kwargs)
            
            # Get or create current span
            parent_span = tracer.get_current_span()
            span_name = operation_name or f"{request.method.value} {request.url.path}"
            
            span = tracer.create_span(
                name=span_name,
                kind=SpanKind.SERVER,
                parent_span=parent_span
            )
            
            if span is None:
                return await func(request, *args, **kwargs)
            
            start_time = datetime.utcnow()
            
            try:
                # Set HTTP attributes
                tracer.set_span_attribute(span, SpanAttributes.HTTP_METHOD, request.method.value)
                tracer.set_span_attribute(span, SpanAttributes.HTTP_URL, str(request.url))
                tracer.set_span_attribute(span, SpanAttributes.HTTP_SCHEME, request.url.scheme)
                tracer.set_span_attribute(span, SpanAttributes.HTTP_HOST, request.client.host if request.client else "unknown")
                tracer.set_span_attribute(span, SpanAttributes.HTTP_USER_AGENT, request.headers.get("user-agent", "unknown"))
                
                # Include headers if requested
                if include_headers:
                    for key, value in request.headers.items():
                        tracer.set_span_attribute(span, f"http.header.{key}", value)
                
                # Include request body if requested
                if include_request_body:
                    body = await request.body()
                    if body:
                        tracer.set_span_attribute(span, "http.request_body_size", len(body))
                        tracer.set_span_attribute(span, "http.request_body", body[:max_body_size] if len(body) > max_body_size else body)
                
                # Execute the function
                result = await func(request, *args, **kwargs)
                
                # Set response attributes if requested
                if include_response:
                    if hasattr(result, "headers"):
                        tracer.set_span_attribute(span, "http.status_code", result.status_code)
                        tracer.set_span_attribute(span, SpanAttributes.HTTP_STATUS_CODE, str(result.status_code))
                        
                        if hasattr(result, "headers"):
                            for key, value in result.headers.items():
                                tracer.set_span_attribute(span, f"http.response.header.{key}", value)
                    
                    if hasattr(result, "body"):
                        response_body = await result.body()
                        if response_body:
                            tracer.set_span_attribute(span, "http.response_body_size", len(response_body))
                
                # End span successfully
                tracer.end_span(span, start_time)
                return result
                
            except Exception as e:
                tracer.record_exception(span, e)
                tracer.set_span_status(span, 500, "Internal Server Error")
                tracer.end_span(span, start_time)
                raise e
        
        return wrapper
    
    return decorator

# Business operation tracer
class BusinessOperationTracer:
    """Tracer for business operations with automatic context management."""
    
    def __init__(self, tracer: OpenTelemetryTracer):
        self.tracer = tracer
    
    async def trace_command(
        self,
        command_type: str,
        command_data: Dict[str, Any],
        operation_id: str,
        user_id: Optional[str] = None,
        parent_span: Optional[Any] = None
    ) -> Optional[Dict[str, Any]]:
        """Trace a command operation."""
        if not self.tracer:
            return None
        
        # Create span for command
        span = self.tracer.create_span(
            name=f"command.{command_type}",
            kind=SpanKind.INTERNAL,
            attributes={
                SpanAttributes.BUSINESS_PROCESS_ID: operation_id,
                SpanAttributes.BUSINESS_PROCESS_NAME: command_type,
                SpanAttributes.COMPONENT: "command_handler"
            },
            parent_span=parent_span
        )
        
        if span is None:
            return {}
        
        start_time = datetime.utcnow()
        
        try:
            # Add command data
            self.tracer.set_span_attribute(span, "command_data", json.dumps(command_data))
            if user_id:
                self.tracer.set_span_attribute(span, SpanAttributes.USER_ID, user_id)
            
            # Create result
            result = {
                "operation_id": operation_id,
                "command_type": command_type,
                "trace_id": span.get_span_context().get("trace_id") if span.get_span_context() else str(uuid.uuid4()),
                "start_time": start_time.isoformat()
            }
            
            return result
            
        except Exception as e:
            self.tracer.record_exception(span, e)
            self.tracer.set_span_status(span, 500, "Command Failed")
            self.tracer.end_span(span, start_time)
            
            return {
                "operation_id": operation_id,
                "command_type": command_type,
                "trace_id": span.get_span_context().get("trace_id") if span.get_span_context() else str(uuid.uuid4()),
                "start_time": start_time.isoformat(),
                "error": str(e),
                "status": "failed"
            }
        finally:
            # Always end the span
            self.tracer.end_span(span, start_time)
    
    async def trace_query(
        self,
        query_type: str,
        query_params: Dict[str, Any],
        operation_id: str,
        user_id: Optional[str] = None,
        parent_span: Optional[Any] = None
    ) -> Optional[Dict[str, Any]]:
        """Trace a query operation."""
        if not self.tracer:
            return None
        
        # Create span for query
        span = self.tracer.create_span(
            name=f"query.{query_type}",
            kind=SpanKind.INTERNAL,
            attributes={
                SpanAttributes.BUSINESS_PROCESS_ID: operation_id,
                SpanAttributes.BUSINESS_PROCESS_NAME: query_type,
                SpanAttributes.COMPONENT: "query_handler"
            },
            parent_span=parent_span
        )
        
        if span is None:
            return {}
        
        start_time = datetime.utcnow()
        
        try:
            # Add query parameters
            self.tracer.set_span_attribute(span, "query_params", json.dumps(query_params))
            if user_id:
                self.tracer.set_span_attribute(span, SpanAttributes.USER_ID, user_id)
            
            # Create result
            result = {
                "operation_id": operation_id,
                "query_type": query_type,
                "trace_id": span.get_span_context().get("trace_id") if span.get_span_context() else str(uuid.uuid4()),
                "start_time": start_time.isoformat()
            }
            
            return result
            
        except Exception as e:
            self.tracer.record_exception(span, e)
            self.tracer.set_span_status(span, 500, "Query Failed")
            self.tracer.end_span(span, start_time)
            
            return {
                "operation_id": operation_id,
                "query_type": query_type,
                "trace_id": span.get_span_context().get("trace_id") if span.get_span_context() else str(uuid.uuid4()),
                "start_time": start_time.isoformat(),
                "error": str(e),
                "status": "failed"
            }
        finally:
            # Always end the span
            self.tracer.end_span(span, start_time)