#!/usr/bin/env python3
"""
SOC 2 Controls Validation
Validates security controls for SOC 2 Type II compliance.
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

class SOC2ControlsValidator:
    def __init__(self):
        self.controls = {
            'security': {
                'access_controls': {
                    'description': 'Logical and physical access controls',
                    'checks': [
                        self._check_authentication,
                        self._check_authorization,
                        self._check_session_management
                    ]
                },
                'encryption': {
                    'description': 'Data encryption at rest and in transit',
                    'checks': [
                        self._check_tls_configuration,
                        self._check_database_encryption,
                        self._check_secret_management
                    ]
                },
                'vulnerability_management': {
                    'description': 'Vulnerability scanning and patching',
                    'checks': [
                        self._check_dependency_scanning,
                        self._check_security_testing,
                        self._check_patch_management
                    ]
                }
            },
            'availability': {
                'backup_and_recovery': {
                    'description': 'Data backup and disaster recovery',
                    'checks': [
                        self._check_backup_procedures,
                        self._check_recovery_testing,
                        self._check_high_availability
                    ]
                },
                'monitoring': {
                    'description': 'System monitoring and alerting',
                    'checks': [
                        self._check_application_monitoring,
                        self._check_infrastructure_monitoring,
                        self._check_security_monitoring
                    ]
                }
            },
            'confidentiality': {
                'data_classification': {
                    'description': 'Data classification and handling',
                    'checks': [
                        self._check_data_classification_policy,
                        self._check_sensitive_data_handling,
                        self._check_data_retention
                    ]
                },
                'privacy_controls': {
                    'description': 'Privacy and data protection controls',
                    'checks': [
                        self._check_privacy_policy,
                        self._check_consent_management,
                        self._check_data_subject_rights
                    ]
                }
            }
        }
        
        self.validation_results = {}
        self.repository_path = '.'
    
    def set_repository_path(self, path: str):
        """Set the repository path for validation"""
        self.repository_path = path
    
    def _check_authentication(self) -> Dict:
        """Check authentication mechanisms"""
        results = {
            'control': 'authentication',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for authentication in code
        auth_patterns = [
            'ai-pms-app/core/security.py',
            'ai-pms-app/core/config.py'
        ]
        
        for pattern in auth_patterns:
            file_path = os.path.join(self.repository_path, pattern)
            if os.path.exists(file_path):
                results['evidence'].append(f'Found authentication file: {pattern}')
                
                # Check content for auth mechanisms
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'jwt' in content.lower():
                        results['evidence'].append('JWT authentication implemented')
                    if 'bcrypt' in content.lower():
                        results['evidence'].append('Password hashing implemented')
        
        # Check for auth middleware
        if os.path.exists(os.path.join(self.repository_path, 'ai-pms-app/core/security.py')):
            results['evidence'].append('Security module with authentication utilities found')
        
        # Check for API key management
        api_key_files = [
            'ai-pms-app/core/api_keys.py',
            'ai-pms-app/infrastructure/api_auth.py'
        ]
        
        for key_file in api_key_files:
            if os.path.exists(os.path.join(self.repository_path, key_file)):
                results['evidence'].append(f'API key management found: {key_file}')
        
        if len(results['evidence']) < 2:
            results['status'] = 'warning'
            results['findings'].append('Limited authentication evidence found')
        
        return results
    
    def _check_authorization(self) -> Dict:
        """Check authorization and access controls"""
        results = {
            'control': 'authorization',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for role-based access control
        rbac_patterns = [
            'role', 'permission', 'rbac', 'authorization'
        ]
        
        for root, dirs, files in os.walk(os.path.join(self.repository_path, 'ai-pms-app')):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read()
                            for pattern in rbac_patterns:
                                if pattern in content.lower():
                                    results['evidence'].append(f'Authorization pattern in {file_path}')
                                    break
                    except:
                        continue
        
        # Check for API access controls
        api_routes = os.path.join(self.repository_path, 'ai-pms-app/api/routes')
        if os.path.exists(api_routes):
            results['evidence'].append('API routes directory found with potential access controls')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited authorization evidence found')
        
        return results
    
    def _check_session_management(self) -> Dict:
        """Check session management"""
        results = {
            'control': 'session_management',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for Redis (session storage)
        redis_files = [
            'docker-compose.yml',
            'docker-compose-dev.yml'
        ]
        
        for redis_file in redis_files:
            file_path = os.path.join(self.repository_path, redis_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'redis' in content.lower():
                        results['evidence'].append(f'Redis configuration found in {redis_file}')
        
        # Check for session timeout configuration
        config_files = [
            'ai-pms-app/core/config.py',
            'ai-pms-app/app/core/config.py'
        ]
        
        for config_file in config_files:
            file_path = os.path.join(self.repository_path, config_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'session' in content.lower() or 'timeout' in content.lower():
                        results['evidence'].append(f'Session configuration in {config_file}')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Session management evidence limited')
        
        return results
    
    def _check_tls_configuration(self) -> Dict:
        """Check TLS/SSL configuration"""
        results = {
            'control': 'tls_configuration',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for SSL/TLS configuration
        config_patterns = [
            'ssl', 'tls', 'https', 'certificate'
        ]
        
        for root, dirs, files in os.walk(self.repository_path):
            for file in files:
                if file.endswith(('.yml', '.yaml', '.py', '.env')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read().lower()
                            for pattern in config_patterns:
                                if pattern in content:
                                    results['evidence'].append(f'{pattern} configuration in {file_path}')
                                    break
                    except:
                        continue
        
        # Check for HTTPS in Docker configuration
        docker_files = [
            'docker-compose.yml',
            'docker-compose-dev.yml'
        ]
        
        for docker_file in docker_files:
            file_path = os.path.join(self.repository_path, docker_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'https' in content.lower():
                        results['evidence'].append(f'HTTPS configuration in {docker_file}')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited TLS configuration evidence')
        
        return results
    
    def _check_database_encryption(self) -> Dict:
        """Check database encryption"""
        results = {
            'control': 'database_encryption',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for Neo4j encryption configuration
        neo4j_files = [
            'docker-compose.yml',
            'docker-compose-dev.yml'
        ]
        
        for neo4j_file in neo4j_files:
            file_path = os.path.join(self.repository_path, neo4j_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'neo4j' in content.lower():
                        results['evidence'].append(f'Neo4j database in {neo4j_file}')
                        if 'encrypt' in content.lower():
                            results['evidence'].append('Neo4j encryption configuration found')
        
        # Check for database connection encryption
        db_files = [
            'ai-pms-app/core/neo4j_db.py',
            'ai-pms-app/app/core/neo4j_db.py'
        ]
        
        for db_file in db_files:
            file_path = os.path.join(self.repository_path, db_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'ssl' in content.lower() or 'encrypt' in content.lower():
                        results['evidence'].append(f'Database encryption in {db_file}')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited database encryption evidence')
        
        return results
    
    def _check_secret_management(self) -> Dict:
        """Check secret management"""
        results = {
            'control': 'secret_management',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for environment variables usage
        env_files = [
            '.env.example',
            'ai-pms-app/core/config.py'
        ]
        
        for env_file in env_files:
            file_path = os.path.join(self.repository_path, env_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'SECRET_KEY' in content or 'PASSWORD' in content:
                        results['evidence'].append(f'Secret configuration in {env_file}')
        
        # Check for Docker secrets
        docker_files = [
            'docker-compose.yml',
            'docker-compose-dev.yml'
        ]
        
        for docker_file in docker_files:
            file_path = os.path.join(self.repository_path, docker_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'secrets:' in content or 'environment:' in content:
                        results['evidence'].append(f'Secret management in {docker_file}')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited secret management evidence')
        
        return results
    
    def _check_dependency_scanning(self) -> Dict:
        """Check dependency scanning configuration"""
        results = {
            'control': 'dependency_scanning',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for dependency scanning in CI/CD
        ci_files = [
            '.github/workflows/ci-cd-pipeline.yml',
            '.github/workflows/enterprise-security.yml'
        ]
        
        for ci_file in ci_files:
            file_path = os.path.join(self.repository_path, ci_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'safety' in content.lower() or 'dependency' in content.lower():
                        results['evidence'].append(f'Dependency scanning in {ci_file}')
        
        # Check for requirements files
        req_files = [
            'requirements.txt',
            'ai-pms-app/requirements.txt'
        ]
        
        for req_file in req_files:
            file_path = os.path.join(self.repository_path, req_file)
            if os.path.exists(file_path):
                results['evidence'].append(f'Requirements file: {req_file}')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited dependency scanning evidence')
        
        return results
    
    def _check_security_testing(self) -> Dict:
        """Check security testing implementation"""
        results = {
            'control': 'security_testing',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for security testing files
        security_files = [
            'tests/test_security.py',
            'tests/security/'
        ]
        
        for security_file in security_files:
            file_path = os.path.join(self.repository_path, security_file)
            if os.path.exists(file_path):
                results['evidence'].append(f'Security testing found: {security_file}')
        
        # Check for pre-commit security hooks
        precommit_file = os.path.join(self.repository_path, '.pre-commit-config.yaml')
        if os.path.exists(precommit_file):
            with open(precommit_file, 'r') as f:
                content = f.read()
                if 'bandit' in content or 'gitleaks' in content:
                    results['evidence'].append('Security tools in pre-commit hooks')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited security testing evidence')
        
        return results
    
    def _check_patch_management(self) -> Dict:
        """Check patch management procedures"""
        results = {
            'control': 'patch_management',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for CI/CD automated updates
        ci_files = [
            '.github/workflows/ci-cd-pipeline.yml',
            '.github/workflows/enterprise-security.yml'
        ]
        
        for ci_file in ci_files:
            file_path = os.path.join(self.repository_path, ci_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'build' in content or 'deploy' in content:
                        results['evidence'].append(f'CI/CD pipeline in {ci_file}')
        
        # Check for Docker base images (for security patches)
        dockerfile = os.path.join(self.repository_path, 'docker/Dockerfile')
        if os.path.exists(dockerfile):
            with open(dockerfile, 'r') as f:
                content = f.read()
                if 'python:3.12' in content or 'FROM' in content:
                    results['evidence'].append('Docker base image for patch management')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited patch management evidence')
        
        return results
    
    def _check_backup_procedures(self) -> Dict:
        """Check backup procedures"""
        results = {
            'control': 'backup_procedures',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for backup scripts or configurations
        backup_patterns = [
            'backup', 'dump', 'snapshot'
        ]
        
        for root, dirs, files in os.walk(self.repository_path):
            for file in files:
                if file.endswith(('.sh', '.yml', '.yaml', '.py')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read().lower()
                            for pattern in backup_patterns:
                                if pattern in content:
                                    results['evidence'].append(f'Backup procedure in {file_path}')
                                    break
                    except:
                        continue
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited backup procedure evidence')
        
        return results
    
    def _check_recovery_testing(self) -> Dict:
        """Check recovery testing procedures"""
        results = {
            'control': 'recovery_testing',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for disaster recovery testing
        dr_patterns = [
            'recovery', 'disaster', 'failover'
        ]
        
        for root, dirs, files in os.walk(self.repository_path):
            for file in files:
                if file.endswith(('.md', '.yml', '.yaml', '.py')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read().lower()
                            for pattern in dr_patterns:
                                if pattern in content:
                                    results['evidence'].append(f'Recovery testing in {file_path}')
                                    break
                    except:
                        continue
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited recovery testing evidence')
        
        return results
    
    def _check_high_availability(self) -> Dict:
        """Check high availability configuration"""
        results = {
            'control': 'high_availability',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for load balancing or clustering
        ha_patterns = [
            'replica', 'cluster', 'load_balancer', 'health_check'
        ]
        
        for root, dirs, files in os.walk(self.repository_path):
            for file in files:
                if file.endswith(('.yml', '.yaml', '.py')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read().lower()
                            for pattern in ha_patterns:
                                if pattern in content:
                                    results['evidence'].append(f'HA configuration in {file_path}')
                                    break
                    except:
                        continue
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited high availability evidence')
        
        return results
    
    def _check_application_monitoring(self) -> Dict:
        """Check application monitoring"""
        results = {
            'control': 'application_monitoring',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for logging and monitoring
        monitoring_patterns = [
            'logging', 'monitoring', 'metrics', 'health'
        ]
        
        for root, dirs, files in os.walk(os.path.join(self.repository_path, 'ai-pms-app')):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read().lower()
                            for pattern in monitoring_patterns:
                                if pattern in content:
                                    results['evidence'].append(f'Monitoring in {file_path}')
                                    break
                    except:
                        continue
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited application monitoring evidence')
        
        return results
    
    def _check_infrastructure_monitoring(self) -> Dict:
        """Check infrastructure monitoring"""
        results = {
            'control': 'infrastructure_monitoring',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for Docker health checks
        docker_files = [
            'docker-compose.yml',
            'docker-compose-dev.yml'
        ]
        
        for docker_file in docker_files:
            file_path = os.path.join(self.repository_path, docker_file)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'healthcheck' in content.lower():
                        results['evidence'].append(f'Docker health check in {docker_file}')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited infrastructure monitoring evidence')
        
        return results
    
    def _check_security_monitoring(self) -> Dict:
        """Check security monitoring"""
        results = {
            'control': 'security_monitoring',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for security monitoring tools
        security_files = [
            '.gitleaks.toml',
            '.pre-commit-config.yaml',
            '.github/workflows/enterprise-security.yml'
        ]
        
        for security_file in security_files:
            file_path = os.path.join(self.repository_path, security_file)
            if os.path.exists(file_path):
                results['evidence'].append(f'Security monitoring: {security_file}')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited security monitoring evidence')
        
        return results
    
    def _check_data_classification_policy(self) -> Dict:
        """Check data classification policy"""
        results = {
            'control': 'data_classification_policy',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for data classification documentation
        doc_patterns = [
            'classification', 'sensitive', 'confidential', 'public'
        ]
        
        for root, dirs, files in os.walk(self.repository_path):
            for file in files:
                if file.endswith(('.md', '.rst', '.txt')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read().lower()
                            for pattern in doc_patterns:
                                if pattern in content:
                                    results['evidence'].append(f'Data classification in {file_path}')
                                    break
                    except:
                        continue
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited data classification evidence')
        
        return results
    
    def _check_sensitive_data_handling(self) -> Dict:
        """Check sensitive data handling"""
        results = {
            'control': 'sensitive_data_handling',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for PII/PHI handling
        pii_files = [
            'scripts/security/pii-detector.py',
            'scripts/security/gdpr-compliance-check.py'
        ]
        
        for pii_file in pii_files:
            file_path = os.path.join(self.repository_path, pii_file)
            if os.path.exists(file_path):
                results['evidence'].append(f'PII handling tool: {pii_file}')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited sensitive data handling evidence')
        
        return results
    
    def _check_data_retention(self) -> Dict:
        """Check data retention policies"""
        results = {
            'control': 'data_retention',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for data retention policies
        retention_patterns = [
            'retention', 'expiration', 'cleanup', 'archive'
        ]
        
        for root, dirs, files in os.walk(self.repository_path):
            for file in files:
                if file.endswith(('.py', '.yml', '.yaml', '.md')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read().lower()
                            for pattern in retention_patterns:
                                if pattern in content:
                                    results['evidence'].append(f'Data retention in {file_path}')
                                    break
                    except:
                        continue
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited data retention evidence')
        
        return results
    
    def _check_privacy_policy(self) -> Dict:
        """Check privacy policy"""
        results = {
            'control': 'privacy_policy',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for privacy policy documentation
        privacy_files = [
            'PRIVACY.md',
            'privacy-policy.md',
            'docs/privacy.md'
        ]
        
        for privacy_file in privacy_files:
            file_path = os.path.join(self.repository_path, privacy_file)
            if os.path.exists(file_path):
                results['evidence'].append(f'Privacy policy: {privacy_file}')
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited privacy policy evidence')
        
        return results
    
    def _check_consent_management(self) -> Dict:
        """Check consent management"""
        results = {
            'control': 'consent_management',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for consent management
        consent_patterns = [
            'consent', 'permission', 'agreement'
        ]
        
        for root, dirs, files in os.walk(os.path.join(self.repository_path, 'ai-pms-app')):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read().lower()
                            for pattern in consent_patterns:
                                if pattern in content:
                                    results['evidence'].append(f'Consent management in {file_path}')
                                    break
                    except:
                        continue
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited consent management evidence')
        
        return results
    
    def _check_data_subject_rights(self) -> Dict:
        """Check data subject rights implementation"""
        results = {
            'control': 'data_subject_rights',
            'status': 'pass',
            'findings': [],
            'evidence': []
        }
        
        # Check for data subject rights implementation
        rights_patterns = [
            'right_to_access', 'right_to_delete', 'right_to_rectify', 'portability'
        ]
        
        for root, dirs, files in os.walk(os.path.join(self.repository_path, 'ai-pms-app')):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r') as f:
                            content = f.read().lower()
                            for pattern in rights_patterns:
                                if pattern in content:
                                    results['evidence'].append(f'Data subject rights in {file_path}')
                                    break
                    except:
                        continue
        
        if len(results['evidence']) < 1:
            results['status'] = 'warning'
            results['findings'].append('Limited data subject rights evidence')
        
        return results
    
    def validate_all_controls(self) -> Dict:
        """Validate all SOC 2 controls"""
        validation_results = {
            'soc2_validation': {
                'timestamp': str(Path.cwd()),
                'overall_status': 'pass',
                'trust_services': {},
                'summary': {
                    'total_controls': 0,
                    'passed_controls': 0,
                    'warning_controls': 0,
                    'failed_controls': 0
                },
                'recommendations': []
            }
        }
        
        total_controls = 0
        passed_controls = 0
        warning_controls = 0
        failed_controls = 0
        
        for service_name, service_controls in self.controls.items():
            validation_results['trust_services'][service_name] = {}
            
            for control_name, control_config in service_controls.items():
                total_controls += 1
                
                control_results = {
                    'control_name': control_name,
                    'description': control_config['description'],
                    'status': 'pass',
                    'checks': []
                }
                
                for check_func in control_config['checks']:
                    try:
                        check_result = check_func()
                        control_results['checks'].append(check_result)
                        
                        if check_result['status'] == 'warning':
                            control_results['status'] = 'warning'
                            warning_controls += 1
                        elif check_result['status'] == 'fail':
                            control_results['status'] = 'fail'
                            failed_controls += 1
                            
                    except Exception as e:
                        error_result = {
                            'control': control_name,
                            'status': 'error',
                            'findings': [f'Error running check: {str(e)}'],
                            'evidence': []
                        }
                        control_results['checks'].append(error_result)
                        control_results['status'] = 'error'
                        failed_controls += 1
                
                if control_results['status'] == 'pass':
                    passed_controls += 1
                
                validation_results['trust_services'][service_name][control_name] = control_results
        
        # Update summary
        validation_results['soc2_validation']['summary'].update({
            'total_controls': total_controls,
            'passed_controls': passed_controls,
            'warning_controls': warning_controls,
            'failed_controls': failed_controls
        })
        
        # Determine overall status
        if failed_controls > 0:
            validation_results['soc2_validation']['overall_status'] = 'fail'
        elif warning_controls > 0:
            validation_results['soc2_validation']['overall_status'] = 'warning'
        
        # Generate recommendations
        validation_results['soc2_validation']['recommendations'] = self.generate_soc2_recommendations(
            validation_results
        )
        
        return validation_results
    
    def generate_soc2_recommendations(self, validation_results: Dict) -> List[str]:
        """Generate SOC 2 compliance recommendations"""
        recommendations = []
        
        failed_count = validation_results['soc2_validation']['summary']['failed_controls']
        warning_count = validation_results['soc2_validation']['summary']['warning_controls']
        
        if failed_count > 0:
            recommendations.append(f"🚨 CRITICAL: {failed_count} controls failed. Immediate action required for SOC 2 compliance.")
        
        if warning_count > 0:
            recommendations.append(f"⚠️ {warning_count} controls have warnings. Review and improve for better compliance posture.")
        
        # Specific recommendations based on trust services
        for service_name, service_controls in validation_results['trust_services'].items():
            for control_name, control_result in service_controls.items():
                if control_result['status'] in ['warning', 'fail']:
                    recommendations.append(f"🔧 Improve {service_name}.{control_name}: {control_result['description']}")
        
        # General SOC 2 recommendations
        recommendations.extend([
            "📋 Implement formal security policies and procedures",
            "🔍 Conduct regular security assessments and penetration testing",
            "📊 Establish security incident response procedures",
            "👥 Implement security awareness training",
            "📝 Maintain comprehensive audit logs and monitoring",
            "🔄 Schedule periodic control testing and validation",
            "🎯 Document all security controls and their implementation",
            "⏰ Establish change management procedures for security controls"
        ])
        
        return recommendations

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Validate SOC 2 controls')
    parser.add_argument('--repository', '-r', default='.', help='Repository path to validate')
    parser.add_argument('--output', '-o', help='Output file (JSON format)')
    
    args = parser.parse_args()
    
    validator = SOC2ControlsValidator()
    validator.set_repository_path(args.repository)
    
    validation_results = validator.validate_all_controls()
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(validation_results, f, indent=2)
    else:
        print(json.dumps(validation_results, indent=2))
    
    # Exit with error code if there are failed controls
    if validation_results['soc2_validation']['summary']['failed_controls'] > 0:
        sys.exit(1)

if __name__ == "__main__":
    main()