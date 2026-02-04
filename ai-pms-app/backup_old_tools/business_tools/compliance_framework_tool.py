"""
Compliance Framework with Regulatory Support

Provides comprehensive compliance management for various regulatory standards
including GDPR, HIPAA, SOX, PCI-DSS, and hotel industry regulations.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union, Set
from enum import Enum
from pydantic import BaseModel, Field, validator

from app.agents.database import AIAgent
from app.core.neo4j_db import neo4j_manager
from business_tools.security_audit_tool import SecurityAuditTool
from core.langchain_compat import tool, warn_if_unavailable

logger = logging.getLogger(__name__)

class ComplianceStandard(str, Enum):
    """Supported compliance standards"""
    GDPR = "gdpr"  # General Data Protection Regulation
    HIPAA = "hipaa"  # Health Insurance Portability and Accountability Act
    SOX = "sox"  # Sarbanes-Oxley Act
    PCI_DSS = "pci_dss"  # Payment Card Industry Data Security Standard
    ISO_27001 = "iso_27001"  # Information Security Management
    HOTEL_INDUSTRY = "hotel_industry"  # Hotel-specific regulations
    CCPA = "ccpa"  # California Consumer Privacy Act

class ComplianceControlType(str, Enum):
    """Types of compliance controls"""
    PREVENTIVE = "preventive"
    DETECTIVE = "detective"
    CORRECTIVE = "corrective"
    ADMINISTRATIVE = "administrative"
    TECHNICAL = "technical"
    PHYSICAL = "physical"

class ComplianceStatus(str, Enum):
    """Compliance status levels"""
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    PARTIALLY_COMPLIANT = "partially_compliant"
    NOT_ASSESSED = "not_assessed"
    IN_PROGRESS = "in_progress"

class ComplianceRequirement(BaseModel):
    """Individual compliance requirement"""
    requirement_id: str
    standard: ComplianceStandard
    category: str
    code: str  # Standard-specific code (e.g., GDPR Art. 32)
    title: str
    description: str
    control_type: ComplianceControlType
    mandatory: bool = True
    evidence_required: List[str]
    testing_procedure: Optional[str] = None
    frequency: str = "annual"  # annual, quarterly, monthly, continuous
    owner: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ComplianceAssessment(BaseModel):
    """Compliance assessment result"""
    assessment_id: str
    requirement_id: str
    standard: ComplianceStandard
    assessed_by: str
    assessed_at: datetime = Field(default_factory=datetime.utcnow)
    status: ComplianceStatus
    score: float  # 0-100
    findings: List[str]
    evidence: List[Dict[str, Any]]
    recommendations: List[str]
    next_assessment_date: datetime
    assessor_notes: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class ComplianceControl(BaseModel):
    """Compliance control implementation"""
    control_id: str
    requirement_id: str
    name: str
    description: str
    control_type: ComplianceControlType
    implementation_status: str  # implemented, partial, not_implemented
    effectiveness: Optional[str] = None  # high, medium, low
    testing_results: Optional[Dict[str, Any]] = None
    last_tested: Optional[datetime] = None
    next_test_date: Optional[datetime] = None
    owner: Optional[str] = None
    documentation: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ComplianceFrameworkTool:
    """Comprehensive compliance management framework"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.security_audit = SecurityAuditTool()
    
    async def initialize_compliance_standards(self):
        """Initialize compliance standards and requirements"""
        
        standards_to_initialize = [
            (ComplianceStandard.GDPR, await self._get_gdpr_requirements()),
            (ComplianceStandard.HIPAA, await self._get_hipaa_requirements()),
            (ComplianceStandard.SOX, await self._get_sox_requirements()),
            (ComplianceStandard.PCI_DSS, await self._get_pci_dss_requirements()),
            (ComplianceStandard.HOTEL_INDUSTRY, await self._get_hotel_industry_requirements()),
            (ComplianceStandard.CCPA, await self._get_ccpa_requirements()),
        ]
        
        for standard, requirements in standards_to_initialize:
            await self._store_compliance_requirements(standard, requirements)
        
        self.logger.info("Compliance standards initialized successfully")
    
    async def _get_gdpr_requirements(self) -> List[ComplianceRequirement]:
        """Get GDPR compliance requirements"""
        
        return [
            ComplianceRequirement(
                requirement_id="gdpr_001",
                standard=ComplianceStandard.GDPR,
                category="Data Protection",
                code="Art. 32",
                title="Security of Processing",
                description="Implement appropriate technical and organizational measures to ensure a level of security appropriate to the risk",
                control_type=ComplianceControlType.TECHNICAL,
                evidence_required=["security_policies", "encryption_evidence", "access_controls"],
                testing_procedure="Review security measures and test effectiveness",
                frequency="continuous"
            ),
            ComplianceRequirement(
                requirement_id="gdpr_002",
                standard=ComplianceStandard.GDPR,
                category="Data Subject Rights",
                code="Art. 15",
                title="Right of Access",
                description="Provide data subjects with access to their personal data",
                control_type=ComplianceControlType.ADMINISTRATIVE,
                evidence_required=["data_access_procedures", "request_logs", "response_times"],
                testing_procedure="Test data access request process",
                frequency="quarterly"
            ),
            ComplianceRequirement(
                requirement_id="gdpr_003",
                standard=ComplianceStandard.GDPR,
                category="Breach Notification",
                code="Art. 33",
                title="Notification of Personal Data Breach",
                description="Notify supervisory authority of personal data breaches within 72 hours",
                control_type=ComplianceControlType.DETECTIVE,
                evidence_required=["breach_detection_procedures", "notification_templates", "response_logs"],
                testing_procedure="Test breach detection and notification procedures",
                frequency="semi_annual"
            ),
            ComplianceRequirement(
                requirement_id="gdpr_004",
                standard=ComplianceStandard.GDPR,
                category="Data Minimization",
                code="Art. 5",
                title="Data Minimization",
                description="Collect and process only necessary personal data",
                control_type=ComplianceControlType.ADMINISTRATIVE,
                evidence_required=["data_inventory", "retention_policies", "minimization_procedures"],
                testing_procedure="Review data collection and retention practices",
                frequency="annual"
            )
        ]
    
    async def _get_hipaa_requirements(self) -> List[ComplianceRequirement]:
        """Get HIPAA compliance requirements"""
        
        return [
            ComplianceRequirement(
                requirement_id="hipaa_001",
                standard=ComplianceStandard.HIPAA,
                category="Security Rule",
                code="164.308(a)(1)",
                title="Security Management Process",
                description="Implement policies and procedures to prevent, detect, contain, and correct security violations",
                control_type=ComplianceControlType.ADMINISTRATIVE,
                evidence_required=["security_policies", "incident_response_plan", "risk_analysis"],
                testing_procedure="Review security management processes",
                frequency="annual"
            ),
            ComplianceRequirement(
                requirement_id="hipaa_002",
                standard=ComplianceStandard.HIPAA,
                category="Access Controls",
                code="164.312(a)(1)",
                title="Access Control",
                description="Implement technical policies and procedures for electronic information systems that maintain electronic protected health information",
                control_type=ComplianceControlType.TECHNICAL,
                evidence_required=["access_control_systems", "authentication_logs", "authorization_procedures"],
                testing_procedure="Test access control mechanisms",
                frequency="quarterly"
            ),
            ComplianceRequirement(
                requirement_id="hipaa_003",
                standard=ComplianceStandard.HIPAA,
                category="Audit Controls",
                code="164.312(b)",
                title="Audit Controls",
                description="Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems",
                control_type=ComplianceControlType.DETECTIVE,
                evidence_required=["audit_logs", "monitoring_systems", "log_review_procedures"],
                testing_procedure="Review audit trail completeness and accuracy",
                frequency="continuous"
            )
        ]
    
    async def _get_sox_requirements(self) -> List[ComplianceRequirement]:
        """Get SOX compliance requirements"""
        
        return [
            ComplianceRequirement(
                requirement_id="sox_001",
                standard=ComplianceStandard.SOX,
                category="Internal Control",
                code="404(a)",
                title="Internal Control Assessment",
                description="Management shall assess internal controls and report on their effectiveness",
                control_type=ComplianceControlType.ADMINISTRATIVE,
                evidence_required=["control_assessments", "management_reports", "testing_documentation"],
                testing_procedure="Review internal control assessment process",
                frequency="quarterly"
            ),
            ComplianceRequirement(
                requirement_id="sox_002",
                standard=ComplianceStandard.SOX,
                category="Data Retention",
                code="802(a)",
                title="Record Retention",
                description="Maintain records for specific retention periods",
                control_type=ComplianceControlType.ADMINISTRATIVE,
                evidence_required=["retention_policies", "archival_systems", "destruction_logs"],
                testing_procedure="Verify record retention compliance",
                frequency="annual"
            )
        ]
    
    async def _get_pci_dss_requirements(self) -> List[ComplianceRequirement]:
        """Get PCI-DSS compliance requirements"""
        
        return [
            ComplianceRequirement(
                requirement_id="pci_001",
                standard=ComplianceStandard.PCI_DSS,
                category="Network Security",
                code="Req 1",
                title="Install and Maintain Firewall Configuration",
                description="Install and maintain a firewall configuration to protect cardholder data",
                control_type=ComplianceControlType.TECHNICAL,
                evidence_required=["firewall_configurations", "network_diagrams", "rule_reviews"],
                testing_procedure="Review firewall configurations and test effectiveness",
                frequency="quarterly"
            ),
            ComplianceRequirement(
                requirement_id="pci_002",
                standard=ComplianceStandard.PCI_DSS,
                category="Data Protection",
                code="Req 3",
                title="Protect Stored Cardholder Data",
                description="Protect stored cardholder data through encryption and other security measures",
                control_type=ComplianceControlType.TECHNICAL,
                evidence_required=["encryption_evidence", "key_management", "data_discovery"],
                testing_procedure="Verify cardholder data encryption and storage protection",
                frequency="quarterly"
            )
        ]
    
    async def _get_hotel_industry_requirements(self) -> List[ComplianceRequirement]:
        """Get hotel industry specific requirements"""
        
        return [
            ComplianceRequirement(
                requirement_id="hotel_001",
                standard=ComplianceStandard.HOTEL_INDUSTRY,
                category="Guest Privacy",
                code="GP-001",
                title="Guest Information Protection",
                description="Protect guest personal information and ensure privacy",
                control_type=ComplianceControlType.TECHNICAL,
                evidence_required=["guest_data_protection", "privacy_policies", "staff_training"],
                testing_procedure="Review guest information protection measures",
                frequency="quarterly"
            ),
            ComplianceRequirement(
                requirement_id="hotel_002",
                standard=ComplianceStandard.HOTEL_INDUSTRY,
                category="Safety & Security",
                code="SS-001",
                title="Guest Safety",
                description="Maintain guest safety and security systems",
                control_type=ComplianceControlType.PHYSICAL,
                evidence_required=["safety_systems", "emergency_procedures", "staff_training"],
                testing_procedure="Test emergency response and safety systems",
                frequency="semi_annual"
            )
        ]
    
    async def _get_ccpa_requirements(self) -> List[ComplianceRequirement]:
        """Get CCPA compliance requirements"""
        
        return [
            ComplianceRequirement(
                requirement_id="ccpa_001",
                standard=ComplianceStandard.CCPA,
                category="Consumer Rights",
                code="1798.100",
                title="Right to Know",
                description="Inform consumers about personal data collected and used",
                control_type=ComplianceControlType.ADMINISTRATIVE,
                evidence_required=["privacy_policy", "data_inventory", "disclosure_procedures"],
                testing_procedure="Test consumer data disclosure process",
                frequency="annual"
            ),
            ComplianceRequirement(
                requirement_id="ccpa_002",
                standard=ComplianceStandard.CCPA,
                category="Data Deletion",
                code="1798.105",
                title="Right to Delete",
                description="Delete consumer personal data upon request",
                control_type=ComplianceControlType.ADMINISTRATIVE,
                evidence_required=["deletion_procedures", "request_logs", "verification_processes"],
                testing_procedure="Test data deletion request process",
                frequency="quarterly"
            )
        ]
    
    async def _store_compliance_requirements(
        self,
        standard: ComplianceStandard,
        requirements: List[ComplianceRequirement]
    ):
        """Store compliance requirements in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            for req in requirements:
                await session.run("""
                    MERGE (r:ComplianceRequirement {
                        requirement_id: $requirement_id
                    })
                    SET r.standard = $standard,
                        r.category = $category,
                        r.code = $code,
                        r.title = $title,
                        r.description = $description,
                        r.control_type = $control_type,
                        r.mandatory = $mandatory,
                        r.evidence_required = $evidence_required,
                        r.testing_procedure = $testing_procedure,
                        r.frequency = $frequency,
                        r.owner = $owner,
                        r.created_at = datetime($created_at),
                        r.updated_at = datetime($updated_at)
                """, **req.model_dump())
        
        self.logger.info(f"Stored {len(requirements)} requirements for {standard.value}")
    
    async def conduct_compliance_assessment(
        self,
        requirement_id: str,
        assessor_id: str,
        findings: List[str],
        evidence: List[Dict[str, Any]],
        score: float,
        status: ComplianceStatus,
        recommendations: List[str] = None,
        next_assessment_days: int = 365,
        assessor_notes: Optional[str] = None
    ) -> ComplianceAssessment:
        """Conduct compliance assessment for a specific requirement"""
        
        assessment_id = f"assessment_{int(datetime.utcnow().timestamp())}"
        next_assessment_date = datetime.utcnow() + timedelta(days=next_assessment_days)
        
        assessment = ComplianceAssessment(
            assessment_id=assessment_id,
            requirement_id=requirement_id,
            standard=await self._get_requirement_standard(requirement_id),
            assessed_by=assessor_id,
            status=status,
            score=score,
            findings=findings,
            evidence=evidence,
            recommendations=recommendations or [],
            next_assessment_date=next_assessment_date,
            assessor_notes=assessor_notes
        )
        
        await self._store_assessment(assessment)
        
        # Log assessment event
        await self.security_audit.log_security_event(
            event_type="configuration_change",
            description=f"Compliance assessment completed for {requirement_id}",
            severity="low",
            details={
                "assessment_id": assessment_id,
                "score": score,
                "status": status.value
            }
        )
        
        self.logger.info(f"Conducted compliance assessment: {assessment_id} - Score: {score}")
        
        return assessment
    
    async def _get_requirement_standard(self, requirement_id: str) -> ComplianceStandard:
        """Get the standard for a requirement"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (r:ComplianceRequirement {requirement_id: $requirement_id})
                RETURN r.standard as standard
            """, requirement_id=requirement_id)
            
            data = await result.single()
            if data and data['standard']:
                return ComplianceStandard(data['standard'])
            
            # Default to GDPR if not found
            return ComplianceStandard.GDPR
    
    async def _store_assessment(self, assessment: ComplianceAssessment):
        """Store compliance assessment in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                MATCH (req:ComplianceRequirement {requirement_id: $requirement_id})
                CREATE (a:ComplianceAssessment {
                    assessment_id: $assessment_id,
                    assessed_by: $assessed_by,
                    assessed_at: datetime($assessed_at),
                    status: $status,
                    score: $score,
                    findings: $findings,
                    evidence: $evidence,
                    recommendations: $recommendations,
                    next_assessment_date: datetime($next_assessment_date),
                    assessor_notes: $assessor_notes,
                    metadata: $metadata
                })
                CREATE (a)-[:ASSESSES]->(req)
            """, **assessment.model_dump(exclude={'requirement_id', 'standard'}))
    
    async def implement_compliance_control(
        self,
        requirement_id: str,
        name: str,
        description: str,
        control_type: ComplianceControlType,
        owner: str,
        documentation: Optional[str] = None
    ) -> ComplianceControl:
        """Implement a compliance control"""
        
        control_id = f"control_{int(datetime.utcnow().timestamp())}"
        
        control = ComplianceControl(
            control_id=control_id,
            requirement_id=requirement_id,
            name=name,
            description=description,
            control_type=control_type,
            implementation_status="implemented",
            owner=owner,
            documentation=documentation
        )
        
        await self._store_control(control)
        
        # Log control implementation
        await self.security_audit.log_security_event(
            event_type="configuration_change",
            description=f"Compliance control implemented: {name}",
            severity="low",
            details={
                "control_id": control_id,
                "requirement_id": requirement_id,
                "control_type": control_type.value
            }
        )
        
        self.logger.info(f"Implemented compliance control: {control_id} - {name}")
        
        return control
    
    async def _store_control(self, control: ComplianceControl):
        """Store compliance control in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                MATCH (req:ComplianceRequirement {requirement_id: $requirement_id})
                CREATE (c:ComplianceControl {
                    control_id: $control_id,
                    name: $name,
                    description: $description,
                    control_type: $control_type,
                    implementation_status: $implementation_status,
                    effectiveness: $effectiveness,
                    testing_results: $testing_results,
                    last_tested: $last_tested,
                    next_test_date: $next_test_date,
                    owner: $owner,
                    documentation: $documentation,
                    created_at: datetime($created_at),
                    updated_at: datetime($updated_at)
                })
                CREATE (c)-[:IMPLEMENTS]->(req)
            """, **control.model_dump())
    
    async def get_compliance_dashboard(
        self,
        standards: Optional[List[ComplianceStandard]] = None
    ) -> Dict[str, Any]:
        """Get comprehensive compliance dashboard"""
        
        if not standards:
            standards = list(ComplianceStandard)
        
        dashboard = {
            "generated_at": datetime.utcnow().isoformat(),
            "overall_compliance_score": 0.0,
            "standards": {}
        }
        
        total_score = 0.0
        standard_count = 0
        
        for standard in standards:
            standard_data = await self._get_standard_compliance_data(standard)
            dashboard["standards"][standard.value] = standard_data
            
            if standard_data["overall_score"] > 0:
                total_score += standard_data["overall_score"]
                standard_count += 1
        
        # Calculate overall score
        if standard_count > 0:
            dashboard["overall_compliance_score"] = total_score / standard_count
        
        # Get recent assessments
        dashboard["recent_assessments"] = await self._get_recent_assessments(limit=10)
        
        # Get upcoming assessments
        dashboard["upcoming_assessments"] = await self._get_upcoming_assessments(limit=10)
        
        # Get critical issues
        dashboard["critical_issues"] = await self._get_critical_issues()
        
        return dashboard
    
    async def _get_standard_compliance_data(self, standard: ComplianceStandard) -> Dict[str, Any]:
        """Get compliance data for a specific standard"""
        
        async with neo4j_manager.get_session() as session:
            # Get all requirements for the standard
            requirements_result = await session.run("""
                MATCH (r:ComplianceRequirement {standard: $standard})
                RETURN r
            """, standard=standard.value)
            
            requirements = []
            async for record in requirements_result:
                requirements.append(dict(record["r"]))
            
            # Get latest assessments for each requirement
            assessments = []
            for req in requirements:
                assessment_result = await session.run("""
                    MATCH (req:ComplianceRequirement {requirement_id: $req_id})<-[:ASSESSES]-(a:ComplianceAssessment)
                    RETURN a
                    ORDER BY a.assessed_at DESC
                    LIMIT 1
                """, req_id=req["requirement_id"])
                
                assessment_data = await assessment_result.single()
                if assessment_data:
                    assessments.append(dict(assessment_data["a"]))
            
            # Calculate scores
            if assessments:
                total_score = sum(a["score"] for a in assessments)
                overall_score = total_score / len(assessments)
            else:
                overall_score = 0.0
            
            # Get status counts
            status_counts = {"compliant": 0, "non_compliant": 0, "partially_compliant": 0, "not_assessed": 0}
            for assessment in assessments:
                status_counts[assessment["status"]] = status_counts.get(assessment["status"], 0) + 1
            
            return {
                "standard": standard.value,
                "total_requirements": len(requirements),
                "assessed_requirements": len(assessments),
                "overall_score": overall_score,
                "status_distribution": status_counts,
                "latest_assessment": max([a["assessed_at"] for a in assessments]) if assessments else None
            }
    
    async def _get_recent_assessments(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent compliance assessments"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (a:ComplianceAssessment)
                RETURN a
                ORDER BY a.assessed_at DESC
                LIMIT $limit
            """, limit=limit)
            
            assessments = []
            async for record in result:
                assessment_data = dict(record["a"])
                assessments.append(assessment_data)
            
            return assessments
    
    async def _get_upcoming_assessments(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get upcoming compliance assessments"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (a:ComplianceAssessment)
                WHERE a.next_assessment_date > datetime()
                RETURN a
                ORDER BY a.next_assessment_date ASC
                LIMIT $limit
            """, limit=limit)
            
            assessments = []
            async for record in result:
                assessment_data = dict(record["a"])
                assessments.append(assessment_data)
            
            return assessments
    
    async def _get_critical_issues(self) -> List[Dict[str, Any]]:
        """Get critical compliance issues"""
        
        async with neo4j_manager.get_session() as session:
            result = await session.run("""
                MATCH (a:ComplianceAssessment)
                WHERE a.status = 'non_compliant' AND a.score < 50
                RETURN a
                ORDER BY a.assessed_at DESC
                LIMIT 20
            """)
            
            issues = []
            async for record in result:
                issue_data = dict(record["a"])
                issues.append(issue_data)
            
            return issues
    
    async def generate_compliance_certification(
        self,
        standard: ComplianceStandard,
        certifier: str,
        certification_date: Optional[datetime] = None,
        valid_until_days: int = 365
    ) -> Dict[str, Any]:
        """Generate compliance certification for a standard"""
        
        if not certification_date:
            certification_date = datetime.utcnow()
        
        valid_until = certification_date + timedelta(days=valid_until_days)
        
        # Get standard compliance data
        standard_data = await self._get_standard_compliance_data(standard)
        
        # Validate compliance level for certification
        if standard_data["overall_score"] < 80:
            raise ValueError(f"Compliance score {standard_data['overall_score']} is insufficient for certification (minimum 80 required)")
        
        certification_id = f"cert_{standard.value}_{int(certification_date.timestamp())}"
        
        certification = {
            "certification_id": certification_id,
            "standard": standard.value,
            "certifier": certifier,
            "certification_date": certification_date.isoformat(),
            "valid_until": valid_until.isoformat(),
            "compliance_score": standard_data["overall_score"],
            "assessed_requirements": standard_data["assessed_requirements"],
            "total_requirements": standard_data["total_requirements"],
            "status": "certified",
            "generated_at": datetime.utcnow().isoformat()
        }
        
        await self._store_certification(certification)
        
        # Log certification event
        await self.security_audit.log_security_event(
            event_type="configuration_change",
            description=f"Compliance certification generated for {standard.value}",
            severity="low",
            details={
                "certification_id": certification_id,
                "certifier": certifier,
                "score": standard_data["overall_score"]
            }
        )
        
        self.logger.info(f"Generated compliance certification: {certification_id}")
        
        return certification
    
    async def _store_certification(self, certification: Dict[str, Any]):
        """Store certification in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (c:ComplianceCertification {
                    certification_id: $certification_id,
                    standard: $standard,
                    certifier: $certifier,
                    certification_date: datetime($certification_date),
                    valid_until: datetime($valid_until),
                    compliance_score: $compliance_score,
                    assessed_requirements: $assessed_requirements,
                    total_requirements: $total_requirements,
                    status: $status,
                    generated_at: datetime($generated_at)
                })
            """, **certification)
    
    async def schedule_compliance_monitoring(
        self,
        requirement_ids: List[str],
        monitoring_frequency: str,
        notification_emails: List[str],
        auto_remediation: bool = False
    ) -> Dict[str, Any]:
        """Schedule automated compliance monitoring"""
        
        monitoring_id = f"monitor_{int(datetime.utcnow().timestamp())}"
        
        monitoring_config = {
            "monitoring_id": monitoring_id,
            "requirement_ids": requirement_ids,
            "monitoring_frequency": monitoring_frequency,
            "notification_emails": notification_emails,
            "auto_remediation": auto_remediation,
            "created_at": datetime.utcnow().isoformat(),
            "status": "active"
        }
        
        await self._store_monitoring_config(monitoring_config)
        
        self.logger.info(f"Scheduled compliance monitoring: {monitoring_id}")
        
        return monitoring_config
    
    async def _store_monitoring_config(self, config: Dict[str, Any]):
        """Store monitoring configuration in Neo4j"""
        
        async with neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (m:ComplianceMonitoring {
                    monitoring_id: $monitoring_id,
                    requirement_ids: $requirement_ids,
                    monitoring_frequency: $monitoring_frequency,
                    notification_emails: $notification_emails,
                    auto_remediation: $auto_remediation,
                    created_at: datetime($created_at),
                    status: $status
                })
            """, **config)

# Initialize compliance framework tool
compliance_framework = ComplianceFrameworkTool()

# Tool definitions for LangChain integration
@tool
async def initialize_compliance_standards() -> Dict[str, Any]:
    """
    Initialize all compliance standards and requirements.
    
    Returns:
        Initialization status and details
    """
    try:
        await compliance_framework.initialize_compliance_standards()
        
        return {
            "success": True,
            "message": "Compliance standards initialized successfully",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to initialize compliance standards"}

@tool
async def conduct_compliance_assessment(
    requirement_id: str,
    assessor_id: str,
    findings: List[str],
    evidence: List[Dict[str, Any]],
    score: float,
    status: str,
    recommendations: Optional[List[str]] = None,
    next_assessment_days: int = 365
) -> Dict[str, Any]:
    """
    Conduct compliance assessment for a specific requirement.
    
    Args:
        requirement_id: ID of the requirement being assessed
        assessor_id: ID of the assessor
        findings: List of assessment findings
        evidence: List of evidence items
        score: Compliance score (0-100)
        status: Assessment status (compliant, non_compliant, partially_compliant, etc.)
        recommendations: Optional list of recommendations
        next_assessment_days: Days until next assessment
    
    Returns:
        Assessment result details
    """
    try:
        status_enum = ComplianceStatus(status)
        
        assessment = await compliance_framework.conduct_compliance_assessment(
            requirement_id=requirement_id,
            assessor_id=assessor_id,
            findings=findings,
            evidence=evidence,
            score=score,
            status=status_enum,
            recommendations=recommendations,
            next_assessment_days=next_assessment_days
        )
        
        return {
            "success": True,
            "assessment": assessment.model_dump(),
            "assessment_id": assessment.assessment_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to conduct compliance assessment"}

@tool
async def implement_compliance_control(
    requirement_id: str,
    name: str,
    description: str,
    control_type: str,
    owner: str,
    documentation: Optional[str] = None
) -> Dict[str, Any]:
    """
    Implement a compliance control for a requirement.
    
    Args:
        requirement_id: ID of the requirement
        name: Control name
        description: Control description
        control_type: Type of control (preventive, detective, corrective, etc.)
        owner: Control owner
        documentation: Optional documentation reference
    
    Returns:
        Implemented control details
    """
    try:
        control_type_enum = ComplianceControlType(control_type)
        
        control = await compliance_framework.implement_compliance_control(
            requirement_id=requirement_id,
            name=name,
            description=description,
            control_type=control_type_enum,
            owner=owner,
            documentation=documentation
        )
        
        return {
            "success": True,
            "control": control.model_dump(),
            "control_id": control.control_id
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to implement compliance control"}

@tool
async def get_compliance_dashboard(
    standards: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Get comprehensive compliance dashboard.
    
    Args:
        standards: Optional list of standards to include (gdpr, hipaa, sox, etc.)
    
    Returns:
        Compliance dashboard with scores and status
    """
    try:
        standard_enums = None
        if standards:
            standard_enums = [ComplianceStandard(s) for s in standards]
        
        dashboard = await compliance_framework.get_compliance_dashboard(standard_enums)
        
        return {
            "success": True,
            "dashboard": dashboard
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to get compliance dashboard"}

@tool
async def generate_compliance_certification(
    standard: str,
    certifier: str,
    valid_until_days: int = 365
) -> Dict[str, Any]:
    """
    Generate compliance certification for a standard.
    
    Args:
        standard: Compliance standard (gdpr, hipaa, sox, etc.)
        certifier: Name of the certifying body/person
        valid_until_days: Number of days until certification expires
    
    Returns:
        Compliance certification details
    """
    try:
        standard_enum = ComplianceStandard(standard)
        
        certification = await compliance_framework.generate_compliance_certification(
            standard=standard_enum,
            certifier=certifier,
            valid_until_days=valid_until_days
        )
        
        return {
            "success": True,
            "certification": certification,
            "certification_id": certification["certification_id"]
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Failed to generate compliance certification"}