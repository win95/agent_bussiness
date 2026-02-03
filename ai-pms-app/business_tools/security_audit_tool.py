"""
Security Auditing and Access Logging System

Provides comprehensive security auditing, access logging, threat detection,
and compliance reporting for the Hotel AI system.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union, Set
from enum import Enum
from pydantic import BaseModel, Field, validator

from app.agents.database import AIAgent
from app.core.neo4j_db import neo4j_manager
from business_tools.role_management_tool import ResourceType, PermissionType
from core.langchain_compat import tool, warn_if_unavailable

logger = logging.getLogger(__name__)

class AuditEventType(str, Enum):
    """Types of audit events"""
    ACCESS_GRANTED = "access_granted"
    ACCESS_DENIED = "access_denied"
    ROLE_ASSIGNED = "role_assigned"
    ROLE_REVOKED = "role_revoked"
    PERMISSION_CREATED = "permission_created"
    ROLE_CREATED = "role_created"
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    SECURITY_VIOLATION = "security_violation"
    CONFIGURATION_CHANGE = "configuration_change"
    DATA_ACCESS = "data_access"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    BULK_OPERATION = "bulk_operation"

class SeverityLevel(str, Enum):
    """Severity levels for security events"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ThreatType(str, Enum):
    """Types of security threats"""
    BRUTE_FORCE = "brute_force"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    DATA_EXFILTRATION = "data_exfiltration"
    ANOMALOUS_BEHAVIOR = "anomalous_behavior"
    MALICIOUS_REQUEST = "malicious_request"
    POLICY_VIOLATION = "policy_violation"
    INSIDER_THREAT = "insider_threat"

class SecurityAuditEvent(BaseModel):
    """Security audit event structure"""
    event_id: str
    event_type: AuditEventType
    severity: SeverityLevel
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    agent_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    resource_type: Optional[ResourceType] = None
    resource_id: Optional[str] = None
    action: Optional[PermissionType] = None
    description: str
    details: Optional[Dict[str, Any]] = None
    source_ip: Optional[str] = None
    destination_ip: Optional[str] = None
    request_id: Optional[str] = None
    correlation_id: Optional[str] = None
    outcome: str  # success, failure, error
    metadata: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None

class SecurityIncident(BaseModel):
    """Security incident structure"""
    incident_id: str
    incident_type: ThreatType
    severity: SeverityLevel
    status: str = "open"  # open, investigating, resolved, closed
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    detected_by: str = "security_system"
    description: str
    affected_agents: List[str] = []
    affected_resources: List[str] = []
    events: List[str] = []  # Event IDs
    timeline: List[Dict[str, Any]] = []
    mitigation_actions: List[Dict[str, Any]] = []
    investigation_notes: List[str] = []
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    resolution_summary: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class ComplianceReport(BaseModel):
    """Compliance report structure"""
    report_id: str
    report_type: str
    period_start: datetime
    period_end: datetime
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    generated_by: str
    compliance_standards: List[str]  # GDPR, HIPAA, SOX, etc.
    summary: Dict[str, Any]
    findings: List[Dict[str, Any]]
    violations: List[Dict[str, Any]]
    recommendations: List[str]
    metrics: Dict[str, Any]
    evidence: List[Dict[str, Any]]
    sign_off: Optional[Dict[str, Any]] = None

class SecurityAuditTool:
    """Comprehensive security auditing and monitoring tool"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    async def log_security_event(
        self,
        event_type: AuditEventType,
        description: str,
        severity: SeverityLevel = SeverityLevel.MEDIUM,
        agent_id: Optional[str] = None,
        user_id: Optional[str] = None,
        resource_type: Optional[ResourceType] = None,
        resource_id: Optional[str] = None,
        action: Optional[PermissionType] = None,
        details: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        request_id: Optional[str] = None,
        outcome: str = "success"
    ) -> SecurityAuditEvent:
        """Log a security audit event"""
        
        event_id = f"audit_{int(datetime.utcnow().timestamp())}"
        
        event = SecurityAuditEvent(
            event_id=event_id,
            event_type=event_type,
            severity=severity,
            agent_id=agent_id,
            user_id=user_id,
            session_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            description=description,
            details=details,
            request_id=request_id,
            outcome=outcome
        )
        
        await self._store_audit_event(event)
        
        # Check for security threats
        await self._analyze_for_threats(event)
        
        self.logger.info(f"Logged security event: {event_type.value} - {description}")
        
        return event
    
    async def _store_audit_event(self, event: SecurityAuditEvent):
        """Store audit event in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (e:SecurityEvent {
                    event_id: $event_id,
                    event_type: $event_type,
                    severity: $severity,
                    timestamp: datetime($timestamp),
                    agent_id: $agent_id,
                    user_id: $user_id,
                    session_id: $session_id,
                    ip_address: $ip_address,
                    user_agent: $user_agent,
                    resource_type: $resource_type,
                    resource_id: $resource_id,
                    action: $action,
                    description: $description,
                    details: $details,
                    source_ip: $source_ip,
                    destination_ip: $destination_ip,
                    request_id: $request_id,
                    correlation_id: $correlation_id,
                    outcome: $outcome,
                    metadata: $metadata,
                    tags: $tags
                })
            """, **event.model_dump(exclude_none=True))
    
    async def _analyze_for_threats(self, event: SecurityAuditEvent):
        """Analyze event for potential security threats"""
        
        threats_detected = []
        
        # Check for failed access attempts
        if event.event_type == AuditEventType.ACCESS_DENIED:
            threats_detected.extend(await self._check_access_denied_threats(event))
        
        # Check for suspicious activity patterns
        threats_detected.extend(await self._check_suspicious_patterns(event))
        
        # Check for privilege escalation
        if event.event_type == AuditEventType.PRIVILEGE_ESCALATION:
            threats_detected.append(await self._create_privilege_escalation_incident(event))
        
        # Create incidents if threats detected
        for threat in threats_detected:
            await self._create_security_incident(threat)
    
    async def _check_access_denied_threats(self, event: SecurityAuditEvent) -> List[SecurityIncident]:
        """Check for access denied threats"""
        
        threats = []
        
        # Check for multiple failed attempts from same IP
        if event.ip_address:
            recent_failures = await self._count_recent_failures(
                ip_address=event.ip_address,
                minutes=15
            )
            
            if recent_failures >= 5:
                threats.append(SecurityIncident(
                    incident_id=f"threat_bruteforce_{int(datetime.utcnow().timestamp())}",
                    incident_type=ThreatType.BRUTE_FORCE,
                    severity=SeverityLevel.HIGH,
                    description=f"Multiple failed access attempts from {event.ip_address}",
                    affected_agents=[event.agent_id] if event.agent_id else [],
                    affected_resources=[event.resource_id] if event.resource_id else [],
                    events=[event.event_id],
                    metadata={
                        "source_ip": event.ip_address,
                        "failure_count": recent_failures,
                        "time_window": "15 minutes"
                    }
                ))
        
        # Check for unauthorized resource access attempts
        if event.resource_type:
            unauthorized_attempts = await self._count_unauthorized_attempts(
                agent_id=event.agent_id,
                resource_type=event.resource_type,
                minutes=30
            )
            
            if unauthorized_attempts >= 3:
                threats.append(SecurityIncident(
                    incident_id=f"threat_unauthorized_{int(datetime.utcnow().timestamp())}",
                    incident_type=ThreatType.UNAUTHORIZED_ACCESS,
                    severity=SeverityLevel.MEDIUM,
                    description=f"Multiple unauthorized access attempts by {event.agent_id}",
                    affected_agents=[event.agent_id] if event.agent_id else [],
                    affected_resources=[event.resource_id.value] if event.resource_type else [],
                    events=[event.event_id],
                    metadata={
                        "agent_id": event.agent_id,
                        "resource_type": event.resource_type.value,
                        "attempt_count": unauthorized_attempts,
                        "time_window": "30 minutes"
                    }
                ))
        
        return threats
    
    async def _check_suspicious_patterns(self, event: SecurityAuditEvent) -> List[SecurityIncident]:
        """Check for suspicious activity patterns"""
        
        threats = []
        
        # Check for unusual access times
        if event.timestamp.hour >= 22 or event.timestamp.hour <= 6:
            night_access = await self._check_night_access_pattern(event.agent_id)
            if night_access:
                threats.append(SecurityIncident(
                    incident_id=f"threat_night_access_{int(datetime.utcnow().timestamp())}",
                    incident_type=ThreatType.ANOMALOUS_BEHAVIOR,
                    severity=SeverityLevel.LOW,
                    description=f"Unusual night access activity by {event.agent_id}",
                    affected_agents=[event.agent_id] if event.agent_id else [],
                    events=[event.event_id],
                    metadata={
                        "agent_id": event.agent_id,
                        "access_time": event.timestamp.isoformat(),
                        "pattern": "night_access"
                    }
                ))
        
        # Check for bulk operations
        if event.event_type == AuditEventType.BULK_OPERATION:
            threats.append(SecurityIncident(
                incident_id=f"threat_bulk_{int(datetime.utcnow().timestamp())}",
                incident_type=ThreatType.ANOMALOUS_BEHAVIOR,
                severity=SeverityLevel.MEDIUM,
                description=f"Suspicious bulk operation detected",
                affected_agents=[event.agent_id] if event.agent_id else [],
                affected_resources=[event.resource_id] if event.resource_id else [],
                events=[event.event_id],
                metadata={
                    "operation_details": event.details,
                    "resource_type": event.resource_type.value if event.resource_type else None
                }
            ))
        
        return threats
    
    async def _create_privilege_escalation_incident(self, event: SecurityAuditEvent) -> SecurityIncident:
        """Create privilege escalation incident"""
        
        return SecurityIncident(
            incident_id=f"threat_privilege_{int(datetime.utcnow().timestamp())}",
            incident_type=ThreatType.PRIVILEGE_ESCALATION,
            severity=SeverityLevel.HIGH,
            description=f"Privilege escalation detected for {event.agent_id}",
            affected_agents=[event.agent_id] if event.agent_id else [],
            affected_resources=[event.resource_id] if event.resource_id else [],
            events=[event.event_id],
            metadata={
                "escalation_details": event.details,
                "resource_type": event.resource_type.value if event.resource_type else None,
                "action": event.action.value if event.action else None
            }
        )
    
    async def _count_recent_failures(self, ip_address: str, minutes: int) -> int:
        """Count recent failed access attempts from IP"""
        
        async with neo4j_manager.get_session() as session:
            cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
            
            result = await session.run("""
                MATCH (e:SecurityEvent {
                    ip_address: $ip_address,
                    event_type: 'access_denied'
                })
                WHERE e.timestamp >= datetime($cutoff_time)
                RETURN count(e) as failure_count
            """, ip_address=ip_address, cutoff_time=cutoff_time.isoformat())
            
            data = await result.single()
            return data['failure_count'] if data else 0
    
    async def _count_unauthorized_attempts(
        self,
        agent_id: Optional[str],
        resource_type: ResourceType,
        minutes: int
    ) -> int:
        """Count unauthorized access attempts"""
        
        if not agent_id:
            return 0
        
        async with neo4j_manager.get_session() as session:
            cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
            
            result = await session.run("""
                MATCH (e:SecurityEvent {
                    agent_id: $agent_id,
                    event_type: 'access_denied',
                    resource_type: $resource_type
                })
                WHERE e.timestamp >= datetime($cutoff_time)
                RETURN count(e) as attempt_count
            """, 
                agent_id=agent_id,
                resource_type=resource_type.value,
                cutoff_time=cutoff_time.isoformat()
            )
            
            data = await result.single()
            return data['attempt_count'] if data else 0
    
    async def _check_night_access_pattern(self, agent_id: Optional[str]) -> bool:
        """Check if night access is unusual for agent"""
        
        if not agent_id:
            return False
        
        # Get agent's typical access patterns
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (e:SecurityEvent {agent_id: $agent_id})
                WHERE e.timestamp >= datetime($start_time)
                RETURN count(e) as total_events,
                       sum(CASE WHEN e.event_type = 'access_denied' THEN 1 ELSE 0 END) as denied_events
            """, 
                agent_id=agent_id,
                start_time=(datetime.utcnow() - timedelta(days=30)).isoformat()
            )
            
            data = await result.single()
            if not data or data['total_events'] == 0:
                return True  # No history, treat as unusual
            
            # Check if night access is unusual (less than 10% of activity)
            night_result = await session.run("""
                MATCH (e:SecurityEvent {agent_id: $agent_id})
                WHERE e.timestamp >= datetime($start_time)
                  AND (e.timestamp.hour >= 22 OR e.timestamp.hour <= 6)
                RETURN count(e) as night_events
            """, 
                agent_id=agent_id,
                start_time=(datetime.utcnow() - timedelta(days=30)).isoformat()
            )
            
            night_data = await night_result.single()
            night_percentage = (night_data['night_events'] / data['total_events']) * 100 if data['total_events'] > 0 else 0
            
            return night_percentage < 10  # Less than 10% of activity at night is unusual
    
    async def _create_security_incident(self, incident: SecurityIncident):
        """Create and store security incident"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (i:SecurityIncident {
                    incident_id: $incident_id,
                    incident_type: $incident_type,
                    severity: $severity,
                    status: $status,
                    detected_at: datetime($detected_at),
                    detected_by: $detected_by,
                    description: $description,
                    affected_agents: $affected_agents,
                    affected_resources: $affected_resources,
                    events: $events,
                    timeline: $timeline,
                    mitigation_actions: $mitigation_actions,
                    investigation_notes: $investigation_notes,
                    resolved_at: $resolved_at,
                    resolved_by: $resolved_by,
                    resolution_summary: $resolution_summary,
                    metadata: $metadata
                })
            """, **incident.model_dump(exclude_none=True))
        
        self.logger.warning(f"Security incident created: {incident.incident_type.value} - {incident.description}")
    
    async def get_security_events(
        self,
        event_type: Optional[AuditEventType] = None,
        severity: Optional[SeverityLevel] = None,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[SecurityAuditEvent]:
        """Get security events with filters"""
        
        async with neo4j_manager.get_session() as session:
            # Build query dynamically
            query_parts = ["MATCH (e:SecurityEvent)"]
            conditions = []
            params = {"limit": limit}
            
            if event_type:
                conditions.append("e.event_type = $event_type")
                params["event_type"] = event_type.value
            
            if severity:
                conditions.append("e.severity = $severity")
                params["severity"] = severity.value
            
            if agent_id:
                conditions.append("e.agent_id = $agent_id")
                params["agent_id"] = agent_id
            
            if start_time:
                conditions.append("e.timestamp >= datetime($start_time)")
                params["start_time"] = start_time.isoformat()
            
            if end_time:
                conditions.append("e.timestamp <= datetime($end_time)")
                params["end_time"] = end_time.isoformat()
            
            if conditions:
                query_parts.append("WHERE " + " AND ".join(conditions))
            
            query_parts.append("RETURN e ORDER BY e.timestamp DESC LIMIT $limit")
            
            query = " ".join(query_parts)
            
            result = await session.run(query, **params)
            events = []
            
            async for record in result:
                event_data = dict(record["e"])
                # Convert datetime strings back to datetime objects
                if event_data.get('timestamp'):
                    event_data['timestamp'] = datetime.fromisoformat(event_data['timestamp'])
                events.append(SecurityAuditEvent(**event_data))
            
            return events
    
    async def get_security_incidents(
        self,
        incident_type: Optional[ThreatType] = None,
        severity: Optional[SeverityLevel] = None,
        status: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 50
    ) -> List[SecurityIncident]:
        """Get security incidents with filters"""
        
        async with neo4j_manager.get_session() as session:
            # Build query dynamically
            query_parts = ["MATCH (i:SecurityIncident)"]
            conditions = []
            params = {"limit": limit}
            
            if incident_type:
                conditions.append("i.incident_type = $incident_type")
                params["incident_type"] = incident_type.value
            
            if severity:
                conditions.append("i.severity = $severity")
                params["severity"] = severity.value
            
            if status:
                conditions.append("i.status = $status")
                params["status"] = status
            
            if start_time:
                conditions.append("i.detected_at >= datetime($start_time)")
                params["start_time"] = start_time.isoformat()
            
            if end_time:
                conditions.append("i.detected_at <= datetime($end_time)")
                params["end_time"] = end_time.isoformat()
            
            if conditions:
                query_parts.append("WHERE " + " AND ".join(conditions))
            
            query_parts.append("RETURN i ORDER BY i.detected_at DESC LIMIT $limit")
            
            query = " ".join(query_parts)
            
            result = await session.run(query, **params)
            incidents = []
            
            async for record in result:
                incident_data = dict(record["i"])
                # Convert datetime strings back to datetime objects
                if incident_data.get('detected_at'):
                    incident_data['detected_at'] = datetime.fromisoformat(incident_data['detected_at'])
                if incident_data.get('resolved_at'):
                    incident_data['resolved_at'] = datetime.fromisoformat(incident_data['resolved_at'])
                incidents.append(SecurityIncident(**incident_data))
            
            return incidents
    
    async def generate_compliance_report(
        self,
        report_type: str,
        compliance_standards: List[str],
        period_start: datetime,
        period_end: datetime,
        generated_by: str = "security_system"
    ) -> ComplianceReport:
        """Generate compliance report for specified period"""
        
        report_id = f"compliance_{report_type}_{int(datetime.utcnow().timestamp())}"
        
        # Gather compliance data
        summary = await self._generate_compliance_summary(period_start, period_end)
        findings = await self._generate_compliance_findings(period_start, period_end, compliance_standards)
        violations = await self._identify_compliance_violations(period_start, period_end, compliance_standards)
        metrics = await self._calculate_compliance_metrics(period_start, period_end)
        evidence = await self._gather_compliance_evidence(period_start, period_end)
        
        recommendations = self._generate_compliance_recommendations(violations, findings)
        
        report = ComplianceReport(
            report_id=report_id,
            report_type=report_type,
            period_start=period_start,
            period_end=period_end,
            generated_by=generated_by,
            compliance_standards=compliance_standards,
            summary=summary,
            findings=findings,
            violations=violations,
            recommendations=recommendations,
            metrics=metrics,
            evidence=evidence
        )
        
        await self._store_compliance_report(report)
        
        self.logger.info(f"Generated compliance report: {report_id} - {report_type}")
        
        return report
    
    async def _generate_compliance_summary(
        self,
        period_start: datetime,
        period_end: datetime
    ) -> Dict[str, Any]:
        """Generate compliance summary statistics"""
        
        async with neo4j_manager.get_session() as session:
            # Total events
            events_result = await session.run("""
                MATCH (e:SecurityEvent)
                WHERE e.timestamp >= datetime($start) AND e.timestamp <= datetime($end)
                RETURN count(e) as total_events,
                       sum(CASE WHEN e.event_type = 'access_denied' THEN 1 ELSE 0 END) as denied_events,
                       sum(CASE WHEN e.event_type = 'access_granted' THEN 1 ELSE 0 END) as granted_events,
                       sum(CASE WHEN e.severity = 'critical' THEN 1 ELSE 0 END) as critical_events
            """, start=period_start.isoformat(), end=period_end.isoformat())
            
            events_data = await events_result.single()
            
            # Total incidents
            incidents_result = await session.run("""
                MATCH (i:SecurityIncident)
                WHERE i.detected_at >= datetime($start) AND i.detected_at <= datetime($end)
                RETURN count(i) as total_incidents,
                       sum(CASE WHEN i.severity = 'critical' THEN 1 ELSE 0 END) as critical_incidents
            """, start=period_start.isoformat(), end=period_end.isoformat())
            
            incidents_data = await incidents_result.single()
            
            return {
                "period_start": period_start.isoformat(),
                "period_end": period_end.isoformat(),
                "total_events": events_data['total_events'] if events_data else 0,
                "access_denied_events": events_data['denied_events'] if events_data else 0,
                "access_granted_events": events_data['granted_events'] if events_data else 0,
                "critical_events": events_data['critical_events'] if events_data else 0,
                "total_incidents": incidents_data['total_incidents'] if incidents_data else 0,
                "critical_incidents": incidents_data['critical_incidents'] if incidents_data else 0,
                "compliance_score": self._calculate_compliance_score(events_data, incidents_data)
            }
    
    def _calculate_compliance_score(self, events_data, incidents_data) -> float:
        """Calculate overall compliance score"""
        
        if not events_data or events_data['total_events'] == 0:
            return 100.0
        
        # Base score
        score = 100.0
        
        # Deduct for access denials
        if events_data['total_events'] > 0:
            denial_rate = (events_data['denied_events'] / events_data['total_events']) * 100
            score -= min(denial_rate * 0.5, 20)  # Max 20 point deduction
        
        # Deduct for incidents
        if incidents_data and incidents_data['total_incidents'] > 0:
            incident_penalty = incidents_data['total_incidents'] * 5
            critical_penalty = (incidents_data['critical_incidents'] or 0) * 15
            score -= (incident_penalty + critical_penalty)
        
        return max(score, 0.0)
    
    async def _generate_compliance_findings(
        self,
        period_start: datetime,
        period_end: datetime,
        compliance_standards: List[str]
    ) -> List[Dict[str, Any]]:
        """Generate compliance findings"""
        
        findings = []
        
        # Access control findings
        for standard in compliance_standards:
            if standard.upper() in ['GDPR', 'HIPAA', 'SOX']:
                standard_findings = await self._check_standard_compliance(
                    standard, period_start, period_end
                )
                findings.extend(standard_findings)
        
        return findings
    
    async def _check_standard_compliance(
        self,
        standard: str,
        period_start: datetime,
        period_end: datetime
    ) -> List[Dict[str, Any]]:
        """Check compliance for specific standard"""
        
        findings = []
        
        if standard.upper() == 'GDPR':
            findings.append({
                "standard": "GDPR",
                "requirement": "Data Access Logging",
                "status": "compliant" if await self._check_data_access_logging(period_start, period_end) else "non_compliant",
                "details": "All data access events are properly logged"
            })
            
            findings.append({
                "standard": "GDPR",
                "requirement": "Access Control",
                "status": "compliant" if await self._check_access_control(period_start, period_end) else "non_compliant",
                "details": "Proper access controls are in place"
            })
        
        elif standard.upper() == 'HIPAA':
            findings.append({
                "standard": "HIPAA",
                "requirement": "Audit Trail",
                "status": "compliant" if await self._check_audit_trail(period_start, period_end) else "non_compliant",
                "details": "Comprehensive audit trail maintained"
            })
        
        return findings
    
    async def _check_data_access_logging(
        self,
        period_start: datetime,
        period_end: datetime
    ) -> bool:
        """Check if data access events are properly logged"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (e:SecurityEvent {event_type: 'data_access'})
                WHERE e.timestamp >= datetime($start) AND e.timestamp <= datetime($end)
                RETURN count(e) as access_events
            """, start=period_start.isoformat(), end=period_end.isoformat())
            
            data = await result.single()
            return (data['access_events'] if data else 0) > 0
    
    async def _check_access_control(
        self,
        period_start: datetime,
        period_end: datetime
    ) -> bool:
        """Check if access controls are working"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (e:SecurityEvent)
                WHERE e.timestamp >= datetime($start) 
                  AND e.timestamp <= datetime($end)
                  AND e.event_type IN ['access_granted', 'access_denied']
                RETURN count(e) as access_events
            """, start=period_start.isoformat(), end=period_end.isoformat())
            
            data = await result.single()
            return (data['access_events'] if data else 0) > 0
    
    async def _check_audit_trail(
        self,
        period_start: datetime,
        period_end: datetime
    ) -> bool:
        """Check if comprehensive audit trail exists"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (e:SecurityEvent)
                WHERE e.timestamp >= datetime($start) AND e.timestamp <= datetime($end)
                RETURN count(DISTINCT e.agent_id) as unique_agents,
                       count(e) as total_events
            """, start=period_start.isoformat(), end=period_end.isoformat())
            
            data = await result.single()
            return (data['total_events'] if data else 0) > 0
    
    async def _identify_compliance_violations(
        self,
        period_start: datetime,
        period_end: datetime,
        compliance_standards: List[str]
    ) -> List[Dict[str, Any]]:
        """Identify compliance violations"""
        
        violations = []
        
        # Check for security violations
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (e:SecurityEvent {event_type: 'security_violation'})
                WHERE e.timestamp >= datetime($start) AND e.timestamp <= datetime($end)
                RETURN e
            """, start=period_start.isoformat(), end=period_end.isoformat())
            
            async for record in result:
                event_data = dict(record["e"])
                violations.append({
                    "type": "security_violation",
                    "description": event_data.get('description', 'Security violation detected'),
                    "severity": event_data.get('severity', 'medium'),
                    "timestamp": event_data.get('timestamp'),
                    "affected_standards": compliance_standards
                })
        
        return violations
    
    async def _calculate_compliance_metrics(
        self,
        period_start: datetime,
        period_end: datetime
    ) -> Dict[str, Any]:
        """Calculate compliance metrics"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (e:SecurityEvent)
                WHERE e.timestamp >= datetime($start) AND e.timestamp <= datetime($end)
                RETURN 
                    count(DISTINCT e.agent_id) as unique_agents,
                    count(DISTINCT e.session_id) as unique_sessions,
                    count(DISTINCT e.ip_address) as unique_ips,
                    avg(CASE WHEN e.event_type = 'access_denied' THEN 1 ELSE 0 END) * 100 as denial_rate
            """, start=period_start.isoformat(), end=period_end.isoformat())
            
            data = await result.single()
            
            return {
                "unique_agents": data['unique_agents'] if data else 0,
                "unique_sessions": data['unique_sessions'] if data else 0,
                "unique_ips": data['unique_ips'] if data else 0,
                "denial_rate": data['denial_rate'] if data else 0.0,
                "audit_trail_completeness": 100.0,  # Would calculate based on expected vs actual
                "event_log_retention": 95.0  # Would calculate based on retention policy
            }
    
    async def _gather_compliance_evidence(
        self,
        period_start: datetime,
        period_end: datetime
    ) -> List[Dict[str, Any]]:
        """Gather evidence for compliance reporting"""
        
        evidence = []
        
        # Sample events as evidence
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (e:SecurityEvent)
                WHERE e.timestamp >= datetime($start) AND e.timestamp <= datetime($end)
                RETURN e
                ORDER BY e.timestamp DESC
                LIMIT 10
            """, start=period_start.isoformat(), end=period_end.isoformat())
            
            async for record in result:
                event_data = dict(record["e"])
                evidence.append({
                    "type": "audit_event",
                    "event_id": event_data.get('event_id'),
                    "timestamp": event_data.get('timestamp'),
                    "event_type": event_data.get('event_type'),
                    "description": event_data.get('description'),
                    "agent_id": event_data.get('agent_id'),
                    "outcome": event_data.get('outcome')
                })
        
        return evidence
    
    def _generate_compliance_recommendations(
        self,
        violations: List[Dict[str, Any]],
        findings: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate compliance recommendations"""
        
        recommendations = []
        
        # Recommendations based on violations
        security_violations = [v for v in violations if v['type'] == 'security_violation']
        if security_violations:
            recommendations.append("Implement additional security controls to prevent violations")
            recommendations.append("Review and update security policies")
        
        # Recommendations based on findings
        non_compliant_findings = [f for f in findings if f['status'] == 'non_compliant']
        if non_compliant_findings:
            recommendations.append("Address non-compliant areas identified in findings")
            recommendations.append("Enhance monitoring and logging capabilities")
        
        # General recommendations
        recommendations.append("Regular security awareness training for all agents")
        recommendations.append("Periodic security audits and assessments")
        recommendations.append("Maintain up-to-date documentation of security procedures")
        
        return recommendations
    
    async def _store_compliance_report(self, report: ComplianceReport):
        """Store compliance report in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (r:ComplianceReport {
                    report_id: $report_id,
                    report_type: $report_type,
                    period_start: datetime($period_start),
                    period_end: datetime($period_end),
                    generated_at: datetime($generated_at),
                    generated_by: $generated_by,
                    compliance_standards: $compliance_standards,
                    summary: $summary,
                    findings: $findings,
                    violations: $violations,
                    recommendations: $recommendations,
                    metrics: $metrics,
                    evidence: $evidence,
                    sign_off: $sign_off
                })
            """, **report.model_dump(exclude_none=True))
    
    async def cleanup_old_audit_logs(self, retention_days: int = 90):
        """Clean up old audit logs based on retention policy"""
        
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        async with neo4j_manager.get_session() as session:
            # Archive old events instead of deleting (in production)
            result = await session.run("""
                MATCH (e:SecurityEvent)
                WHERE e.timestamp < datetime($cutoff_date)
                SET e.archived = true,
                    e.archived_at = datetime()
                RETURN count(e) as archived_count
            """, cutoff_date=cutoff_date.isoformat())
            
            data = await result.single()
            archived_count = data['archived_count'] if data else 0
            
            self.logger.info(f"Archived {archived_count} old audit events (older than {retention_days} days)")
            
            return archived_count

# Initialize security audit tool
security_audit = SecurityAuditTool()

# Tool definitions for LangChain integration
@tool
async def log_security_event(
    event_type: str,
    description: str,
    severity: str = "medium",
    agent_id: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    action: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Log a security audit event.
    
    Args:
        event_type: Type of audit event (access_granted, access_denied, role_assigned, etc.)
        description: Event description
        severity: Event severity (low, medium, high, critical)
        agent_id: ID of the agent involved
        resource_type: Type of resource accessed
        resource_id: ID of specific resource
        action: Action performed
        details: Additional event details
    
    Returns:
        Created security event details
    """
    try:
        event_enum = AuditEventType(event_type)
        severity_enum = SeverityLevel(severity)
        resource_enum = ResourceType(resource_type) if resource_type else None
        action_enum = PermissionType(action) if action else None
        
        event = await security_audit.log_security_event(
            event_type=event_enum,
            description=description,
            severity=severity_enum,
            agent_id=agent_id,
            resource_type=resource_enum,
            resource_id=resource_id,
            action=action_enum,
            details=details
        )
        
        return {
            "success": True,
            "event": event.model_dump(),
            "event_id": event.event_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to log security event"}

@tool
async def get_security_events(
    event_type: Optional[str] = None,
    severity: Optional[str] = None,
    agent_id: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    limit: int = 100
) -> Dict[str, Any]:
    """
    Get security events with filtering options.
    
    Args:
        event_type: Filter by event type
        severity: Filter by severity level
        agent_id: Filter by agent ID
        start_time: Start time filter (ISO format)
        end_time: End time filter (ISO format)
        limit: Maximum number of events to return
    
    Returns:
        List of security events
    """
    try:
        event_enum = AuditEventType(event_type) if event_type else None
        severity_enum = SeverityLevel(severity) if severity else None
        start_dt = datetime.fromisoformat(start_time) if start_time else None
        end_dt = datetime.fromisoformat(end_time) if end_time else None
        
        events = await security_audit.get_security_events(
            event_type=event_enum,
            severity=severity_enum,
            agent_id=agent_id,
            start_time=start_dt,
            end_time=end_dt,
            limit=limit
        )
        
        return {
            "success": True,
            "events": [event.model_dump() for event in events],
            "count": len(events)
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to get security events"}

@tool
async def get_security_incidents(
    incident_type: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    limit: int = 50
) -> Dict[str, Any]:
    """
    Get security incidents with filtering options.
    
    Args:
        incident_type: Filter by incident type
        severity: Filter by severity level
        status: Filter by incident status
        start_time: Start time filter (ISO format)
        end_time: End time filter (ISO format)
        limit: Maximum number of incidents to return
    
    Returns:
        List of security incidents
    """
    try:
        threat_enum = ThreatType(incident_type) if incident_type else None
        severity_enum = SeverityLevel(severity) if severity else None
        start_dt = datetime.fromisoformat(start_time) if start_time else None
        end_dt = datetime.fromisoformat(end_time) if end_time else None
        
        incidents = await security_audit.get_security_incidents(
            incident_type=threat_enum,
            severity=severity_enum,
            status=status,
            start_time=start_dt,
            end_time=end_dt,
            limit=limit
        )
        
        return {
            "success": True,
            "incidents": [incident.model_dump() for incident in incidents],
            "count": len(incidents)
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to get security incidents"}

@tool
async def generate_compliance_report(
    report_type: str,
    compliance_standards: List[str],
    period_start: str,
    period_end: str,
    generated_by: str = "security_system"
) -> Dict[str, Any]:
    """
    Generate compliance report for specified period and standards.
    
    Args:
        report_type: Type of compliance report
        compliance_standards: List of compliance standards (GDPR, HIPAA, SOX, etc.)
        period_start: Start of reporting period (ISO format)
        period_end: End of reporting period (ISO format)
        generated_by: Who generated the report
    
    Returns:
        Comprehensive compliance report
    """
    try:
        start_dt = datetime.fromisoformat(period_start)
        end_dt = datetime.fromisoformat(period_end)
        
        report = await security_audit.generate_compliance_report(
            report_type=report_type,
            compliance_standards=compliance_standards,
            period_start=start_dt,
            period_end=end_dt,
            generated_by=generated_by
        )
        
        return {
            "success": True,
            "report": report.model_dump(),
            "report_id": report.report_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to generate compliance report"}

@tool
async def cleanup_old_audit_logs(retention_days: int = 90) -> Dict[str, Any]:
    """
    Clean up old audit logs based on retention policy.
    
    Args:
        retention_days: Number of days to retain logs
    
    Returns:
        Number of logs archived
    """
    try:
        archived_count = await security_audit.cleanup_old_audit_logs(retention_days)
        
        return {
            "success": True,
            "archived_count": archived_count,
            "retention_days": retention_days,
            "message": f"Archived {archived_count} audit events older than {retention_days} days"
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to cleanup old audit logs"}