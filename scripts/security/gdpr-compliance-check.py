#!/usr/bin/env python3
"""
GDPR Compliance Checker
Scans code for GDPR compliance violations and privacy concerns.
"""

import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

class GDPRComplianceChecker:
    def __init__(self):
        self.violations = []
        self.warnings = []
        
        # GDPR compliance patterns
        self.gdpr_patterns = {
            'personal_data': [
                r'\b(email|phone|address|name|ssn|passport|id)\b',
                r'\b(first_name|last_name|full_name)\b',
                r'\b(phone_number|mobile|telephone)\b',
                r'\b(street_address|postal_code|zip_code)\b',
                r'\b(date_of_birth|birth_date)\b'
            ],
            'sensitive_data': [
                r'\b(credit_card|creditcard|cc_number|cvv)\b',
                r'\b(medical|health|diagnosis|treatment)\b',
                r'\b(biometric|fingerprint|retina)\b',
                r'\b(racial|ethnic|religious|political)\b',
                r'\b(sexual_orientation|gender_identity)\b'
            ],
            'tracking': [
                r'\b(cookie|tracking|analytics|pixel)\b',
                r'\b(fingerprint|device_id|user_agent)\b',
                r'\b(ip_address|geo_location|gps)\b'
            ],
            'data_processing': [
                r'\b(process|transfer|share|sell)\s+data\b',
                r'\b(data\s+processing|data\s+storage)\b',
                r'\b(data\s+retention|data\s+deletion)\b'
            ]
        }
        
        # Files to exclude
        self.exclude_patterns = [
            r'\.git/',
            r'__pycache__/',
            r'venv/',
            r'node_modules/',
            r'\.pyc$',
            r'\.log$',
            r'tests/',
            r'\.md$'
        ]
    
    def should_exclude_file(self, file_path: str) -> bool:
        """Check if file should be excluded from scan"""
        for pattern in self.exclude_patterns:
            if re.search(pattern, file_path):
                return True
        return False
    
    def scan_file(self, file_path: str) -> Dict:
        """Scan a single file for GDPR compliance issues"""
        violations = []
        warnings = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
        except (UnicodeDecodeError, IOError):
            return {'violations': [], 'warnings': [], 'line_count': 0}
        
        for line_num, line in enumerate(lines, 1):
            # Check for personal data patterns
            for category, patterns in self.gdpr_patterns.items():
                for pattern in patterns:
                    matches = re.finditer(pattern, line, re.IGNORECASE)
                    for match in matches:
                        issue = {
                            'line': line_num,
                            'category': category,
                            'pattern': pattern,
                            'text': line.strip(),
                            'match': match.group(),
                            'file': file_path
                        }
                        
                        if category in ['sensitive_data', 'data_processing']:
                            violations.append(issue)
                        else:
                            warnings.append(issue)
        
        return {
            'violations': violations,
            'warnings': warnings,
            'line_count': len(lines)
        }
    
    def scan_directory(self, directory: str) -> Dict:
        """Scan directory recursively"""
        total_files = 0
        total_violations = 0
        total_warnings = 0
        file_reports = []
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                
                if self.should_exclude_file(file_path):
                    continue
                
                file_report = self.scan_file(file_path)
                if file_report['violations'] or file_report['warnings']:
                    file_report['file'] = file_path
                    file_reports.append(file_report)
                
                total_files += 1
                total_violations += len(file_report['violations'])
                total_warnings += len(file_report['warnings'])
        
        return {
            'total_files': total_files,
            'total_violations': total_violations,
            'total_warnings': total_warnings,
            'files_with_issues': len(file_reports),
            'file_reports': file_reports
        }
    
    def generate_recommendations(self, scan_result: Dict) -> List[str]:
        """Generate GDPR compliance recommendations"""
        recommendations = []
        
        if scan_result['total_violations'] > 0:
            recommendations.extend([
                "🔒 Implement data encryption for sensitive personal information",
                "📋 Create a data processing inventory and records",
                "🎯 Add consent management mechanisms for data collection",
                "🔧 Implement data anonymization and pseudonymization techniques",
                "⏰ Set up data retention policies and automatic deletion",
                "📊 Create privacy impact assessments for high-risk processing"
            ])
        
        if scan_result['total_warnings'] > 0:
            recommendations.extend([
                "📝 Add clear privacy policy documentation",
                "🏷️ Implement proper data classification labels",
                "🔍 Add data access logging and audit trails",
                "🛡️ Review data sharing agreements with third parties"
            ])
        
        return recommendations

def main():
    if len(sys.argv) != 2:
        print("Usage: python gdpr-compliance-check.py <directory>")
        sys.exit(1)
    
    directory = sys.argv[1]
    if not os.path.exists(directory):
        print(f"Error: Directory '{directory}' not found")
        sys.exit(1)
    
    checker = GDPRComplianceChecker()
    scan_result = checker.scan_directory(directory)
    recommendations = checker.generate_recommendations(scan_result)
    
    # Generate compliance report
    report = {
        'scan_type': 'GDPR Compliance',
        'timestamp': Path().cwd(),
        'summary': {
            'total_files_scanned': scan_result['total_files'],
            'files_with_issues': scan_result['files_with_issues'],
            'total_violations': scan_result['total_violations'],
            'total_warnings': scan_result['total_warnings'],
            'compliance_score': max(0, 100 - (scan_result['total_violations'] * 5))
        },
        'violations_by_category': {},
        'recommendations': recommendations,
        'detailed_findings': scan_result['file_reports']
    }
    
    # Categorize violations
    for file_report in scan_result['file_reports']:
        for violation in file_report['violations']:
            category = violation['category']
            if category not in report['violations_by_category']:
                report['violations_by_category'][category] = []
            report['violations_by_category'][category].append({
                'file': file_report['file'],
                'line': violation['line'],
                'text': violation['text'][:100] + '...' if len(violation['text']) > 100 else violation['text']
            })
    
    # Output report
    print(json.dumps(report, indent=2))
    
    # Exit code based on violations
    if scan_result['total_violations'] > 0:
        sys.exit(1)

if __name__ == "__main__":
    main()