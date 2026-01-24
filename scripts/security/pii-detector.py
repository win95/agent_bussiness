#!/usr/bin/env python3
"""
PII/PHI Data Detector
Scans code for Personally Identifiable Information (PII) and Protected Health Information (PHI).
"""

import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from presidio_analyzer import AnalyzerEngine, PatternRecognizer
from presidio_anonymizer import AnonymizerEngine

class PIIDetector:
    def __init__(self):
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()
        self.findings = []
        
        # Custom recognizers for specific patterns
        self.custom_patterns = {
            'HOTEL_BILLING_INFO': [
                r'\b(\d{4}[-\s]?){3}\d{4}\b',  # Credit card pattern
                r'\b\d{3}-\d{2}-\d{4}\b',     # SSN pattern
            ],
            'HOTEL_GUEST_INFO': [
                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
                r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',                       # Phone
                r'\b\d{1,5}\s+\w+\s+(st|street|ave|avenue|rd|road)\b', # Address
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
            r'\.md$',
            r'\.json$'  # Exclude config files with patterns
        ]
    
    def should_exclude_file(self, file_path: str) -> bool:
        """Check if file should be excluded from scan"""
        for pattern in self.exclude_patterns:
            if re.search(pattern, file_path):
                return True
        return False
    
    def scan_text_content(self, text: str, file_path: str) -> List[Dict]:
        """Scan text content for PII/PHI using Presidio"""
        findings = []
        
        try:
            # Analyze with Presidio
            results = self.analyzer.analyze(
                text=text,
                language='en',
                entities=[
                    'PERSON', 'EMAIL_ADDRESS', 'PHONE_NUMBER', 'IBAN_CODE',
                    'CREDIT_CARD', 'IP_ADDRESS', 'NRP', 'LOCATION', 'DATE_TIME',
                    'URL', 'US_SSN', 'US_DRIVER_LICENSE', 'US_PASSPORT',
                    'UK_NHS', 'MEDICAL_LICENSE', 'GPE'  # Geopolitical Entity
                ]
            )
            
            for result in results:
                finding = {
                    'file': file_path,
                    'start': result.start,
                    'end': result.end,
                    'type': result.entity_type,
                    'confidence': result.score,
                    'text': text[result.start:result.end],
                    'context': text[max(0, result.start-50):result.end+50]
                }
                findings.append(finding)
                
        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")
        
        return findings
    
    def scan_custom_patterns(self, text: str, file_path: str) -> List[Dict]:
        """Scan for custom hotel-specific PII patterns"""
        findings = []
        lines = text.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for pattern_name, patterns in self.custom_patterns.items():
                for pattern in patterns:
                    matches = re.finditer(pattern, line, re.IGNORECASE)
                    for match in matches:
                        finding = {
                            'file': file_path,
                            'line': line_num,
                            'type': pattern_name,
                            'confidence': 0.8,
                            'text': match.group(),
                            'context': line.strip(),
                            'pattern': pattern
                        }
                        findings.append(finding)
        
        return findings
    
    def scan_file(self, file_path: str) -> List[Dict]:
        """Scan a single file for PII/PHI"""
        file_findings = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except (UnicodeDecodeError, IOError):
            return []
        
        # Skip files that are too large
        if len(content) > 1000000:  # 1MB limit
            return [{
                'file': file_path,
                'type': 'FILE_TOO_LARGE',
                'warning': f'File too large to scan ({len(content)} bytes)'
            }]
        
        # Scan with Presidio
        presidio_findings = self.scan_text_content(content, file_path)
        file_findings.extend(presidio_findings)
        
        # Scan custom patterns
        custom_findings = self.scan_custom_patterns(content, file_path)
        file_findings.extend(custom_findings)
        
        return file_findings
    
    def scan_directory(self, directory: str) -> Dict:
        """Scan directory recursively"""
        all_findings = []
        total_files = 0
        files_with_pii = 0
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                
                if self.should_exclude_file(file_path):
                    continue
                
                total_files += 1
                file_findings = self.scan_file(file_path)
                
                if file_findings:
                    files_with_pii += 1
                    all_findings.extend(file_findings)
        
        return {
            'total_files': total_files,
            'files_with_pii': files_with_pii,
            'total_findings': len(all_findings),
            'findings': all_findings
        }
    
    def generate_pii_report(self, scan_result: Dict) -> Dict:
        """Generate comprehensive PII report"""
        # Categorize findings by type
        findings_by_type = {}
        high_risk_findings = []
        medium_risk_findings = []
        low_risk_findings = []
        
        for finding in scan_result['findings']:
            pii_type = finding['type']
            
            if pii_type not in findings_by_type:
                findings_by_type[pii_type] = []
            findings_by_type[pii_type].append(finding)
            
            # Risk assessment
            if pii_type in ['CREDIT_CARD', 'US_SSN', 'MEDICAL_LICENSE']:
                high_risk_findings.append(finding)
            elif pii_type in ['EMAIL_ADDRESS', 'PHONE_NUMBER', 'PERSON']:
                medium_risk_findings.append(finding)
            else:
                low_risk_findings.append(finding)
        
        return {
            'scan_summary': {
                'total_files_scanned': scan_result['total_files'],
                'files_with_pii': scan_result['files_with_pii'],
                'total_findings': scan_result['total_findings'],
                'high_risk_count': len(high_risk_findings),
                'medium_risk_count': len(medium_risk_findings),
                'low_risk_count': len(low_risk_findings),
                'pii_types_found': list(findings_by_type.keys())
            },
            'risk_assessment': {
                'high_risk': high_risk_findings[:10],  # Limit output
                'medium_risk': medium_risk_findings[:10],
                'low_risk': low_risk_findings[:10]
            },
            'findings_by_type': findings_by_type,
            'recommendations': self.generate_recommendations(high_risk_findings, medium_risk_findings)
        }
    
    def generate_recommendations(self, high_risk: List, medium_risk: List) -> List[str]:
        """Generate PII protection recommendations"""
        recommendations = []
        
        if high_risk:
            recommendations.extend([
                "🚨 IMMEDIATE ACTION REQUIRED: High-risk PII detected in source code",
                "🔒 Remove or encrypt sensitive data (credit cards, SSN, medical info)",
                "🏥 Review and implement HIPAA compliance procedures",
                "💳 Implement tokenization for payment information",
                "🔐 Use secure key management for encryption keys"
            ])
        
        if medium_risk:
            recommendations.extend([
                "⚠️ Implement data masking for email addresses and phone numbers",
                "🎯 Add access controls for guest information",
                "📝 Create data retention policies for customer data",
                "🔍 Audit data access logs regularly"
            ])
        
        if len(high_risk) == 0 and len(medium_risk) == 0:
            recommendations.extend([
                "✅ No immediate PII risks detected",
                "📋 Still recommended to implement regular PII scanning",
                "🔒 Consider data classification labeling",
                "📊 Set up ongoing PII monitoring in CI/CD pipeline"
            ])
        
        return recommendations

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Scan for PII/PHI in source code')
    parser.add_argument('command', choices=['scan', 'analyze'], help='Command to run')
    parser.add_argument('path', help='File or directory to scan')
    parser.add_argument('--output', '-o', help='Output file (JSON format)')
    
    args = parser.parse_args()
    
    detector = PIIDetector()
    
    if args.command == 'scan':
        if not os.path.exists(args.path):
            print(f"Error: Path '{args.path}' not found")
            sys.exit(1)
        
        if os.path.isfile(args.path):
            findings = detector.scan_file(args.path)
            scan_result = {'findings': findings}
        else:
            scan_result = detector.scan_directory(args.path)
        
        report = detector.generate_pii_report(scan_result)
        
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(report, f, indent=2)
        else:
            print(json.dumps(report, indent=2))
        
        # Exit with error code if high-risk findings exist
        if report['scan_summary']['high_risk_count'] > 0:
            sys.exit(1)

if __name__ == "__main__":
    main()