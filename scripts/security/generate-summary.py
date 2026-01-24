#!/usr/bin/env python3
"""
Generate Security Summary
Generates a markdown summary from security reports.
"""

import json
import os
import sys
from typing import Dict, List

class SecuritySummaryGenerator:
    def __init__(self, reports_directory: str):
        self.reports_directory = reports_directory
        self.summary_data = {}
    
    def load_reports(self) -> Dict:
        """Load all security reports"""
        reports = {}
        
        for filename in os.listdir(self.reports_directory):
            if filename.endswith('.json'):
                filepath = os.path.join(self.reports_directory, filename)
                try:
                    with open(filepath, 'r') as f:
                        reports[filename] = json.load(f)
                except Exception as e:
                    print(f"Error loading {filename}: {e}")
        
        return reports
    
    def generate_markdown_summary(self, reports: Dict) -> str:
        """Generate markdown summary from reports"""
        markdown = []
        
        # Header
        markdown.append("# 🛡️ Security Scan Summary Report\n")
        markdown.append(f"**Generated:** {self._get_timestamp()}\n")
        
        # Overall Summary
        markdown.append("## 📊 Overall Summary\n")
        overall_summary = self._extract_overall_summary(reports)
        markdown.append(f"- **Security Score:** {overall_summary.get('score', 'N/A')}/100")
        markdown.append(f"- **Total Findings:** {overall_summary.get('total_findings', 0)}")
        markdown.append(f"- **Critical Issues:** {overall_summary.get('critical', 0)}")
        markdown.append(f"- **High Issues:** {overall_summary.get('high', 0)}")
        markdown.append(f"- **Medium Issues:** {overall_summary.get('medium', 0)}")
        markdown.append(f"- **Low Issues:** {overall_summary.get('low', 0)}")
        markdown.append("")
        
        # Status Badge
        status = self._get_status_badge(overall_summary.get('score', 0))
        markdown.append(f"**Overall Status:** {status}\n")
        
        # Findings by Category
        markdown.append("## 📋 Findings by Category\n")
        categories = self._categorize_findings(reports)
        
        for category, findings in categories.items():
            icon = self._get_category_icon(category)
            markdown.append(f"### {icon} {category.title().replace('_', ' ')}\n")
            
            if findings:
                for finding in findings[:5]:  # Top 5 findings
                    severity_emoji = self._get_severity_emoji(finding.get('severity', 'low'))
                    markdown.append(f"- {severity_emoji} **{finding.get('type', 'Unknown')}**")
                    markdown.append(f"  - *File:* `{finding.get('file', 'N/A')}`")
                    markdown.append(f"  - *Description:* {finding.get('message', finding.get('description', 'No description'))}")
                    markdown.append("")
            else:
                markdown.append("✅ No issues found\n")
        
        # Security Recommendations
        markdown.append("## 🎯 Security Recommendations\n")
        recommendations = self._generate_recommendations(reports)
        
        for i, rec in enumerate(recommendations, 1):
            markdown.append(f"{i}. {rec}")
        
        markdown.append("")
        
        # Compliance Status
        markdown.append("## 📈 Compliance Status\n")
        compliance = self._assess_compliance(reports)
        
        for framework, status in compliance.items():
            status_emoji = "✅" if status == 'pass' else "⚠️" if status == 'warning' else "❌"
            markdown.append(f"- {status_emoji} **{framework}:** {status.title()}")
        
        markdown.append("")
        
        # Risk Assessment
        markdown.append("## 🔍 Risk Assessment\n")
        risk_assessment = self._perform_risk_assessment(reports)
        
        for risk_type, risks in risk_assessment.items():
            if risks:
                markdown.append(f"### {risk_type.title().replace('_', ' ')}\n")
                for risk in risks[:3]:  # Top 3 risks
                    severity_emoji = self._get_severity_emoji(risk.get('severity', 'low'))
                    markdown.append(f"- {severity_emoji} {risk.get('description', 'Unknown risk')}")
                markdown.append("")
        
        # Next Steps
        markdown.append("## 🚀 Next Steps\n")
        markdown.append("1. **Immediate Actions:** Address all critical and high-severity findings")
        markdown.append("2. **Security Hardening:** Implement recommended security controls")
        markdown.append("3. **Ongoing Monitoring:** Set up continuous security scanning")
        markdown.append("4. **Documentation:** Update security policies and procedures")
        markdown.append("5. **Training:** Conduct security awareness training for team")
        markdown.append("")
        
        return "\n".join(markdown)
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
    
    def _extract_overall_summary(self, reports: Dict) -> Dict:
        """Extract overall summary from reports"""
        total_findings = 0
        critical = 0
        high = 0
        medium = 0
        low = 0
        
        security_scores = []
        
        for report_name, report_data in reports.items():
            # Extract findings from different report formats
            findings = []
            
            if 'consolidated_security_report' in report_data:
                consolidated = report_data['consolidated_security_report']
                summary = consolidated.get('summary', {})
                findings.extend(summary.get('findings_by_severity', {}).values())
                
                # Get security score
                if 'security_score' in summary:
                    security_scores.append(summary['security_score'])
            elif 'findings' in report_data:
                findings = report_data['findings']
            elif 'security_score' in report_data:
                security_scores.append(report_data['security_score'])
            
            # Count severities
            for finding in findings:
                if isinstance(finding, int):
                    # If it's just a count, we need to figure out severity
                    continue
                elif isinstance(finding, dict):
                    severity = finding.get('severity', 'low').lower()
                    if severity == 'critical':
                        critical += 1
                    elif severity == 'high':
                        high += 1
                    elif severity == 'medium':
                        medium += 1
                    else:
                        low += 1
                        total_findings += 1
        
        # Calculate average security score
        avg_score = sum(security_scores) / len(security_scores) if security_scores else 0
        
        return {
            'score': int(avg_score),
            'total_findings': critical + high + medium + low,
            'critical': critical,
            'high': high,
            'medium': medium,
            'low': low
        }
    
    def _categorize_findings(self, reports: Dict) -> Dict[str, List[Dict]]:
        """Categorize findings by type"""
        categories = {
            'code_security': [],
            'dependency_vulnerabilities': [],
            'container_security': [],
            'infrastructure_security': [],
            'application_security': [],
            'secret_scanning': [],
            'compliance_issues': []
        }
        
        for report_name, report_data in reports.items():
            findings = []
            
            # Extract findings based on report structure
            if 'consolidated_security_report' in report_data:
                consolidated = report_data['consolidated_security_report']
                findings_by_category = consolidated.get('findings_by_category', {})
                
                for category, data in findings_by_category.items():
                    if 'top_findings' in data:
                        findings.extend(data['top_findings'])
            elif 'findings' in report_data:
                findings = report_data['findings']
            
            # Categorize based on filename and content
            if 'code' in report_name.lower() or 'bandit' in report_name.lower():
                categories['code_security'].extend(findings)
            elif 'dependency' in report_name.lower() or 'safety' in report_name.lower():
                categories['dependency_vulnerabilities'].extend(findings)
            elif 'docker' in report_name.lower() or 'container' in report_name.lower():
                categories['container_security'].extend(findings)
            elif 'iac' in report_name.lower() or 'checkov' in report_name.lower():
                categories['infrastructure_security'].extend(findings)
            elif 'zap' in report_name.lower() or 'owasp' in report_name.lower():
                categories['application_security'].extend(findings)
            elif 'gitleaks' in report_name.lower() or 'secret' in report_name.lower():
                categories['secret_scanning'].extend(findings)
            elif 'compliance' in report_name.lower() or 'soc2' in report_name.lower():
                categories['compliance_issues'].extend(findings)
        
        return categories
    
    def _generate_recommendations(self, reports: Dict) -> List[str]:
        """Generate recommendations from reports"""
        recommendations = []
        
        for report_name, report_data in reports.items():
            if 'consolidated_security_report' in report_data:
                consolidated = report_data['consolidated_security_report']
                recommendations.extend(consolidated.get('recommendations', []))
            elif 'recommendations' in report_data:
                recommendations.extend(report_data['recommendations'])
        
        # Remove duplicates and limit
        unique_recommendations = []
        seen = set()
        
        for rec in recommendations:
            if rec not in seen:
                unique_recommendations.append(rec)
                seen.add(rec)
        
        return unique_recommendations[:15]  # Top 15 recommendations
    
    def _assess_compliance(self, reports: Dict) -> Dict:
        """Assess compliance status"""
        compliance = {
            'SOC_2': 'unknown',
            'GDPR': 'unknown',
            'PCI_DSS': 'unknown',
            'General_Security': 'unknown'
        }
        
        for report_name, report_data in reports.items():
            if 'consolidated_security_report' in report_data:
                consolidated = report_data['consolidated_security_report']
                compliance_status = consolidated.get('compliance_status', {})
                frameworks = compliance_status.get('frameworks', {})
                
                for framework, framework_data in frameworks.items():
                    if framework.upper() in compliance:
                        compliance[framework.upper()] = framework_data.get('status', 'unknown')
        
        # Assess general security based on findings
        overall_summary = self._extract_overall_summary(reports)
        if overall_summary['critical'] == 0 and overall_summary['high'] == 0:
            compliance['General_Security'] = 'pass'
        elif overall_summary['critical'] > 0:
            compliance['General_Security'] = 'fail'
        else:
            compliance['General_Security'] = 'warning'
        
        return compliance
    
    def _perform_risk_assessment(self, reports: Dict) -> Dict:
        """Perform risk assessment"""
        risks = {
            'security_risks': [],
            'privacy_risks': [],
            'operational_risks': [],
            'compliance_risks': []
        }
        
        for report_name, report_data in reports.items():
            findings = []
            
            if 'consolidated_security_report' in report_data:
                consolidated = report_data['consolidated_security_report']
                risk_assessment = consolidated.get('risk_assessment', {})
                
                for category, category_data in risk_assessment.items():
                    if 'top_risks' in category_data:
                        risks[category] = category_data['top_risks']
        
        return risks
    
    def _get_status_badge(self, score: int) -> str:
        """Get status badge based on security score"""
        if score >= 90:
            return "🟢 **Excellent**"
        elif score >= 80:
            return "🟡 **Good**"
        elif score >= 70:
            return "🟠 **Fair**"
        else:
            return "🔴 **Poor**"
    
    def _get_category_icon(self, category: str) -> str:
        """Get icon for category"""
        icons = {
            'code_security': '💻',
            'dependency_vulnerabilities': '📦',
            'container_security': '🐳',
            'infrastructure_security': '🏗️',
            'application_security': '🌐',
            'secret_scanning': '🔐',
            'compliance_issues': '📋'
        }
        return icons.get(category, '📊')
    
    def _get_severity_emoji(self, severity: str) -> str:
        """Get emoji for severity"""
        emojis = {
            'critical': '🚨',
            'high': '⚠️',
            'medium': '⚡',
            'low': 'ℹ️'
        }
        return emojis.get(severity.lower(), 'ℹ️')

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate security summary')
    parser.add_argument('reports_dir', help='Directory containing security reports')
    parser.add_argument('--output', '-o', help='Output markdown file')
    parser.add_argument('--print', '-p', action='store_true', help='Print to console')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.reports_dir):
        print(f"Error: Directory {args.reports_dir} not found")
        sys.exit(1)
    
    generator = SecuritySummaryGenerator(args.reports_dir)
    reports = generator.load_reports()
    
    if not reports:
        print("No security reports found")
        sys.exit(1)
    
    markdown_summary = generator.generate_markdown_summary(reports)
    
    if args.output:
        with open(args.output, 'w') as f:
            f.write(markdown_summary)
        print(f"Security summary saved to {args.output}")
    
    if args.print or not args.output:
        print(markdown_summary)

if __name__ == "__main__":
    main()