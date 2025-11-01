#!/bin/bash
# Test runner script for Modern Banking Client
# This script runs all tests with proper configuration

set -e  # Exit on error

echo "🧪 Modern Banking Client - Test Suite"
echo "======================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if pytest is installed
if ! command -v pytest &> /dev/null; then
    echo -e "${RED}❌ pytest is not installed${NC}"
    echo "Install with: pip install -r requirements.txt"
    exit 1
fi

echo -e "${GREEN}✅ pytest is installed${NC}"
echo ""

# Function to check if API server is running
check_api_server() {
    if curl -s http://localhost:8123/accounts/validate/ACC1000 > /dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

# Parse command line arguments
RUN_UNIT=true
RUN_INTEGRATION=false
RUN_COVERAGE=false
VERBOSE=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --integration|-i)
            RUN_INTEGRATION=true
            shift
            ;;
        --coverage|-c)
            RUN_COVERAGE=true
            shift
            ;;
        --verbose|-v)
            VERBOSE="-vv"
            shift
            ;;
        --all|-a)
            RUN_UNIT=true
            RUN_INTEGRATION=true
            RUN_COVERAGE=true
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --integration, -i    Run integration tests (requires API server)"
            echo "  --coverage, -c       Generate coverage report"
            echo "  --verbose, -v        Verbose output"
            echo "  --all, -a            Run all tests with coverage"
            echo "  --help, -h           Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0                   # Run unit tests only"
            echo "  $0 --integration     # Run unit + integration tests"
            echo "  $0 --all             # Run everything with coverage"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Run unit tests
if [ "$RUN_UNIT" = true ]; then
    echo -e "${YELLOW}📋 Running Unit Tests...${NC}"
    echo "These tests use mocked dependencies and run quickly"
    echo ""
    
    if [ "$RUN_COVERAGE" = true ]; then
        pytest -m unit $VERBOSE --cov=banking_client --cov-report=term-missing
    else
        pytest -m unit $VERBOSE
    fi
    
    UNIT_EXIT_CODE=$?
    
    if [ $UNIT_EXIT_CODE -eq 0 ]; then
        echo ""
        echo -e "${GREEN}✅ Unit tests passed!${NC}"
    else
        echo ""
        echo -e "${RED}❌ Unit tests failed${NC}"
        exit $UNIT_EXIT_CODE
    fi
    echo ""
fi

# Run integration tests
if [ "$RUN_INTEGRATION" = true ]; then
    echo -e "${YELLOW}🔗 Checking API Server...${NC}"
    
    if check_api_server; then
        echo -e "${GREEN}✅ API server is running${NC}"
        echo ""
        echo -e "${YELLOW}📋 Running Integration Tests...${NC}"
        echo "These tests make real API calls"
        echo ""
        
        pytest -m integration $VERBOSE
        
        INTEGRATION_EXIT_CODE=$?
        
        if [ $INTEGRATION_EXIT_CODE -eq 0 ]; then
            echo ""
            echo -e "${GREEN}✅ Integration tests passed!${NC}"
        else
            echo ""
            echo -e "${RED}❌ Integration tests failed${NC}"
            exit $INTEGRATION_EXIT_CODE
        fi
    else
        echo -e "${RED}❌ API server is not running${NC}"
        echo ""
        echo "Start the API server with:"
        echo "  docker run -d -p 8123:8123 singhacksbjb/sidequest-server:latest"
        echo ""
        echo "Or skip integration tests (run unit tests only)"
        exit 1
    fi
    echo ""
fi

# Generate coverage report
if [ "$RUN_COVERAGE" = true ]; then
    echo -e "${YELLOW}📊 Generating Coverage Report...${NC}"
    echo ""
    
    if [ "$RUN_INTEGRATION" = true ]; then
        pytest $VERBOSE --cov=banking_client --cov-report=html --cov-report=term-missing
    else
        pytest -m unit $VERBOSE --cov=banking_client --cov-report=html --cov-report=term-missing
    fi
    
    echo ""
    echo -e "${GREEN}✅ Coverage report generated${NC}"
    echo "View HTML report: open htmlcov/index.html"
    echo ""
fi

# Summary
echo "======================================"
echo -e "${GREEN}🎉 All tests completed successfully!${NC}"
echo "======================================"
echo ""

# Show next steps
if [ "$RUN_INTEGRATION" = false ]; then
    echo "💡 Tip: Run integration tests with: $0 --integration"
fi

if [ "$RUN_COVERAGE" = false ]; then
    echo "💡 Tip: Generate coverage report with: $0 --coverage"
fi

echo ""
echo "For more testing options, see TESTING.md"

