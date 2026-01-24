#!/usr/bin/env python3
"""
Consolidate Security Reports
Combines multiple security scan reports into a comprehensive report.
"""

import json
import os
import sys
from typing import Dict, List, Any
from datetime import datetime

class SecurityReportConsolidator:
    def __init__(self, input_directory: str):
        self.input_directory = input_directory
        self.reports = {}
        self.consolidated_report = {}
    
    def load_reports(self) -> Dict:
        """Load all security reports from the input directory"""
        if not os.path.exists(self.input_directory):
            return {'error': f'Directory {self.input_directory} not found'}
        
        report_files = [f for f in os.listdir(self.input_directory) 
                        if f.endswith('.json') or f.endswith('.sarif')]
        
        for report_file in report_files:
            file_path = os.path.join(self.input_directory, report_file)
            
            try:
                with open(file_path, 'r') as f:
                    report_data = json.load(f)
                
                # Categorize report based on filename or content
                report_type = self._categorize_report(report_file, report_data)
                self.reports[report_type] = {
                    'filename': report_file,
                    'data': report_data
                }
                
            except json.JSONDecodeError as e:
                print(f"Error parsing {report_file}: {e}")
            except Exception as e:
                print(f"Error loading {report_file}: {e}")
        
        return self.reports
    
    def _categorize_report(self, filename: str, data: Dict) -> str:
        """Categorize report based on filename and content"""
        filename_lower = filename.lower()
        
        if 'trivy' in filename_lower or 'vulnerability' in filename_lower:
            return 'vulnerability_scan'
        elif 'dependency' in filename_lower or 'safety' in filename_lower:
            return 'dependency_security'
        elif 'bandit' in filename_lower or 'semgrep' in filename_lower:
            return 'code_security'
        elif 'zap' in filename_lower or 'owasp' in filename_lower:
            return 'application_security'
        elif 'docker' in filename_lower or 'container' in filename_lower:
            return 'container_security'
        elif 'iac' in filename_lower or 'checkov' in filename_lower:
            return 'infrastructure_security'
        elif 'gdpr' in filename_lower or 'pii' in filename_lower:
            return 'privacy_compliance'
        elif 'soc2' in filename_lower:
            return 'soc2_compliance'
        elif 'gitleaks' in filename_lower or 'secret' in filename_lower:
            return 'secret_scanning'
        elif 'audit' in filename_lower:
            return 'audit_findings'
        else:
            return 'general_security'
    
    def consolidate_reports(self) -> Dict:
        """Consolidate all reports into a comprehensive report"""
        self.consolidated_report = {
            'consolidated_security_report': {
                'timestamp': datetime.utcnow().isoformat(),
                'summary': self._generate_summary(),
                'findings_by_category': self._categorize_findings(),
                'risk_assessment': self._perform_risk_assessment(),
                'compliance_status': self._assess_compliance(),
                'recommendations': self._generate_recommendations(),
                'detailed_reports': self._get_detailed_findings()
            }
        }
        
        return self.consolidated_report
    
    def _generate_summary(self) -> Dict:
        """Generate overall security summary"""
        total_findings = 0
        critical_findings = 0
        high_findings = 0
        medium_findings = 0
        low_findings = 0
        
        report_categories = list(self.reports.keys())
        
        # Extract findings from all reports
        for report_type, report_info in self.reports.items():
            data = report_info['data']
            
            # Try different common structures for findings
            findings = self._extract_findings(data)
            total_findings += len(findings)
            
            # Count by severity
            for finding in findings:
                severity = finding.get('severity', 'low').lower()
                if severity == 'critical':
                    critical_findings += 1
                elif severity == 'high':
                    high_findings += 1
                elif severity == 'medium':
                    medium_findings += 1
                else:
                    low_findings += 1
        
        # Calculate security score
        security_score = max(0, 100 - (critical_findings * 25) - (high_findings * 15) - 
                           (medium_findings * 8) - (low_findings * 3))
        
        # Determine overall status
        if critical_findings > 0:
            overall_status = 'critical'
        elif high_findings > 0:
            overall_status = 'high'
        elif medium_findings > 0:
            overall_status = 'medium'
        elif low_findings > 0:
            overall_status = 'low'
        else:
            overall_status = 'pass'
        
        return {
            'reports_processed': len(report_categories),
            'report_categories': report_categories,
            'total_findings': total_findings,
            'findings_by_severity': {
                'critical': critical_findings,
                'high': high_findings,
                'medium': medium_findings,
                'low': low_findings
            },
            'security_score': security_score,
            'overall_status': overall_status
        }
    
    def _extract_findings(self, data: Dict) -> List[Dict]:
        """Extract findings from different report formats"""
        findings = []
        
        # Handle SARIF format
        if 'runs' in data:
            for run in data.get('runs', []):
                for result in run.get('results', []):
                    level = result.get('level', 'note')
                    severity = 'critical' if level == 'error' else level
                    findings.append({
                        'type': result.get('ruleId', 'unknown'),
                        'severity': severity,
                        'message': result.get('message', {}).get('text', ''),
                        'file': result.get('locations', [{}])[0].get('physicalLocation', {}).get('artifactLocation', {}).get('uri', '')
                    })
        
        # Handle custom report formats
        elif 'findings' in data:
            findings.extend(data.get('findings', []))
        elif 'violations' in data:
            findings.extend(data.get('violations', []))
        elif 'results' in data:
            findings.extend(data.get('results', []))
        elif 'security_checks' in data:
            for check_name, check_result in data.get('security_checks', {}).items():
                if isinstance(check_result, dict) and check_result.get('status') not in ['pass']:
                    findings.append({
                        'type': check_name,
                        'severity': check_result.get('status', 'medium'),
                        'message': check_result.get('description', ''),
                        'details': check_result
                    })
        
        return findings
    
    def _categorize_findings(self) -> Dict:
        """Categorize findings by type and severity"""
        categorized = {}
        
        for report_type, report_info in self.reports.items():
            data = report_info['data']
            findings = self._extract_findings(data)
            
            # Group by severity
            severity_groups = {'critical': [], 'high': [], 'medium': [], 'low': []}
            
            for finding in findings:
                severity = finding.get('severity', 'low').lower()
                if severity in severity_groups:
                    severity_groups[severity].append(finding)
            
            categorized[report_type] = {
                'total_findings': len(findings),
                'severity_breakdown': {k: len(v) for k, v in severity_groups.items()},
                'top_findings': findings[:5]  # Top 5 findings
            }
        
        return categorized
    
    def _perform_risk_assessment(self) -> Dict:
        """Perform comprehensive risk assessment"""
        risk_categories = {
            'security_risks': [],
            'privacy_risks': [],
            'operational_risks': [],
            'compliance_risks': []
        }
        
        for report_type, report_info in self.reports.items():
            data = report_info['data']
            findings = self._extract_findings(data)
            
            for finding in findings:
                risk_info = {
                    'source': report_type,
                    'type': finding.get('type', 'unknown'),
                    'severity': finding.get('severity', 'low'),
                    'description': finding.get('message', ''),
                    'file': finding.get('file', ''),
                    'recommendation': finding.get('recommendation', '')
                }
                
                # Categorize risks
                if report_type in ['privacy_compliance', 'gdpr']:
                    risk_categories['privacy_risks'].append(risk_info)
                elif report_type in ['soc2_compliance', 'audit_findings']:
                    risk_categories['compliance_risks'].append(risk_info)
                elif finding.get('severity') in ['critical', 'high']:
                    risk_categories['security_risks'].append(risk_info)
                else:
                    risk_categories['operational_risks'].append(risk_info)
        
        # Count risks by severity
        risk_summary = {}
        for category, risks in risk_categories.items():
            severity_counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
            for risk in risks:
                severity = risk.get('severity', 'low')
                if severity in severity_counts:
                    severity_counts[severity] += 1
            
            risk_summary[category] = {
                'total': len(risks),
                'by_severity': severity_counts,
                'top_risks': sorted(risks, key=lambda x: {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}.get(x.get('severity', 'low'), 1), reverse=True)[:3]
            }
        
        return risk_summary
    
    def _assess_compliance(self) -> Dict:
        """Assess compliance status"""
        compliance_frameworks = {
            'SOC_2': {'status': 'unknown', 'findings': [], 'score': 0},
            'GDPR': {'status': 'unknown', 'findings': [], 'score': 0},
            'PCI_DSS': {'status': 'unknown', 'findings': [], 'score': 0}
        }
        
        for report_type, report_info in self.reports.items():
            data = report_info['data']
            
            # SOC 2 compliance
            if 'soc2' in report_type.lower():
                findings = self._extract_findings(data)
                failed_controls = len([f for f in findings if f.get('severity') in ['critical', 'high']])
                
                compliance_frameworks['SOC_2'] = {
                    'status': 'fail' if failed_controls > 0 else 'pass',
                    'findings': findings,
                    'score': max(0, 100 - (failed_controls * 20))
                }
            
            # GDPR compliance
            elif 'gdpr' in report_type.lower() or 'pii' in report_type.lower():
                findings = self._extract_findings(data)
                high_risk_findings = len([f for f in findings if f.get('severity') in ['critical', 'high']])
                
                compliance_frameworks['GDPR'] = {
                    'status': 'fail' if high_risk_findings > 0 else 'warning',
                    'findings': findings,
                    'score': max(0, 100 - (high_risk_findings * 25))
                }
            
            # PCI DSS compliance (from vulnerability and security scans)
            elif report_type in ['vulnerability_scan', 'code_security', 'application_security']:
                findings = self._extract_findings(data)
                critical_findings = len([f for f in findings if f.get('severity') == 'critical'])
                
                if compliance_frameworks['PCI_DSS']['score'] == 0:
                    compliance_frameworks['PCI_DSS']['score'] = 100
                
                compliance_frameworks['PCI_DSS']['score'] -= critical_findings * 30
                compliance_frameworks['PCI_DSS']['findings'].extend(findings)
        
        # Determine overall compliance status
        overall_score = sum(f['score'] for f in compliance_frameworks.values()) / len(compliance_frameworks)
        
        if any(f['status'] == 'fail' for f in compliance_frameworks.values()):
            overall_status = 'fail'
        elif any(f['status'] == 'warning' for f in compliance_frameworks.values()):
            overall_status = 'warning'
        else:
            overall_status = 'pass'
        
        return {
            'overall_status': overall_status,
            'overall_score': overall_score,
            'frameworks': compliance_frameworks
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate consolidated recommendations"""
        recommendations = []
        
        # Get summary data
        summary = self._generate_summary()
        risk_assessment = self._perform_risk_assessment()
        
        # Critical recommendations
        if summary['findings_by_severity']['critical'] > 0:
            recommendations.append(
                f"🚨 CRITICAL: {summary['findings_by_severity']['critical']} critical findings found. "
                "Address these immediately before proceeding to production."
            )
        
        # Security recommendations
        security_risks = risk_assessment.get('security_risks', [])
        if security_risks:
            recommendations.append(
                f"🔒 Implement comprehensive security measures to address {len(security_risks)} security risks"
            )
        
        # Privacy recommendations
        privacy_risks = risk_assessment.get('privacy_risks', [])
        if privacy_risks:
            recommendations.append(
                f"🔐 Strengthen data protection measures to address {len(privacy_risks)} privacy risks"
            )
        
        # Compliance recommendations
        compliance = self._assess_compliance()
        failed_frameworks = [name for name, framework in compliance['frameworks'].items() 
                           if framework['status'] == 'fail']
        if failed_frameworks:
            recommendations.append(
                f"📋 Address compliance failures for: {', '.join(failed_frameworks)}"
            )
        
        # Tool-specific recommendations
        tool_recommendations = {
            'vulnerability_scan': 'Regularly update dependencies and patch vulnerabilities',
            'code_security': 'Implement secure coding practices and code reviews',
            'application_security': 'Add input validation and output encoding',
            'container_security': 'Use minimal base images and non-root users',
            'infrastructure_security': 'Implement IaC security scanning',
            'secret_scanning': 'Use secret management and rotation policies'
        }
        
        for report_type in self.reports.keys():
            if report_type in tool_recommendations:
                recommendations.append(f"🔧 {tool_recommendations[report_type]}")
        
        # General recommendations
        recommendations.extend([
            "📊 Implement continuous security monitoring and alerting",
            "🔄 Establish regular security assessment schedules",
            "👥 Provide security awareness training for development team",
            "🎯 Create security incident response procedures",
            "📝 Document all security controls and procedures"
        ])
        
        return recommendations
    
    def _get_detailed_findings(self) -> Dict:
        """Get detailed findings from all reports"""
        detailed = {}
        
        for report_type, report_info in self.reports.items():
            detailed[report_type] = {
                'filename': report_info['filename'],
                'summary': report_info['data'].get('summary', {}),
                'findings': self._extract_findings(report_info['data'])[:10]  # Limit to top 10
            }
        
        return detailed

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Consolidate security reports')
    parser.add_argument('input_dir', help='Directory containing security reports')
    parser.add_argument('--output', '-o', help='Output file (JSON format)')
    parser.add_argument('--summary-only', '-s', action='store_true', help='Show summary only')
    
    args = parser.parse_args()
    
    consolidator = SecurityReportConsolidator(args.input_dir)
    reports = consolidator.load_reports()
    
    if not reports:
        print("No valid security reports found")
        sys.exit(1)
    
    consolidated_report = consolidator.consolidate_reports()
    
    if args.summary_only:
        summary = {
            'summary': consolidated_report['consolidated_security_report']['summary'],
            'risk_assessment': consolidated_report['consolidated_security_report']['risk_assessment'],
            'compliance_status': consolidated_report['consolidated_security_report']['compliance_status'],
            'top_recommendations': consolidated_report['consolidated_security_report']['recommendations'][:10]
        }
        print(json.dumps(summary, indent=2))
    else:
        print(json.dumps(consolidated_report, indent=2))
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(consolidated_report, f, indent=2)
    
    # Exit based on overall status
    summary = consolidated_report['consolidated_security_report']['summary']
    if summary['overall_status'] in ['critical', 'high']:
        sys.exit(1)

if __name__ == "__main__":
    main()