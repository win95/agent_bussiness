"""
Enterprise audit logging for SOC 2 compliance
Logs all security-relevant events for audit trails and compliance.
"""

import json
import logging
import os
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Any, Optional, List
from pathlib import Path
import asyncio

class AuditEvent(Enum):
    """Audit event types for comprehensive logging"""
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    DATA_ACCESS = "data_access"
    DATA_MODIFICATION = "data_modification"
    CONFIG_CHANGE = "config_change"
    SECURITY_EVENT = "security_event"
    BOOKING_ACCESS = "booking_access"
    BOOKING_MODIFICATION = "booking_modification"
    AGENT_ACTION = "agent_action"
    SYSTEM_STARTUP = "system_startup"
    SYSTEM_SHUTDOWN = "system_shutdown"
    BACKUP_OPERATION = "backup_operation"
    API_ACCESS = "api_access"
    AUTHENTICATION_FAILURE = "authentication_failure"
    AUTHORIZATION_FAILURE = "authorization_failure"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    DATA_EXPORT = "data_export"
    FILE_ACCESS = "file_access"

class AuditSeverity(Enum):
    """Severity levels for audit events"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AuditLogger:
    """
    Enterprise-grade audit logging system for SOC 2 compliance
    """
    
    def __init__(self, log_directory: str = "logs/audit", enable_file_logging: bool = True):
        self.log_directory = Path(log_directory)
        self.log_directory.mkdir(parents=True, exist_ok=True)
        self.enable_file_logging = enable_file_logging
        
        # Set up structured logging
        self.logger = logging.getLogger("audit")
        self.logger.setLevel(logging.INFO)
        
        # Prevent duplicate handlers
        if not self.logger.handlers:
            self._setup_logging()
        
        # In-memory buffer for recent events
        self.recent_events: List[Dict[str, Any]] = []
        self.max_buffer_size = 1000
        
        # Compliance metrics
        self.event_counts = {event.value: 0 for event in AuditEvent}
        self.severity_counts = {severity.value: 0 for severity in AuditSeverity}
    
    def _setup_logging(self):
        """Setup structured logging configuration"""
        # Create formatter for structured JSON logging
        class JSONFormatter(logging.Formatter):
            def format(self, record):
                log_entry = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "level": record.levelname,
                    "message": record.getMessage(),
                }
                
                # Add audit-specific fields if available
                if hasattr(record, 'audit_event'):
                    audit_data = record.audit_event
                    log_entry.update({
                        "audit_event": audit_data.get("event_type"),
                        "user_id": audit_data.get("user_id"),
                        "resource": audit_data.get("resource"),
                        "action": audit_data.get("action"),
                        "severity": audit_data.get("severity"),
                        "ip_address": audit_data.get("ip_address"),
                        "session_id": audit_data.get("session_id")
                    })
                
                return json.dumps(log_entry)
        
        # Console handler for development
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(JSONFormatter())
        self.logger.addHandler(console_handler)
        
        # File handler for persistent storage
        if self.enable_file_logging:
            log_file = self.log_directory / f"audit_{datetime.now().strftime('%Y%m%d')}.log"
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(JSONFormatter())
            self.logger.addHandler(file_handler)
    
    async def log_event(
        self,
        event_type: AuditEvent,
        user_id: str,
        resource: str,
        action: str,
        metadata: Optional[Dict[str, Any]] = None,
        severity: AuditSeverity = AuditSeverity.LOW,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        session_id: Optional[str] = None,
        request_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Log an audit event with comprehensive context
        
        Args:
            event_type: Type of audit event
            user_id: User performing the action
            resource: Resource being accessed or modified
            action: Action being performed
            metadata: Additional context and data
            severity: Severity level of the event
            ip_address: Client IP address
            user_agent: Client user agent string
            session_id: Session identifier
            request_id: Request identifier for correlation
        
        Returns:
            Audit event data
        """
        
        # Create audit entry
        audit_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type.value,
            "user_id": user_id,
            "resource": resource,
            "action": action,
            "severity": severity.value,
            "metadata": metadata or {},
            "ip_address": ip_address,
            "user_agent": user_agent,
            "session_id": session_id,
            "request_id": request_id,
            "environment": os.getenv("ENVIRONMENT", "development"),
            "hostname": os.uname().nodename if hasattr(os, 'uname') else 'unknown'
        }
        
        # Add compliance-specific fields
        if event_type in [AuditEvent.DATA_ACCESS, AuditEvent.DATA_MODIFICATION, AuditEvent.DATA_EXPORT]:
            audit_entry["compliance_category"] = "data_protection"
        elif event_type in [AuditEvent.SECURITY_EVENT, AuditEvent.AUTHENTICATION_FAILURE, AuditEvent.AUTHORIZATION_FAILURE]:
            audit_entry["compliance_category"] = "security_incident"
        elif event_type == AuditEvent.CONFIG_CHANGE:
            audit_entry["compliance_category"] = "change_management"
        
        # Update metrics
        self.event_counts[event_type.value] += 1
        self.severity_counts[severity.value] += 1
        
        # Add to recent events buffer
        self._add_to_buffer(audit_entry)
        
        # Log using structured logging
        log_message = f"Audit Event: {event_type.value} | User: {user_id} | Resource: {resource} | Action: {action}"
        
        # Create LogRecord with audit data
        record = self.logger.makeRecord(
            name=self.logger.name,
            level=logging.INFO,
            fn="",
            lno=0,
            msg=log_message,
            args=(),
            exc_info=None
        )
        record.audit_event = audit_entry
        
        self.logger.handle(record)
        
        # Send to SIEM system (async)
        asyncio.create_task(self._send_to_siem(audit_entry))
        
        # Handle critical events
        if severity == AuditSeverity.CRITICAL:
            await self._handle_critical_event(audit_entry)
        
        return audit_entry
    
    def _add_to_buffer(self, audit_entry: Dict[str, Any]):
        """Add event to recent events buffer"""
        self.recent_events.append(audit_entry)
        
        # Maintain buffer size
        if len(self.recent_events) > self.max_buffer_size:
            self.recent_events = self.recent_events[-self.max_buffer_size:]
    
    async def _send_to_siem(self, audit_entry: Dict[str, Any]):
        """Send audit data to Security Information Event Management system"""
        # Integration point for external SIEM systems
        # This would integrate with systems like Splunk, ELK, or Azure Sentinel
        
        # For now, store in separate SIEM-compatible file
        siem_file = self.log_directory / "siem_feed.jsonl"
        
        try:
            with open(siem_file, 'a') as f:
                f.write(json.dumps(audit_entry) + '\n')
        except Exception as e:
            # Log the error but don't fail the audit
            self.logger.error(f"Failed to write to SIEM feed: {e}")
    
    async def _handle_critical_event(self, audit_entry: Dict[str, Any]):
        """Handle critical security events"""
        # Create critical event alert
        alert_file = self.log_directory / "critical_alerts.jsonl"
        
        try:
            with open(alert_file, 'a') as f:
                alert_data = {
                    **audit_entry,
                    "alert_type": "critical_security_event",
                    "requires_immediate_attention": True
                }
                f.write(json.dumps(alert_data) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to write critical alert: {e}")
        
        # Send immediate notification (would integrate with alerting systems)
        await self._send_alert(audit_entry)
    
    async def _send_alert(self, audit_entry: Dict[str, Any]):
        """Send alert notification for critical events"""
        # Integration point for alerting systems
        # Could integrate with PagerDuty, Slack, email, etc.
        
        alert_message = (
            f"🚨 CRITICAL SECURITY EVENT\n"
            f"Event: {audit_entry.get('event_type')}\n"
            f"User: {audit_entry.get('user_id')}\n"
            f"Resource: {audit_entry.get('resource')}\n"
            f"Action: {audit_entry.get('action')}\n"
            f"IP: {audit_entry.get('ip_address')}\n"
            f"Time: {audit_entry.get('timestamp')}"
        )
        
        # For now, log the alert
        self.logger.critical(alert_message)
    
    def get_recent_events(
        self,
        event_type: Optional[AuditEvent] = None,
        severity: Optional[AuditSeverity] = None,
        user_id: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get recent audit events with optional filtering
        
        Args:
            event_type: Filter by event type
            severity: Filter by severity
            user_id: Filter by user ID
            limit: Maximum number of events to return
        
        Returns:
            List of filtered audit events
        """
        filtered_events = self.recent_events
        
        # Apply filters
        if event_type:
            filtered_events = [
                event for event in filtered_events 
                if event.get('event_type') == event_type.value
            ]
        
        if severity:
            filtered_events = [
                event for event in filtered_events 
                if event.get('severity') == severity.value
            ]
        
        if user_id:
            filtered_events = [
                event for event in filtered_events 
                if event.get('user_id') == user_id
            ]
        
        # Return most recent events
        return sorted(
            filtered_events,
            key=lambda x: x.get('timestamp', ''),
            reverse=True
        )[:limit]
    
    def get_audit_metrics(self) -> Dict[str, Any]:
        """
        Get comprehensive audit metrics
        
        Returns:
            Audit metrics and statistics
        """
        return {
            "event_counts": self.event_counts.copy(),
            "severity_counts": self.severity_counts.copy(),
            "total_events": len(self.recent_events),
            "buffer_size": len(self.recent_events),
            "max_buffer_size": self.max_buffer_size,
            "log_directory": str(self.log_directory),
            "compliance_status": self._check_compliance_status()
        }
    
    def _check_compliance_status(self) -> Dict[str, Any]:
        """Check compliance status based on audit logs"""
        critical_events = self.severity_counts.get(AuditSeverity.CRITICAL.value, 0)
        high_events = self.severity_counts.get(AuditSeverity.HIGH.value, 0)
        
        compliance_score = 100
        if critical_events > 0:
            compliance_score -= 40
        if high_events > 0:
            compliance_score -= 20
        
        # Check for required audit events
        required_events = [
            AuditEvent.USER_LOGIN,
            AuditEvent.DATA_ACCESS,
            AuditEvent.CONFIG_CHANGE,
            AuditEvent.SECURITY_EVENT
        ]
        
        missing_events = [
            event for event in required_events 
            if self.event_counts.get(event.value, 0) == 0
        ]
        
        if missing_events:
            compliance_score -= 10
        
        status = "compliant"
        if compliance_score < 70:
            status = "non_compliant"
        elif compliance_score < 90:
            status = "warning"
        
        return {
            "status": status,
            "score": max(0, compliance_score),
            "critical_events": critical_events,
            "high_events": high_events,
            "missing_event_types": [event.value for event in missing_events]
        }
    
    async def export_audit_logs(
        self,
        start_date: datetime,
        end_date: datetime,
        format: str = "json"
    ) -> str:
        """
        Export audit logs for compliance reporting
        
        Args:
            start_date: Start date for export
            end_date: End date for export
            format: Export format (json, csv)
        
        Returns:
            Path to exported file
        """
        filename = f"audit_export_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.{format}"
        filepath = self.log_directory / filename
        
        # In a real implementation, this would read from persistent storage
        # For now, export recent events that fall within date range
        
        filtered_events = []
        for event in self.recent_events:
            event_time = datetime.fromisoformat(event.get('timestamp', '').replace('Z', '+00:00'))
            if start_date <= event_time <= end_date:
                filtered_events.append(event)
        
        if format == "json":
            export_data = {
                "export_metadata": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                    "total_events": len(filtered_events),
                    "export_timestamp": datetime.now(timezone.utc).isoformat()
                },
                "events": filtered_events
            }
            
            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2)
        
        elif format == "csv":
            import csv
            
            if filtered_events:
                fieldnames = set()
                for event in filtered_events:
                    fieldnames.update(event.keys())
                
                with open(filepath, 'w', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=list(fieldnames))
                    writer.writeheader()
                    writer.writerows(filtered_events)
        
        return str(filepath)

# Global audit logger instance
audit_logger = AuditLogger()

# Decorator for automatic audit logging
def audit_action(
    event_type: AuditEvent,
    resource_param: str = "resource",
    action_param: str = "action",
    user_id_param: str = "user_id"
):
    """
    Decorator to automatically audit function calls
    
    Args:
        event_type: Type of audit event to log
        resource_param: Parameter name containing resource identifier
        action_param: Parameter name containing action description
        user_id_param: Parameter name containing user identifier
    """
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            # Extract audit parameters
            resource = kwargs.get(resource_param, args[1] if len(args) > 1 else "unknown")
            action = kwargs.get(action_param, f"{func.__name__}_call")
            user_id = kwargs.get(user_id_param, "system")
            
            # Log before execution
            await audit_logger.log_event(
                event_type=event_type,
                user_id=user_id,
                resource=resource,
                action=action,
                metadata={"function": func.__name__, "args": args, "kwargs": kwargs}
            )
            
            # Execute function
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                # Log execution failure
                await audit_logger.log_event(
                    event_type=AuditEvent.SECURITY_EVENT,
                    user_id=user_id,
                    resource=resource,
                    action=f"{action}_failed",
                    severity=AuditSeverity.MEDIUM,
                    metadata={"error": str(e), "function": func.__name__}
                )
                raise
        
        def sync_wrapper(*args, **kwargs):
            # For synchronous functions, create an async task
            asyncio.create_task(async_wrapper(*args, **kwargs))
            return func(*args, **kwargs)
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

# Example usage:
# @audit_action(event_type=AuditEvent.DATA_ACCESS, resource_param="booking_id")
# async def get_booking_details(booking_id: str, user_id: str):
#     # Function implementation
#     pass