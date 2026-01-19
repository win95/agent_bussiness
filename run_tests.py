#!/usr/bin/env python3
"""
Test runner for Hotel AI system.
Runs all test suites and generates comprehensive reports.
"""

import asyncio
import sys
import os
import time
import subprocess
from pathlib import Path

# Add app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'hotel-ai-app'))

def run_command(command, description):
    """Run a command and capture output"""
    print(f"\n🔧 {description}")
    print(f"Command: {command}")
    
    start_time = time.time()
    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True,
        cwd="/home/global/PycharmProjects/Hotel-ai"
    )
    
    end_time = time.time()
    duration = end_time - start_time
    
    print(f"Duration: {duration:.2f} seconds")
    
    if result.returncode == 0:
        print(f"✅ SUCCESS")
        return True, result.stdout
    else:
        print(f"❌ FAILED (exit code: {result.returncode})")
        print(f"Error output: {result.stderr}")
        return False, result.stderr


def run_unit_tests():
    """Run unit tests"""
    print("\n" + "="*60)
    print("🧪 RUNNING UNIT TESTS")
    print("="*60)
    
    # Set up test environment
    env = os.environ.copy()
    env['PYTHONPATH'] = '/home/global/PycharmProjects/Hotel-ai/hotel-ai-app'
    env['NEO4J_URI'] = 'bolt://localhost:7687'
    env['NEO4J_USERNAME'] = 'neo4j'
    env['NEO4J_PASSWORD'] = 'your_strong_password'
    env['GRAPHITI_DATABASE'] = 'neo4j'
    
    command = """
        cd /home/global/PycharmProjects/Hotel-ai/hotel-ai-app && \
        python -m pytest tests/ \
            -v \
            --tb=short \
            --asyncio-mode=auto \
            --cov=app \
            --cov-report=term-missing \
            --cov-report=html:reports/htmlcov \
            --junit-xml=reports/junit.xml
    """
    
    success, output = run_command(command, "Unit Tests with Coverage")
    return success


def run_integration_tests():
    """Run integration tests"""
    print("\n" + "="*60)
    print("🔗 RUNNING INTEGRATION TESTS")
    print("="*60)
    
    command = """
        cd /home/global/PycharmProjects/Hotel-ai/hotel-ai-app && \
        python -m pytest tests/test_integration.py \
            -v \
            --tb=short \
            --asyncio-mode=auto
    """
    
    success, output = run_command(command, "Integration Tests")
    return success


def run_api_tests():
    """Run API tests"""
    print("\n" + "="*60)
    print("🌐 RUNNING API TESTS")
    print("="*60)
    
    command = """
        cd /home/global/PycharmProjects/Hotel-ai/hotel-ai-app && \
        python -m pytest tests/test_api_endpoints.py \
            -v \
            --tb=short \
            --asyncio-mode=auto
    """
    
    success, output = run_command(command, "API Tests")
    return success


def run_performance_tests():
    """Run performance benchmarks"""
    print("\n" + "="*60)
    print("⚡ RUNNING PERFORMANCE TESTS")
    print("="*60)
    
    command = """
        cd /home/global/PycharmProjects/Hotel-ai/hotel-ai-app && \
        python -m pytest tests/test_integration.py::TestNeo4jPerformanceIntegration \
            -v \
            --tb=short \
            --asyncio-mode=auto \
            -s
    """
    
    success, output = run_command(command, "Performance Tests")
    return success


def check_neo4j_status():
    """Check Neo4j status"""
    print("\n" + "="*60)
    print("📊 CHECKING NEO4J STATUS")
    print("="*60)
    
    success, output = run_command(
        "docker-compose ps neo4j",
        "Neo4j Container Status"
    )
    
    if success:
        if "Up (healthy)" in output:
            print("✅ Neo4j is running and healthy")
            return True
        else:
            print("⚠️  Neo4j container may not be healthy")
            return False
    else:
        print("❌ Neo4j container status check failed")
        return False


def run_neo4j_connectivity_test():
    """Run Neo4j connectivity test"""
    print("\n" + "="*60)
    print("🔌 TESTING NEO4J CONNECTIVITY")
    print("="*60)
    
    test_script = """
import asyncio
from app.core.neo4j_db import neo4j_manager

async def test_connection():
    try:
        connected = await neo4j_manager.verify_connectivity()
        if connected:
            session = neo4j_manager.get_session()
            result = await session.run('RETURN \"Neo4j Connected!\" as message')
            record = await result.single()
            await session.close()
            print(f\"✅ {record['message']}\")
            return True
        else:
            print(\"❌ Failed to connect to Neo4j\")
            return False
    except Exception as e:
        print(f\"❌ Connection error: {e}\")
        return False

if __name__ == \"__main__\":
    result = asyncio.run(test_connection())
    exit(0 if result else 1)
"""
    
    with open('/tmp/test_neo4j.py', 'w') as f:
        f.write(test_script)
    
    command = """
        NEO4J_URI=bolt://neo4j-local:7687 \
        NEO4J_USERNAME=neo4j \
        NEO4J_PASSWORD=your_strong_password \
        GRAPHITI_DATABASE=neo4j \
        PYTHONPATH=/home/global/PycharmProjects/Hotel-ai/hotel-ai-app \
        python /tmp/test_neo4j.py
    """
    
    success, output = run_command(command, "Neo4j Connectivity Test")
    return success


def generate_test_report(results):
    """Generate comprehensive test report"""
    print("\n" + "="*60)
    print("📋 GENERATING TEST REPORT")
    print("="*60)
    
    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result)
    failed_tests = total_tests - passed_tests
    pass_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
    
    report = f"""
# Hotel AI Test Report
Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}

## Test Summary
- **Total Test Suites**: {total_tests}
- **Passed**: {passed_tests}
- **Failed**: {failed_tests}
- **Pass Rate**: {pass_rate:.1f}%

## Test Results
"""
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        report += f"- {test_name}: {status}\n"
    
    if failed_tests > 0:
        report += "\n## Recommendations\n"
        report += "1. Review failed test logs for specific error details\n"
        report += "2. Ensure Neo4j is running and accessible\n"
        report += "3. Check environment variable configuration\n"
        report += "4. Verify all dependencies are installed\n"
    else:
        report += "\n## 🎉 All Tests Passed!\n"
        report += "The Hotel AI system is ready for production deployment.\n"
    
    # Save report
    with open('/home/global/PycharmProjects/Hotel-ai/FINAL_TEST_REPORT.md', 'w') as f:
        f.write(report)
    
    print(report)
    
    return passed_tests == total_tests


def create_directories():
    """Create necessary directories for test outputs"""
    directories = [
        '/home/global/PycharmProjects/Hotel-ai/reports',
        '/home/global/PycharmProjects/Hotel-ai/reports/htmlcov'
        '/home/global/PycharmProjects/Hotel-ai/reports/junit'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"📁 Created directory: {directory}")


def main():
    """Main test runner"""
    print("🚀 HOTEL AI TEST RUNNER")
    print("="*60)
    
    # Create directories
    create_directories()
    
    # Check prerequisites
    neo4j_status = check_neo4j_status()
    if not neo4j_status:
        print("\n❌ Neo4j is not running. Starting Neo4j...")
        run_command("docker-compose up -d neo4j", "Start Neo4j")
        time.sleep(5)  # Wait for Neo4j to start
    
    # Test connectivity
    connectivity = run_neo4j_connectivity_test()
    if not connectivity:
        print("\n❌ Cannot proceed without Neo4j connectivity")
        return 1
    
    results = {}
    
    # Run test suites
    try:
        results["Unit Tests"] = run_unit_tests()
    except Exception as e:
        print(f"⚠️  Unit tests encountered error: {e}")
        results["Unit Tests"] = False
    
    try:
        results["Integration Tests"] = run_integration_tests()
    except Exception as e:
        print(f"⚠️  Integration tests encountered error: {e}")
        results["Integration Tests"] = False
    
    try:
        results["API Tests"] = run_api_tests()
    except Exception as e:
        print(f"⚠️  API tests encountered error: {e}")
        results["API Tests"] = False
    
    try:
        results["Performance Tests"] = run_performance_tests()
    except Exception as e:
        print(f"⚠️  Performance tests encountered error: {e}")
        results["Performance Tests"] = False
    
    # Generate final report
    success = generate_test_report(results)
    
    print(f"\n{'='*60}")
    if success:
        print("🎉 ALL TESTS COMPLETED SUCCESSFULLY!")
        print("The Hotel AI system with Neo4j backend is ready.")
    else:
        print("⚠️  SOME TESTS FAILED!")
        print("Please review the test report for details.")
    
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)