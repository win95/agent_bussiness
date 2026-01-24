#!/usr/bin/env python3
"""
Container Runtime Security Check
Analyzes running containers for security configuration and vulnerabilities.
"""

import json
import subprocess
import sys
import re
from typing import Dict, List, Optional
from datetime import datetime

class ContainerRuntimeSecurityChecker:
    def __init__(self, image_name: str):
        self.image_name = image_name
        self.security_checks = {
            'running_as_root': self._check_running_as_root,
            'privileged_mode': self._check_privileged_mode,
            'capabilities': self._check_capabilities,
            'mounts': self._check_mounts,
            'network_mode': self._check_network_mode,
            'resource_limits': self._check_resource_limits,
            'seccomp_profile': self._check_seccomp_profile,
            'apparmor_profile': self._check_apparmor_profile,
            'read_only_root': self._check_read_only_root,
            'user_namespace': self._check_user_namespace
        }
        
        self.findings = []
        self.container_id = None
    
    def _run_command(self, command: List[str], capture_output: bool = True) -> subprocess.CompletedProcess:
        """Run shell command and return result"""
        try:
            result = subprocess.run(
                command, 
                capture_output=capture_output, 
                text=True, 
                check=True
            )
            return result
        except subprocess.CalledProcessError as e:
            return e
        except FileNotFoundError:
            # Docker not found
            error_result = subprocess.CompletedProcess(
                args=command,
                returncode=1,
                stdout='',
                stderr='Docker command not found'
            )
            return error_result
    
    def _inspect_container(self) -> Optional[Dict]:
        """Inspect container and return JSON data"""
        if not self.container_id:
            return None
        
        result = self._run_command(['docker', 'inspect', self.container_id])
        if result.returncode != 0:
            return None
        
        try:
            data = json.loads(result.stdout)
            return data[0] if data else None
        except json.JSONDecodeError:
            return None
    
    def _check_running_as_root(self, container_data: Dict) -> Dict:
        """Check if container is running as root"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        config = container_data.get('Config', {})
        user = config.get('User', '')
        
        if not user or user == 'root' or user == '0':
            return {
                'status': 'warning',
                'description': 'Container running as root user',
                'current_user': user or 'root',
                'recommendation': 'Run container as non-root user for better security'
            }
        
        return {
            'status': 'pass',
            'description': 'Container running as non-root user',
            'current_user': user
        }
    
    def _check_privileged_mode(self, container_data: Dict) -> Dict:
        """Check if container is running in privileged mode"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        host_config = container_data.get('HostConfig', {})
        privileged = host_config.get('Privileged', False)
        
        if privileged:
            return {
                'status': 'critical',
                'description': 'Container running in privileged mode',
                'security_impact': 'Full host access - high security risk',
                'recommendation': 'Disable privileged mode unless absolutely necessary'
            }
        
        return {
            'status': 'pass',
            'description': 'Container not running in privileged mode'
        }
    
    def _check_capabilities(self, container_data: Dict) -> Dict:
        """Check container capabilities"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        host_config = container_data.get('HostConfig', {})
        cap_add = host_config.get('CapAdd', [])
        cap_drop = host_config.get('CapDrop', [])
        
        dangerous_caps = ['SYS_ADMIN', 'SYS_MODULE', 'SYS_RAWIO', 'SYS_PTRACE', 'SYS_TIME']
        added_dangerous = [cap for cap in cap_add if cap in dangerous_caps]
        
        if added_dangerous:
            return {
                'status': 'high',
                'description': 'Dangerous capabilities added',
                'dangerous_capabilities': added_dangerous,
                'all_capabilities': {'added': cap_add, 'dropped': cap_drop},
                'recommendation': 'Remove dangerous capabilities unless absolutely necessary'
            }
        
        if not cap_drop:
            return {
                'status': 'warning',
                'description': 'No capabilities dropped',
                'current_capabilities': {'added': cap_add, 'dropped': cap_drop},
                'recommendation': 'Drop unnecessary capabilities to reduce attack surface'
            }
        
        return {
            'status': 'pass',
            'description': 'Appropriate capability management',
            'current_capabilities': {'added': cap_add, 'dropped': cap_drop}
        }
    
    def _check_mounts(self, container_data: Dict) -> Dict:
        """Check container mounts for security issues"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        mounts = container_data.get('Mounts', [])
        host_config = container_data.get('HostConfig', {})
        bind_mounts = host_config.get('Binds', [])
        
        dangerous_mounts = []
        for mount in mounts:
            if mount.get('Type') == 'bind':
                source = mount.get('Source', '')
                destination = mount.get('Destination', '')
                
                # Check for dangerous host mounts
                dangerous_paths = ['/etc', '/usr', '/bin', '/sbin', '/var/run/docker.sock']
                for dangerous_path in dangerous_paths:
                    if source.startswith(dangerous_path):
                        dangerous_mounts.append({
                            'source': source,
                            'destination': destination,
                            'risk': f'Mounting {dangerous_path} from host'
                        })
        
        if dangerous_mounts:
            return {
                'status': 'high',
                'description': 'Dangerous host mounts detected',
                'dangerous_mounts': dangerous_mounts,
                'recommendation': 'Avoid mounting sensitive host paths into containers'
            }
        
        if len(mounts) > 10:
            return {
                'status': 'warning',
                'description': 'Many mounts detected',
                'mount_count': len(mounts),
                'recommendation': 'Review and minimize container mounts'
            }
        
        return {
            'status': 'pass',
            'description': 'Appropriate mount configuration',
            'mount_count': len(mounts)
        }
    
    def _check_network_mode(self, container_data: Dict) -> Dict:
        """Check container network configuration"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        host_config = container_data.get('HostConfig', {})
        network_mode = host_config.get('NetworkMode', '')
        
        if network_mode == 'host':
            return {
                'status': 'high',
                'description': 'Container using host network mode',
                'security_impact': 'Full access to host network stack',
                'recommendation': 'Use bridge network mode instead of host network'
            }
        
        if network_mode == 'none':
            return {
                'status': 'pass',
                'description': 'Container using isolated network mode'
            }
        
        network_settings = container_data.get('NetworkSettings', {})
        exposed_ports = list(network_settings.get('Ports', {}).keys())
        
        # Check for dangerous exposed ports
        dangerous_ports = ['22', '3389', '5432', '3306', '6379']
        exposed_dangerous = [port for port in exposed_ports 
                           for dangerous_port in dangerous_ports 
                           if port.split('/')[0] == dangerous_port]
        
        if exposed_dangerous:
            return {
                'status': 'medium',
                'description': 'Dangerous ports exposed to network',
                'dangerous_ports': exposed_dangerous,
                'all_exposed_ports': exposed_ports,
                'recommendation': 'Review port exposures and implement proper firewall rules'
            }
        
        return {
            'status': 'pass',
            'description': 'Appropriate network configuration',
            'network_mode': network_mode,
            'exposed_ports': exposed_ports
        }
    
    def _check_resource_limits(self, container_data: Dict) -> Dict:
        """Check container resource limits"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        host_config = container_data.get('HostConfig', {})
        
        memory_limit = host_config.get('Memory', 0)
        cpu_limit = host_config.get('CpuQuota', 0)
        cpu_period = host_config.get('CpuPeriod', 0)
        
        if memory_limit == 0 and cpu_limit == 0:
            return {
                'status': 'warning',
                'description': 'No resource limits configured',
                'memory_limit': memory_limit,
                'cpu_limit': cpu_limit,
                'recommendation': 'Set memory and CPU limits to prevent resource exhaustion attacks'
            }
        
        if memory_limit == 0:
            return {
                'status': 'warning',
                'description': 'No memory limit configured',
                'cpu_limit': cpu_limit,
                'recommendation': 'Set memory limit to prevent resource exhaustion'
            }
        
        if cpu_limit == 0:
            return {
                'status': 'warning',
                'description': 'No CPU limit configured',
                'memory_limit': memory_limit,
                'recommendation': 'Set CPU limit to prevent resource exhaustion'
            }
        
        return {
            'status': 'pass',
            'description': 'Resource limits configured',
            'memory_limit': memory_limit,
            'cpu_limit': f"{cpu_limit}/{cpu_period}" if cpu_period else cpu_limit
        }
    
    def _check_seccomp_profile(self, container_data: Dict) -> Dict:
        """Check seccomp security profile"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        host_config = container_data.get('HostConfig', {})
        security_opt = host_config.get('SecurityOpt', [])
        
        seccomp_profiles = [opt for opt in security_opt if 'seccomp' in opt.lower()]
        
        if not seccomp_profiles:
            return {
                'status': 'medium',
                'description': 'No seccomp profile configured',
                'security_opt': security_opt,
                'recommendation': 'Apply seccomp profile to restrict system calls'
            }
        
        return {
            'status': 'pass',
            'description': 'Seccomp profile configured',
            'seccomp_profiles': seccomp_profiles
        }
    
    def _check_apparmor_profile(self, container_data: Dict) -> Dict:
        """Check AppArmor security profile"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        host_config = container_data.get('HostConfig', {})
        security_opt = host_config.get('SecurityOpt', [])
        
        apparmor_profiles = [opt for opt in security_opt if 'apparmor' in opt.lower()]
        
        if not apparmor_profiles:
            return {
                'status': 'low',
                'description': 'No AppArmor profile configured',
                'security_opt': security_opt,
                'recommendation': 'Consider using AppArmor profiles for additional confinement'
            }
        
        return {
            'status': 'pass',
            'description': 'AppArmor profile configured',
            'apparmor_profiles': apparmor_profiles
        }
    
    def _check_read_only_root(self, container_data: Dict) -> Dict:
        """Check if container root filesystem is read-only"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        host_config = container_data.get('HostConfig', {})
        read_only = host_config.get('ReadonlyRootfs', False)
        
        if not read_only:
            return {
                'status': 'medium',
                'description': 'Container root filesystem is writable',
                'recommendation': 'Consider using read-only root filesystem with temporary filesystems for writes'
            }
        
        return {
            'status': 'pass',
            'description': 'Container root filesystem is read-only'
        }
    
    def _check_user_namespace(self, container_data: Dict) -> Dict:
        """Check user namespace configuration"""
        if not container_data:
            return {'status': 'error', 'message': 'Could not inspect container'}
        
        host_config = container_data.get('HostConfig', {})
        user_ns_mode = host_config.get('UsernsMode', '')
        
        if not user_ns_mode:
            return {
                'status': 'medium',
                'description': 'No user namespace remapping',
                'recommendation': 'Consider using user namespace remapping for better isolation'
            }
        
        return {
            'status': 'pass',
            'description': f'User namespace remapping: {user_ns_mode}'
        }
    
    def run_security_checks(self) -> Dict:
        """Run all security checks on the container"""
        # Check if Docker is available
        docker_check = self._run_command(['docker', '--version'])
        if docker_check.returncode != 0:
            return {
                'error': 'Docker not available',
                'message': 'Docker command not found. Please ensure Docker is installed and running.'
            }
        
        # Check if image exists
        image_check = self._run_command(['docker', 'images', '-q', self.image_name])
        if image_check.returncode != 0 or not image_check.stdout.strip():
            return {
                'error': 'Image not found',
                'message': f'Docker image "{self.image_name}" not found locally.'
            }
        
        # Start container for inspection
        try:
            # Run container in detached mode
            run_result = self._run_command([
                'docker', 'run', '-d', '--rm',
                '--name', f'security-check-{datetime.now().timestamp()}',
                self.image_name, 'sleep', '300'  # Keep running for inspection
            ])
            
            if run_result.returncode != 0:
                return {
                    'error': 'Container start failed',
                    'message': f'Failed to start container: {run_result.stderr}'
                }
            
            self.container_id = run_result.stdout.strip()
            
            # Wait for container to be ready
            import time
            time.sleep(5)
            
            # Get container inspection data
            container_data = self._inspect_container()
            if not container_data:
                return {
                    'error': 'Container inspection failed',
                    'message': 'Failed to inspect container configuration'
                }
            
            # Run all security checks
            security_results = {}
            overall_status = 'pass'
            
            for check_name, check_func in self.security_checks.items():
                try:
                    result = check_func(container_data)
                    security_results[check_name] = result
                    
                    # Update overall status
                    if result.get('status') == 'critical':
                        overall_status = 'critical'
                    elif result.get('status') == 'high' and overall_status != 'critical':
                        overall_status = 'high'
                    elif result.get('status') == 'medium' and overall_status not in ['critical', 'high']:
                        overall_status = 'medium'
                    elif result.get('status') == 'warning' and overall_status not in ['critical', 'high', 'medium']:
                        overall_status = 'warning'
                    elif result.get('status') == 'error':
                        overall_status = 'error'
                        
                except Exception as e:
                    security_results[check_name] = {
                        'status': 'error',
                        'message': f'Error running {check_name}: {str(e)}'
                    }
            
            # Stop container
            self._run_command(['docker', 'stop', self.container_id])
            
            # Calculate security score
            security_score = self._calculate_security_score(security_results)
            
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'image_name': self.image_name,
                'container_id': self.container_id,
                'overall_status': overall_status,
                'security_score': security_score,
                'security_checks': security_results,
                'recommendations': self._generate_recommendations(security_results)
            }
            
        except Exception as e:
            return {
                'error': 'Security check failed',
                'message': f'Failed to run security checks: {str(e)}'
            }
    
    def _calculate_security_score(self, security_results: Dict) -> int:
        """Calculate security score based on results"""
        status_weights = {
            'critical': 30,
            'high': 20,
            'medium': 10,
            'warning': 5,
            'pass': 0,
            'error': 15
        }
        
        total_deduction = 0
        for check_name, result in security_results.items():
            status = result.get('status', 'error')
            total_deduction += status_weights.get(status, 15)
        
        return max(0, 100 - total_deduction)
    
    def _generate_recommendations(self, security_results: Dict) -> List[str]:
        """Generate security recommendations based on results"""
        recommendations = []
        
        # Specific recommendations based on failed checks
        for check_name, result in security_results.items():
            status = result.get('status')
            if status in ['critical', 'high', 'medium', 'warning']:
                recommendation = result.get('recommendation')
                if recommendation:
                    recommendations.append(f"🔧 {recommendation}")
        
        # General recommendations
        critical_high_count = len([r for r in security_results.values() 
                                  if r.get('status') in ['critical', 'high']])
        
        if critical_high_count > 0:
            recommendations.append("🚨 CRITICAL: Address high-priority security issues immediately")
        
        # Add best practice recommendations
        recommendations.extend([
            "📋 Implement regular security scanning in CI/CD pipeline",
            "🔍 Use container image vulnerability scanning tools",
            "🏥 Monitor container runtime security with tools like Falco",
            "🔄 Keep base images and dependencies updated regularly",
            "🎯 Implement least privilege principle for container configuration"
        ])
        
        return recommendations

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Check container runtime security')
    parser.add_argument('image', help='Docker image name to check')
    parser.add_argument('--output', '-o', help='Output file (JSON format)')
    parser.add_argument('--summary', '-s', action='store_true', help='Show summary only')
    
    args = parser.parse_args()
    
    checker = ContainerRuntimeSecurityChecker(args.image)
    result = checker.run_security_checks()
    
    if args.summary and 'security_checks' in result:
        summary = {
            'image': result['image_name'],
            'overall_status': result['overall_status'],
            'security_score': result['security_score'],
            'recommendations_count': len(result['recommendations']),
            'critical_issues': len([r for r in result['security_checks'].values() 
                                   if r.get('status') in ['critical', 'high']]),
            'recommendations': result['recommendations'][:5]  # Top 5 recommendations
        }
        print(json.dumps(summary, indent=2))
    else:
        print(json.dumps(result, indent=2))
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)
    
    # Exit with error code for critical or high security issues
    if result.get('overall_status') in ['critical', 'high']:
        sys.exit(1)

if __name__ == "__main__":
    main()