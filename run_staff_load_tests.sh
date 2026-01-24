#!/bin/bash

echo "🧑‍💼 Hotel AI Staff Management API JMeter Test Runner"
echo "============================================"

# Default target - can be overridden via environment variables
TARGET_HOST=${TARGET_HOST:-localhost}
TARGET_PORT=${TARGET_PORT:-8000}
TARGET_PROTOCOL=${TARGET_PROTOCOL:-http}

echo "Target: ${TARGET_PROTOCOL}://${TARGET_HOST}:${TARGET_PORT}"
echo "API Module: Staff Management"
echo ""

# Function to run JMeter test
run_jmeter_test() {
    local test_name=$1
    local thread_count=$2
    local duration=$3
    local jmx_file=$4
    
    echo "🧪 Running ${test_name}..."
    echo "   Threads: ${thread_count}"
    echo "   Duration: ${duration}s"
    echo "   JMX File: ${jmx_file}"
    echo ""
    
    # Create results directory if it doesn't exist
    mkdir -p results/staff_management
    
    # Run JMeter with test plan
    jmeter -n -t ${jmx_file} \
           -Jtarget-host=${TARGET_HOST} \
           -Jtarget-port=${TARGET_PORT} \
           -Jtarget-protocol=${TARGET_PROTOCOL} \
           -JThreadGroup.num_threads=${thread_count} \
           -JThreadGroup.ramp_time=10 \
           -JThreadGroup.duration=${duration} \
           -l results/staff_management/${test_name}_results.jtl \
           -e -o results/staff_management/${test_name}_results.xml \
           -j results/staff_management/${test_name}_report.html
    
    # Check if test completed successfully
    if [ $? -eq 0 ]; then
        echo "✅ ${test_name} completed successfully"
        echo "📊 Results saved to results/staff_management/${test_name}_results.jtl"
        echo "📄 HTML report: results/staff_management/${test_name}_results.html"
        
        # Show key metrics
        echo "📈 Key Performance Metrics:"
        python3 << EOF
import re
import json

# Read JTL file and extract basic stats
try:
    with open('results/staff_management/${test_name}_results.jtl', 'r') as f:
        lines = f.readlines()
    
    # Skip header line
    data_lines = [line for line in lines[1:] if line.strip()]
    
    if data_lines:
        # Extract response times from JTL (CSV format)
        response_times = []
        success_count = 0
        error_count = 0
        
        for line in data_lines:
            parts = line.split(',')
            if len(parts) > 8:  # JTL CSV has multiple columns, response time is usually column 8
                try:
                    response_time = float(parts[8].strip('"'))
                    response_times.append(response_time)
                    
                    # Check success (column 2) and label (column 4)
                    success = parts[2].strip('"')
                    label = parts[4].strip('"')
                    
                    if '200' in success or '201' in success:
                        success_count += 1
                    else:
                        error_count += 1
                        
                except (ValueError, IndexError):
                    continue
        
        if response_times:
            avg_response_time = sum(response_times) / len(response_times)
            min_response_time = min(response_times)
            max_response_time = max(response_times)
            p95_response_time = sorted(response_times)[int(0.95 * len(response_times))]
            
            total_requests = success_count + error_count
            error_rate = (error_count / total_requests * 100) if total_requests > 0 else 0
            
            print(f"   📊 Total Requests: {total_requests}")
            print(f"   ✅ Successful Requests: {success_count}")
            print(f"   ❌ Failed Requests: {error_count}")
            print(f"   📉 Error Rate: {error_rate:.2f}%")
            print(f"   ⏱️  Average Response Time: {avg_response_time:.2f}ms")
            print(f"   🚀 Min Response Time: {min_response_time:.2f}ms")
            print(f"   🐌 Max Response Time: {max_response_time:.2f}ms")
            print(f"   📊 95th Percentile: {p95_response_time:.2f}ms")
            
            # Performance assessment
            if avg_response_time < 500:
                print("   🟢 Performance: EXCELLENT")
            elif avg_response_time < 1000:
                print("   🟡 Performance: GOOD")
            elif avg_response_time < 2000:
                print("   🟠 Performance: FAIR")
            else:
                print("   🔴 Performance: POOR")
                
        else:
            print("   ⚠️  No valid response data found")
            
except Exception as e:
    print(f"   ⚠️  Could not analyze results: {e}")
EOF
        echo ""
    else
        echo "❌ ${test_name} failed"
        echo "Check logs for details"
    fi
    echo ""
}

# Pre-test setup
echo "🔧 Pre-test Setup"
echo "=================="

# Check if target is accessible
echo "🔍 Checking target availability..."
curl -s "${TARGET_PROTOCOL}://${TARGET_HOST}:${TARGET_PORT}/" > /dev/null
if [ $? -eq 0 ]; then
    echo "✅ Target server is accessible"
else
    echo "⚠️  Warning: Target server may not be accessible"
    echo "   Ensure the Hotel AI application is running on ${TARGET_PROTOCOL}://${TARGET_HOST}:${TARGET_PORT}"
fi

echo ""

# Check JMeter installation
echo "🔍 Checking JMeter installation..."
if ! command -v jmeter &> /dev/null; then
    echo "❌ JMeter is not installed or not in PATH"
    echo "   Please install JMeter and ensure it's in your PATH"
    exit 1
else
    echo "✅ JMeter found: $(jmeter --version | head -1)"
fi

echo ""

# Check if JMX file exists
echo "🔍 Checking test files..."
if [ ! -f "staff_management_api_test.jmx" ]; then
    echo "❌ Test file 'staff_management_api_test.jmx' not found"
    echo "   Ensure the JMX file exists in the current directory"
    exit 1
else
    echo "✅ Test file found: staff_management_api_test.jmx"
fi

echo ""
echo "🎯 Running Staff Management API Load Tests..."
echo "=========================================="

# Test configurations for Staff Management API
echo ""
echo "📋 Test Plan:"
echo "   • GET All Employees"
echo "   • GET Employees with Filters"
echo "   • POST Create Employee"
echo "   • GET Specific Employee"
echo "   • POST Assign Task"
echo "   • PUT Update Employee"
echo "   • GET All Departments"
echo "   • POST Create Department"
echo "   • GET Department Employees"
echo ""

# 1. Light Load Test (10 concurrent users, 2 minutes)
run_jmeter_test "Light_Load" 10 120 "staff_management_api_test.jmx"

# 2. Medium Load Test (25 concurrent users, 5 minutes)  
run_jmeter_test "Medium_Load" 25 300 "staff_management_api_test.jmx"

# 3. Heavy Load Test (50 concurrent users, 10 minutes)
run_jmeter_test "Heavy_Load" 50 600 "staff_management_api_test.jmx"

# 4. Stress Test (100 concurrent users, 5 minutes)
run_jmeter_test "Stress_Load" 100 300 "staff_management_api_test.jmx"

# 5. Concurrent Operations Test (75 users, 3 minutes) - Mix of operations
run_jmeter_test "Concurrent_Operations" 75 180 "staff_management_api_test.jmx"

echo ""
echo "🎉 All Staff Management API tests completed!"
echo "📊 Results are in the 'results/staff_management/' directory"
echo "📄 Open HTML reports to view detailed results"
echo "🔍 Check JTL files for raw data analysis"
echo ""

# Generate performance summary
echo "📈 Generating performance summary..."
echo "=================================="

# Create a combined performance report
python3 << EOF
import os
import glob
import json
from datetime import datetime

summary = {
    "test_suite": "Staff Management API",
    "target": "${TARGET_PROTOCOL}://${TARGET_HOST}:${TARGET_PORT}",
    "test_date": datetime.now().isoformat(),
    "results": [],
    "overall_summary": {}
}

# Collect results from all tests
test_files = glob.glob('results/staff_management/*_results.jtl')
total_requests = 0
total_errors = 0
all_response_times = []

for test_file in test_files:
    test_name = os.path.basename(test_file).replace('_results.jtl', '')
    
    try:
        with open(test_file, 'r') as f:
            lines = f.readlines()
        
        data_lines = [line for line in lines[1:] if line.strip()]
        test_response_times = []
        test_success = 0
        test_errors = 0
        
        for line in data_lines:
            parts = line.split(',')
            if len(parts) > 8:
                try:
                    response_time = float(parts[8].strip('"'))
                    test_response_times.append(response_time)
                    
                    success = parts[2].strip('"')
                    if '200' in success or '201' in success:
                        test_success += 1
                    else:
                        test_errors += 1
                        
                except (ValueError, IndexError):
                    continue
        
        if test_response_times:
            avg_time = sum(test_response_times) / len(test_response_times)
            all_response_times.extend(test_response_times)
            
            summary["results"].append({
                "test_name": test_name,
                "total_requests": test_success + test_errors,
                "successful_requests": test_success,
                "failed_requests": test_errors,
                "error_rate": (test_errors / (test_success + test_errors) * 100) if (test_success + test_errors) > 0 else 0,
                "avg_response_time_ms": round(avg_time, 2),
                "min_response_time_ms": round(min(test_response_times), 2),
                "max_response_time_ms": round(max(test_response_times), 2)
            })
            
            total_requests += test_success + test_errors
            total_errors += test_errors
            
    except Exception as e:
        print(f"Error processing {test_file}: {e}")

# Calculate overall summary
if summary["results"]:
    overall_avg = sum(all_response_times) / len(all_response_times) if all_response_times else 0
    summary["overall_summary"] = {
        "total_requests": total_requests,
        "total_errors": total_errors,
        "overall_error_rate": (total_errors / total_requests * 100) if total_requests > 0 else 0,
        "overall_avg_response_time_ms": round(overall_avg, 2),
        "tests_completed": len(summary["results"])
    }

# Save summary
with open('results/staff_management/performance_summary.json', 'w') as f:
    json.dump(summary, f, indent=2)

print("✅ Performance summary saved to: results/staff_management/performance_summary.json")
print(f"   📊 Total tests run: {summary['overall_summary']['tests_completed']}")
print(f"   📈 Total requests: {summary['overall_summary']['total_requests']}")
print(f"   ⏱️  Overall avg response time: {summary['overall_summary']['overall_avg_response_time_ms']:.2f}ms")
print(f"   📉 Overall error rate: {summary['overall_summary']['overall_error_rate']:.2f}%")
EOF

echo ""
echo "🏨 Staff Management API testing complete!"
echo ""
echo "📚 Recommendations for Analysis:"
echo "   • Focus on employee creation performance under load"
echo "   • Monitor task assignment response times"
echo "   • Check department listing scalability"
echo "   • Analyze concurrent operation handling"
echo "   • Review error rates during peak load"