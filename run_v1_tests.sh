#!/bin/bash
# Hotel AI v1 API Test Execution Script
# Runs comprehensive integration test suite

set -e

echo "🏨 Hotel AI v1 API Integration Test Suite"
echo "========================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test configuration
TEST_DIR="./tests"
RESULTS_DIR="./test_results"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
REPORT_FILE="$RESULTS_DIR/v1_api_test_report_$TIMESTAMP.txt"

# Create results directory
mkdir -p "$RESULTS_DIR"

# Function to run test suite
run_test_suite() {
    local test_name=$1
    local test_file=$2
    local test_args=$3
    
    echo -e "${BLUE}Running $test_name...${NC}"
    echo "=====================================" | tee -a "$REPORT_FILE"
    echo "Test Suite: $test_name" | tee -a "$REPORT_FILE"
    echo "Timestamp: $(date)" | tee -a "$REPORT_FILE"
    echo "=====================================" | tee -a "$REPORT_FILE"
    
    # Start timing
    start_time=$(date +%s)
    
    # Run tests
    if python -m pytest "$test_file" $test_args -v --tb=short --html="$RESULTS_DIR/${test_name}_$TIMESTAMP.html" --self-contained-html 2>&1 | tee -a "$REPORT_FILE"; then
        end_time=$(date +%s)
        duration=$((end_time - start_time))
        echo -e "${GREEN}✅ $test_name PASSED (${duration}s)${NC}" | tee -a "$REPORT_FILE"
        echo "RESULT: PASSED (${duration}s)" >> "$REPORT_FILE"
        return 0
    else
        end_time=$(date +%s)
        duration=$((end_time - start_time))
        echo -e "${RED}❌ $test_name FAILED (${duration}s)${NC}" | tee -a "$REPORT_FILE"
        echo "RESULT: FAILED (${duration}s)" >> "$REPORT_FILE"
        return 1
    fi
}

# Check if application is running
check_app_status() {
    echo -e "${BLUE}Checking application status...${NC}"
    
    if curl -s http://localhost:8000/health > /dev/null; then
        echo -e "${GREEN}✅ Application is running on localhost:8000${NC}"
        return 0
    else
        echo -e "${YELLOW}⚠️  Application not running. Starting test environment...${NC}"
        
        # Start application in background
        cd ai-pms-app
        python main.py > ../"$RESULTS_DIR/app_output_$TIMESTAMP.log" 2>&1 &
        APP_PID=$!
        cd ..
        
        # Wait for app to start
        echo "Waiting for application to start..."
        for i in {1..30}; do
            if curl -s http://localhost:8000/health > /dev/null; then
                echo -e "${GREEN}✅ Application started successfully (PID: $APP_PID)${NC}"
                echo $APP_PID > "$RESULTS_DIR/app_pid.txt"
                return 0
            fi
            sleep 2
        done
        
        echo -e "${RED}❌ Failed to start application${NC}"
        return 1
    fi
}

# Cleanup function
cleanup() {
    echo -e "${BLUE}Cleaning up test environment...${NC}"
    
    if [ -f "$RESULTS_DIR/app_pid.txt" ]; then
        APP_PID=$(cat "$RESULTS_DIR/app_pid.txt")
        if kill -0 "$APP_PID" 2>/dev/null; then
            echo "Stopping application (PID: $APP_PID)..."
            kill "$APP_PID"
            sleep 2
            # Force kill if still running
            if kill -0 "$APP_PID" 2>/dev/null; then
                kill -9 "$APP_PID"
            fi
        fi
    fi
}

# Set up cleanup trap
trap cleanup EXIT

# Initialize report
echo "Hotel AI v1 API Integration Test Report" > "$REPORT_FILE"
echo "======================================" >> "$REPORT_FILE"
echo "Started: $(date)" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

# Check application status
if ! check_app_status; then
    echo -e "${RED}❌ Cannot proceed without running application${NC}"
    exit 1
fi

# Test Suites
echo -e "${BLUE}🧪 Running Test Suites...${NC}"
echo ""

# 1. API Infrastructure Tests
echo -e "${YELLOW}Phase 1: API Infrastructure Tests${NC}"
run_test_suite "API_Infrastructure" "$TEST_DIR/test_v1_api_integration.py::TestV1APIInfrastructure" "-x"

# 2. Database Integration Tests
echo -e "${YELLOW}Phase 2: Database Integration Tests${NC}"
run_test_suite "Database_Integration" "$TEST_DIR/test_v1_database_integration.py" "-x"

# 3. Performance Tests
echo -e "${YELLOW}Phase 3: Performance Tests${NC}"
run_test_suite "Performance_Tests" "$TEST_DIR/test_v1_api_performance.py" "-x"

# 4. OpenAI Compliance Tests
echo -e "${YELLOW}Phase 4: OpenAI Compliance Tests${NC}"
run_test_suite "OpenAI_Compliance" "$TEST_DIR/test_v1_api_integration.py::TestOpenAISpecificationCompliance" "-x"

# 5. Chat Completions Tests
echo -e "${YELLOW}Phase 5: Chat Completions Tests${NC}"
run_test_suite "Chat_Completions" "$TEST_DIR/test_v1_api_integration.py::TestV1ChatCompletions" "-x"

# 6. Model Management Tests
echo -e "${YELLOW}Phase 6: Model Management Tests${NC}"
run_test_suite "Model_Management" "$TEST_DIR/test_v1_api_integration.py::TestV1ModelManagement" "-x"

# 7. Tools Management Tests
echo -e "${YELLOW}Phase 7: Tools Management Tests${NC}"
run_test_suite "Tools_Management" "$TEST_DIR/test_v1_api_integration.py::TestV1ToolsManagement" "-x"

# Generate summary
echo ""
echo -e "${BLUE}📊 Test Summary${NC}"
echo "=============================" | tee -a "$REPORT_FILE"
echo "Test Summary" >> "$REPORT_FILE"
echo "============" >> "$REPORT_FILE"
echo "Completed: $(date)" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

# Count test results
total_tests=0
passed_tests=0
failed_tests=0

if command -v grep >/dev/null 2>&1; then
    # Extract test results from report
    total_tests=$(grep -c "Test Suite:" "$REPORT_FILE" || echo "0")
    passed_tests=$(grep -c "RESULT: PASSED" "$REPORT_FILE" || echo "0")
    failed_tests=$(grep -c "RESULT: FAILED" "$REPORT_FILE" || echo "0")
fi

echo "Total Test Suites: $total_tests" | tee -a "$REPORT_FILE"
echo "Passed: $passed_tests" | tee -a "$REPORT_FILE"
echo "Failed: $failed_tests" | tee -a "$REPORT_FILE"

success_rate=0
if [ "$total_tests" -gt 0 ]; then
    success_rate=$((passed_tests * 100 / total_tests))
fi
echo "Success Rate: ${success_rate}%" | tee -a "$REPORT_FILE"

echo "" >> "$REPORT_FILE"
echo "Files Generated:" >> "$REPORT_FILE"
echo "- Test Report: $REPORT_FILE" >> "$REPORT_FILE"
echo "- HTML Reports: $RESULTS_DIR/*.html" >> "$REPORT_FILE"
echo "- Application Log: $RESULTS_DIR/app_output_$TIMESTAMP.log" >> "$REPORT_FILE"

# Final status
if [ "$success_rate" -ge 80 ]; then
    echo -e "${GREEN}🎉 Overall: EXCELLENT (${success_rate}% success rate)${NC}" | tee -a "$REPORT_FILE"
    echo "Overall Result: EXCELLENT" >> "$REPORT_FILE"
elif [ "$success_rate" -ge 60 ]; then
    echo -e "${YELLOW}⚠️  Overall: GOOD (${success_rate}% success rate)${NC}" | tee -a "$REPORT_FILE"
    echo "Overall Result: GOOD" >> "$REPORT_FILE"
else
    echo -e "${RED}❌ Overall: NEEDS IMPROVEMENT (${success_rate}% success rate)${NC}" | tee -a "$REPORT_FILE"
    echo "Overall Result: NEEDS IMPROVEMENT" >> "$REPORT_FILE"
fi

echo ""
echo -e "${BLUE}📄 Report Location: $REPORT_FILE${NC}"
echo -e "${BLUE}🌐 HTML Reports: $RESULTS_DIR/*.html${NC}"

# Quick health check
echo ""
echo -e "${BLUE}🔍 Final Health Check${NC}"
health_response=$(curl -s http://localhost:8000/health)
if echo "$health_response" | grep -q '"status":"healthy"'; then
    echo -e "${GREEN}✅ Application remains healthy${NC}"
else
    echo -e "${YELLOW}⚠️  Application health degraded${NC}"
fi

echo ""
echo "🏨 Hotel AI v1 API Integration Testing Complete! 🏨"