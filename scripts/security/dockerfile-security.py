#!/usr/bin/env python3
"""
Dockerfile Security Analyzer
Analyzes Dockerfile for security best practices and vulnerabilities.
"""

import json
import os
import re
import sys
from typing import Dict, List, Tuple

class DockerfileSecurityAnalyzer:
    def __init__(self):
        self.security_checks = {
            'base_image': self._check_base_image,
            'root_user': self._check_root_user,
            'secrets': self._check_secrets,
            'updates': self._check_updates,
            'minimal_layers': self._check_minimal_layers,
            'labels': self._check_labels,
            'healthcheck': self._check_healthcheck,
            'file_permissions': self._check_file_permissions,
            'network_security': self._check_network_security,
            'package_installation': self._check_package_installation
        }
        
        self.findings = []
    
    def analyze_dockerfile(self, dockerfile_path: str) -> Dict:
        """Analyze a single Dockerfile for security issues"""
        if not os.path.exists(dockerfile_path):
            return {
                'file': dockerfile_path,
                'status': 'error',
                'message': 'Dockerfile not found',
                'findings': []
            }
        
        with open(dockerfile_path, 'r') as f:
            content = f.read()
        
        self.findings = []
        
        # Run all security checks
        for check_name, check_func in self.security_checks.items():
            try:
                check_result = check_func(content)
                if check_result:
                    self.findings.extend(check_result)
            except Exception as e:
                self.findings.append({
                    'type': 'error',
                    'severity': 'medium',
                    'line': 0,
                    'description': f'Error in {check_name} check: {str(e)}',
                    'recommendation': 'Review Dockerfile structure'
                })
        
        return {
            'file': dockerfile_path,
            'status': 'completed',
            'total_findings': len(self.findings),
            'findings': self.findings,
            'security_score': self._calculate_security_score()
        }
    
    def _check_base_image(self, content: str) -> List[Dict]:
        """Check base image security"""
        findings = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            if line.strip().startswith('FROM'):
                # Check for specific image versions
                if ':latest' in line.lower():
                    findings.append({
                        'type': 'base_image_latest',
                        'severity': 'high',
                        'line': line_num,
                        'description': 'Using latest tag for base image',
                        'content': line.strip(),
                        'recommendation': 'Use specific version tags (e.g., python:3.12.0 instead of python:latest)'
                    })
                
                # Check for trusted registries
                trusted_registries = ['docker.io', 'library', 'python', 'ubuntu', 'alpine']
                if not any(registry in line.lower() for registry in trusted_registries):
                    findings.append({
                        'type': 'untrusted_registry',
                        'severity': 'medium',
                        'line': line_num,
                        'description': 'Potentially untrusted registry',
                        'content': line.strip(),
                        'recommendation': 'Use trusted registries like Docker Hub, Amazon ECR, or Google GCR'
                    })
                
                # Check for minimal base images
                minimal_images = ['alpine', 'slim', 'distroless']
                if not any(minimal in line.lower() for minimal in minimal_images):
                    findings.append({
                        'type': 'large_base_image',
                        'severity': 'low',
                        'line': line_num,
                        'description': 'Consider using minimal base images',
                        'content': line.strip(),
                        'recommendation': 'Use alpine, slim, or distroless images to reduce attack surface'
                    })
        
        return findings
    
    def _check_root_user(self, content: str) -> List[Dict]:
        """Check for root user usage"""
        findings = []
        lines = content.split('\n')
        
        has_user_switch = False
        user_line = None
        
        for line_num, line in enumerate(lines, 1):
            if line.strip().startswith('USER'):
                has_user_switch = True
                user_line = line.strip()
                
                if 'root' in line.lower() or '0' in line:
                    findings.append({
                        'type': 'root_user_explicit',
                        'severity': 'high',
                        'line': line_num,
                        'description': 'Explicitly running as root user',
                        'content': line.strip(),
                        'recommendation': 'Create and use a non-root user for better security'
                    })
        
        if not has_user_switch:
            findings.append({
                'type': 'no_user_switch',
                'severity': 'high',
                'line': 0,
                'description': 'No user switch from root detected',
                'content': 'No USER instruction found',
                'recommendation': 'Add USER instruction to switch to non-root user'
            })
        
        return findings
    
    def _check_secrets(self, content: str) -> List[Dict]:
        """Check for potential secrets in Dockerfile"""
        findings = []
        lines = content.split('\n')
        
        secret_patterns = [
            r'password\s*=\s*',
            r'secret\s*=\s*',
            r'key\s*=\s*',
            r'token\s*=\s*',
            r'api_key\s*=\s*',
            r'auth_token\s*=',
            r'private_key\s*=',
            r'aws_secret_key\s*=',
            r'github_token\s*=',
            r'database_password\s*='
        ]
        
        for line_num, line in enumerate(lines, 1):
            line_lower = line.lower()
            for pattern in secret_patterns:
                if re.search(pattern, line_lower):
                    findings.append({
                        'type': 'potential_secret',
                        'severity': 'critical',
                        'line': line_num,
                        'description': 'Potential secret or credential detected',
                        'content': line.strip(),
                        'recommendation': 'Use environment variables or secrets management instead'
                    })
        
        # Check for copying secrets files
        if re.search(r'COPY.*\.(env|key|pem|crt|secret)', content):
            findings.append({
                'type': 'copying_secret_file',
                'severity': 'high',
                'line': 0,
                'description': 'Copying potentially secret files',
                'content': 'COPY instruction with sensitive files',
                'recommendation': 'Avoid copying secret files or use multi-stage builds'
            })
        
        return findings
    
    def _check_updates(self, content: str) -> List[Dict]:
        """Check for system updates"""
        findings = []
        lines = content.split('\n')
        
        # Check for package updates
        update_patterns = [
            r'apt-get\s+update',
            r'apk\s+update',
            r'yum\s+update',
            r'dnf\s+update',
            r'pip\s+install.*--upgrade'
        ]
        
        has_updates = False
        for line_num, line in enumerate(lines, 1):
            line_lower = line.lower()
            for pattern in update_patterns:
                if re.search(pattern, line_lower):
                    has_updates = True
                    break
        
        # Check for package cleanup
        cleanup_patterns = [
            r'apt-get\s+clean',
            r'apk\s+.*--no-cache',
            r'rm\s+-rf\s+/var/lib/apt/lists/*',
            r'yum\s+clean\s+all'
        ]
        
        has_cleanup = False
        for line_num, line in enumerate(lines, 1):
            line_lower = line.lower()
            for pattern in cleanup_patterns:
                if re.search(pattern, line_lower):
                    has_cleanup = True
                    break
        
        if not has_cleanup and has_updates:
            findings.append({
                'type': 'no_package_cleanup',
                'severity': 'medium',
                'line': 0,
                'description': 'Package cache not cleaned up',
                'content': 'Missing package cleanup instructions',
                'recommendation': 'Clean up package cache to reduce image size and security footprint'
            })
        
        return findings
    
    def _check_minimal_layers(self, content: str) -> List[Dict]:
        """Check for Docker layer optimization"""
        findings = []
        lines = content.split('\n')
        
        # Count RUN instructions
        run_instructions = [line_num for line_num, line in enumerate(lines, 1) 
                           if line.strip().startswith('RUN')]
        
        if len(run_instructions) > 5:
            findings.append({
                'type': 'too_many_layers',
                'severity': 'low',
                'line': 0,
                'description': f'Many RUN instructions ({len(run_instructions)}) found',
                'content': f'RUN instructions at lines: {run_instructions}',
                'recommendation': 'Combine RUN instructions to reduce layers'
            })
        
        # Check for single-purpose layers
        for line_num, line in enumerate(lines, 1):
            if line.strip().startswith('RUN'):
                # Check if RUN does multiple things
                run_content = line.strip()
                if '&&' in run_content:
                    # Count commands
                    commands = len([cmd.strip() for cmd in run_content.split('&&') if cmd.strip()])
                    if commands > 3:
                        findings.append({
                            'type': 'complex_run_instruction',
                            'severity': 'low',
                            'line': line_num,
                            'description': f'Complex RUN instruction with {commands} commands',
                            'content': line.strip(),
                            'recommendation': 'Consider splitting into multiple RUN instructions or stages'
                        })
        
        return findings
    
    def _check_labels(self, content: str) -> List[Dict]:
        """Check for security labels"""
        findings = []
        lines = content.split('\n')
        
        # Check for maintainer label
        has_maintainer = any('maintainer' in line.lower() for line in lines if line.strip().startswith('LABEL'))
        
        # Check for security labels
        security_labels = [
            'maintainer',
            'version',
            'description',
            'vendor',
            'license'
        ]
        
        found_labels = []
        for line_num, line in enumerate(lines, 1):
            if line.strip().startswith('LABEL'):
                label_content = line.lower()
                for label in security_labels:
                    if label in label_content:
                        found_labels.append(label)
        
        missing_labels = set(security_labels) - set(found_labels)
        if missing_labels and not has_maintainer:
            findings.append({
                'type': 'missing_security_labels',
                'severity': 'low',
                'line': 0,
                'description': f'Missing security labels: {", ".join(missing_labels)}',
                'content': 'LABEL instructions',
                'recommendation': 'Add security labels for better image identification and traceability'
            })
        
        return findings
    
    def _check_healthcheck(self, content: str) -> List[Dict]:
        """Check for health check configuration"""
        findings = []
        
        has_healthcheck = 'HEALTHCHECK' in content.upper()
        
        if not has_healthcheck:
            findings.append({
                'type': 'no_healthcheck',
                'severity': 'medium',
                'line': 0,
                'description': 'No HEALTHCHECK instruction found',
                'content': 'Missing health monitoring',
                'recommendation': 'Add HEALTHCHECK instruction for better container monitoring'
            })
        
        return findings
    
    def _check_file_permissions(self, content: str) -> List[Dict]:
        """Check for file permission issues"""
        findings = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            if line.strip().startswith('RUN'):
                # Check for chmod with insecure permissions
                if re.search(r'chmod\s+777', line):
                    findings.append({
                        'type': 'insecure_file_permissions',
                        'severity': 'high',
                        'line': line_num,
                        'description': 'Setting world-writable file permissions (777)',
                        'content': line.strip(),
                        'recommendation': 'Use more restrictive permissions (e.g., 755, 644)'
                    })
                
                # Check for chmod with world-readable sensitive files
                if re.search(r'chmod.*\s+(666|644).*\.(key|pem|crt|secret)', line):
                    findings.append({
                        'type': 'world_readable_secrets',
                        'severity': 'critical',
                        'line': line_num,
                        'description': 'Making secret files world-readable',
                        'content': line.strip(),
                        'recommendation': 'Use restrictive permissions for secret files (e.g., 600)'
                    })
        
        return findings
    
    def _check_network_security(self, content: str) -> List[Dict]:
        """Check for network security issues"""
        findings = []
        
        # Check for exposing unnecessary ports
        expose_lines = [line for line in content.split('\n') if line.strip().startswith('EXPOSE')]
        
        for line_num, line in enumerate(content.split('\n'), 1):
            if line.strip().startswith('EXPOSE'):
                ports = re.findall(r'\d+', line)
                for port in ports:
                    # Check for common sensitive ports
                    sensitive_ports = ['22', '3389', '5432', '3306', '6379']  # SSH, RDP, PostgreSQL, MySQL, Redis
                    if port in sensitive_ports:
                        findings.append({
                            'type': 'exposing_sensitive_port',
                            'severity': 'medium',
                            'line': line_num,
                            'description': f'Exposing sensitive port {port}',
                            'content': line.strip(),
                            'recommendation': f'Consider avoiding direct exposure of port {port} or use proper access controls'
                        })
        
        return findings
    
    def _check_package_installation(self, content: str) -> List[Dict]:
        """Check package installation security"""
        findings = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            line_lower = line.lower()
            
            # Check for package installation without verification
            if re.search(r'(apt-get|yum|apk)\s+install.*-y', line):
                findings.append({
                    'type': 'automatic_package_install',
                    'severity': 'low',
                    'line': line_num,
                    'description': 'Using -y flag for automatic package installation',
                    'content': line.strip(),
                    'recommendation': 'Consider package verification and explicit approval'
                })
            
            # Check for installing development packages in production
            dev_packages = ['build-essential', 'gcc', 'make', 'cmake', 'python-dev', 'nodejs-dev']
            for dev_pkg in dev_packages:
                if dev_pkg in line_lower and 'install' in line_lower:
                    findings.append({
                        'type': 'development_package',
                        'severity': 'medium',
                        'line': line_num,
                        'description': f'Installing development package: {dev_pkg}',
                        'content': line.strip(),
                        'recommendation': 'Remove development packages in production builds'
                    })
        
        return findings
    
    def _calculate_security_score(self) -> int:
        """Calculate security score based on findings"""
        if not self.findings:
            return 100
        
        severity_weights = {
            'critical': 25,
            'high': 15,
            'medium': 8,
            'low': 3
        }
        
        total_deduction = 0
        for finding in self.findings:
            severity = finding.get('severity', 'low')
            total_deduction += severity_weights.get(severity, 3)
        
        return max(0, 100 - total_deduction)
    
    def generate_summary(self, analysis_result: Dict) -> Dict:
        """Generate security summary"""
        findings = analysis_result.get('findings', [])
        
        # Categorize findings
        critical = len([f for f in findings if f.get('severity') == 'critical'])
        high = len([f for f in findings if f.get('severity') == 'high'])
        medium = len([f for f in findings if f.get('severity') == 'medium'])
        low = len([f for f in findings if f.get('severity') == 'low'])
        
        return {
            'file': analysis_result['file'],
            'security_score': analysis_result.get('security_score', 0),
            'findings_summary': {
                'critical': critical,
                'high': high,
                'medium': medium,
                'low': low,
                'total': len(findings)
            },
            'recommendations': self._generate_recommendations(findings)
        }
    
    def _generate_recommendations(self, findings: List[Dict]) -> List[str]:
        """Generate security recommendations"""
        recommendations = []
        
        # Count by type
        finding_types = {}
        for finding in findings:
            finding_type = finding.get('type', 'unknown')
            finding_types[finding_type] = finding_types.get(finding_type, 0) + 1
        
        # Generate specific recommendations
        if finding_types.get('root_user_explicit', 0) > 0 or finding_types.get('no_user_switch', 0) > 0:
            recommendations.append('🔒 Implement non-root user execution for better security')
        
        if finding_types.get('potential_secret', 0) > 0:
            recommendations.append('🔐 Remove secrets and use environment variables or secret management')
        
        if finding_types.get('base_image_latest', 0) > 0:
            recommendations.append('🏷️ Use specific image tags instead of latest for reproducibility')
        
        if finding_types.get('no_healthcheck', 0) > 0:
            recommendations.append('🏥 Add HEALTHCHECK instruction for better monitoring')
        
        if finding_types.get('insecure_file_permissions', 0) > 0:
            recommendations.append('📋 Review and fix file permissions to prevent unauthorized access')
        
        if finding_types.get('exposing_sensitive_port', 0) > 0:
            recommendations.append('🌐 Review port exposures and implement proper access controls')
        
        if not recommendations:
            recommendations.append('✅ Good security practices detected in Dockerfile')
        
        return recommendations

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Analyze Dockerfile security')
    parser.add_argument('dockerfile', help='Dockerfile path to analyze')
    parser.add_argument('--output', '-o', help='Output file (JSON format)')
    parser.add_argument('--summary', '-s', action='store_true', help='Show summary only')
    
    args = parser.parse_args()
    
    analyzer = DockerfileSecurityAnalyzer()
    analysis_result = analyzer.analyze_dockerfile(args.dockerfile)
    
    if args.summary:
        summary = analyzer.generate_summary(analysis_result)
        print(json.dumps(summary, indent=2))
    else:
        print(json.dumps(analysis_result, indent=2))
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(analysis_result, f, indent=2)
    
    # Exit with error code if critical or high severity issues found
    critical_high_count = len([f for f in analysis_result.get('findings', []) 
                              if f.get('severity') in ['critical', 'high']])
    if critical_high_count > 0:
        sys.exit(1)

if __name__ == "__main__":
    main()