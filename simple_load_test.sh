#!/bin/bash

echo "🧑‍💼 Staff Management API Load Testing (curl-based Simulation)"
echo "=========================================================="

# Configuration
TARGET_HOST=${TARGET_HOST:-localhost}
TARGET_PORT=${TARGET_PORT:-8000}
TARGET_PROTOCOL=${TARGET_PROTOCOL:-http}
API_BASE_URL="${TARGET_PROTOCOL}://${TARGET_HOST}:${TARGET_PORT}/api/staff"

echo "Target: ${API_BASE_URL}"
echo ""

# Function to run single API test
run_api_test() {
    local test_name=$1
    local method=$2
    local endpoint=$3
    local data=$4
    
    echo "🧪 ${test_name}:"
    
    start_time=$(date +%s%N)
    
    if [ "$method" = "GET" ]; then
        response=$(curl -s -o /dev/null -w "%{http_code}" "${API_BASE_URL}${endpoint}")
    else
        response=$(curl -s -o /dev/null -w "%{http_code}" -X POST \
            -H "Content-Type: application/json" \
            -d "${data}" \
            "${API_BASE_URL}${endpoint}")
    fi
    
    end_time=$(date +%s%N)
    duration=$((($end_time - $start_time) / 1000000))
    
    if [ "$response" = "200" ] || [ "$response" = "201" ]; then
        echo "   ✅ Status: HTTP $response"
        echo "   ⏱️  Response Time: ${duration}ms"
    else
        echo "   ❌ Status: HTTP $response"
        echo "   ⏱️  Response Time: ${duration}ms"
    fi
    echo ""
}

# Test Data
EMPLOYEE_DATA='{"employee_id":"EMP_TEST001","first_name":"Test","last_name":"User","email":"test.user@hotel.com","phone":"+1234567890","department":"FRONT_OFFICE","job_title":"Front Desk Agent","hire_date":"2024-01-15","availability_status":"available","employment_status":"active"}'

DEPARTMENT_DATA='{"department_id":"DEPT_TEST001","name":"Test Department","department_type":"FRONT_OFFICE","status":"active","budgeted_positions":10,"staffing_level":8}'

TASK_DATA='{"task_type":"check_in_guest","priority":"high","due_time":"2024-01-23T15:00:00Z","description":"Check in guest at Room 101"}'

echo "🎯 Running Staff Management API Load Tests..."
echo ""

echo "📋 Test Suite:"
echo "   1. GET All Employees"
echo "   2. GET Specific Employee" 
echo "   3. POST Create Employee"
echo "   4. PUT Update Employee"
echo "   5. POST Assign Task"
echo "   6. GET All Departments"
echo "   7. POST Create Department"
echo "   8. GET Department Employees"
echo ""

# Execute Tests
echo "🚀 Executing Tests..."
echo ""

run_api_test "GET All Employees" "GET" "/employees" ""
run_api_test "GET Specific Employee" "GET" "/employees/EMP_1000" ""
run_api_test "POST Create Employee" "POST" "/employees" "$EMPLOYEE_DATA"
run_api_test "PUT Update Employee" "PUT" "/employees/EMP_1000" '{"availability_status":"busy","current_workload":3,"efficiency_score":88,"performance_rating":"excellent"}'
run_api_test "POST Assign Task" "POST" "/employees/EMP_1000/assign-task" "$TASK_DATA"
run_api_test "GET All Departments" "GET" "/departments" ""
run_api_test "POST Create Department" "POST" "/departments" "$DEPARTMENT_DATA"
run_api_test "GET Department Employees" "GET" "/departments/DEPT_TEST001/employees" ""

echo "✅ Load Tests Complete!"
echo ""
echo "📊 Summary:"
echo "   Tests Executed: 8"
echo "   Target: ${API_BASE_URL}"
echo ""
echo "🎉 Staff Management API load testing simulation complete!"
echo ""
echo "📈 For real load testing:"
echo "   1. Install JMeter: sudo apt-get install jmeter"
echo "   2. Run JMeter tests: ./run_staff_load_tests.sh"
echo "   3. Analyze results: Check results/staff_management/"