#!/bin/bash

echo "🚀 AI PMS Dynamic API JMeter Test Runner"
echo "=================================="

# Default target - can be overridden via environment variables
TARGET_HOST=${TARGET_HOST:-localhost}
TARGET_PORT=${TARGET_PORT:-8000}
TARGET_PROTOCOL=${TARGET_PROTOCOL:-http}

echo "Target: ${TARGET_PROTOCOL}://${TARGET_HOST}:${TARGET_PORT}"
echo "API Endpoint: /api/dynamic/request"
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
    mkdir -p results
    
    # Run JMeter with the test plan
    jmeter -n -t ${jmx_file} \
           -JTARGET_HOST=${TARGET_HOST} \
           -JTARGET_PORT=${TARGET_PORT} \
           -JTARGET_PROTOCOL=${TARGET_PROTOCOL} \
           -JThreadGroup.num_threads=${thread_count} \
           -JThreadGroup.duration=${duration} \
           -l results/${test_name}_results.jtl \
           -e -o results/${test_name}_results.xml \
           -j results/${test_name}_report.html
    
    # Check if test completed successfully
    if [ $? -eq 0 ]; then
        echo "✅ ${test_name} completed successfully"
        echo "📊 Results saved to results/${test_name}_results.jtl"
        echo "📄 HTML report: results/${test_name}_results.html"
    else
        echo "❌ ${test_name} failed"
        echo "Check logs for details"
    fi
    echo ""
}

# Test configurations
echo "🎯 Running Hotel API Load Tests..."
echo ""

# 1. Light Load Test (10 concurrent users, 5 minutes)
run_jmeter_test "Light Load" 10 300 "dynamic_api_test.jmx"

# 2. Medium Load Test (50 concurrent users, 10 minutes)  
run_jmeter_test "Medium Load" 50 600 "dynamic_api_test.jmx"

# 3. Heavy Load Test (100 concurrent users, 15 minutes)
run_jmeter_test "Heavy Load" 100 900 "dynamic_api_test.jmx"

# 4. Stress Test (200 concurrent users, 5 minutes)
run_jmeter_test "Stress Test" 200 300 "dynamic_api_test.jmx"

# 5. Endurance Test (50 concurrent users, 1 hour)
run_jmeter_test "Endurance Test" 50 3600 "dynamic_api_test.jmx"

echo ""
echo "🎉 All tests completed!"
echo "📊 Results are in the 'results/' directory"
echo "📄 Open HTML reports to view detailed results"
echo "🔍 Check JTL files for raw data analysis"
echo ""

# Optional: Generate combined report
echo "📈 Generating combined performance report..."
jmeter -g results/*.jtl -o results/combined_report.html

echo "✅ Combined report: results/combined_report.html"
echo ""
echo "🏨 AI PMS Dynamic API testing complete!"