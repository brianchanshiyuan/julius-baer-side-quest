#!/bin/bash
#
# SonarQube Analysis Script for Banking Client
# ==============================================
#
# This script runs code quality analysis using SonarQube Scanner.
# It performs the following steps:
# 1. Runs tests with coverage
# 2. Generates coverage reports in XML format
# 3. Runs SonarQube scanner
#
# Prerequisites:
# - Python 3.8+ installed
# - Dependencies installed (pip install -r requirements.txt)
# - SonarQube Scanner installed (or use Docker)
# - SonarQube server running (local or cloud)
#

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Print colored message
print_message() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

print_message "$BLUE" "========================================"
print_message "$BLUE" "  SonarQube Analysis - Banking Client  "
print_message "$BLUE" "========================================"
echo

# Check if we're in the right directory
if [ ! -f "banking_client.py" ]; then
    print_message "$RED" "Error: banking_client.py not found!"
    print_message "$YELLOW" "Please run this script from the submissions/sjace directory"
    exit 1
fi

# Step 0: Detect and activate virtual environment
print_message "$BLUE" "Step 0: Checking for virtual environment..."

VENV_PATH=""
# Check for .venv in current directory
if [ -d ".venv" ]; then
    VENV_PATH=".venv"
# Check for .venv in parent directory (project root)
elif [ -d "../../.venv" ]; then
    VENV_PATH="../../.venv"
fi

if [ -n "$VENV_PATH" ]; then
    print_message "$GREEN" "✓ Found virtual environment: $VENV_PATH"
    
    # Activate the virtual environment
    if [ -f "$VENV_PATH/bin/activate" ]; then
        source "$VENV_PATH/bin/activate"
        print_message "$GREEN" "✓ Activated virtual environment"
    else
        print_message "$YELLOW" "⚠ Virtual environment found but activation script missing"
    fi
else
    print_message "$YELLOW" "⚠ No virtual environment found"
    print_message "$YELLOW" "  Consider creating one: python -m venv .venv"
fi
echo

# Step 1: Check for uv and install dependencies
print_message "$BLUE" "Step 1: Installing/checking dependencies..."

# Check if uv is installed
if command -v uv &> /dev/null; then
    print_message "$GREEN" "✓ Using uv (fast Python package installer)"
    
    # If we have a venv, use uv with explicit venv
    if [ -n "$VENV_PATH" ]; then
        uv pip install --python "$VENV_PATH/bin/python" -r requirements.txt
    else
        uv pip install -r requirements.txt
    fi
else
    print_message "$YELLOW" "⚠ uv not found, falling back to pip"
    print_message "$YELLOW" "  Install uv for faster package management: curl -LsSf https://astral.sh/uv/install.sh | sh"
    pip install -q -r requirements.txt
fi
echo

# Step 2: Run tests with coverage
print_message "$BLUE" "Step 2: Running tests with coverage..."

# Use uv if available for running pytest
if command -v uv &> /dev/null; then
    uv run pytest \
        --cov=. \
        --cov-report=xml \
        --cov-report=html \
        --cov-report=term \
        --junit-xml=test-results.xml \
        -v
else
    python -m pytest \
        --cov=. \
        --cov-report=xml \
        --cov-report=html \
        --cov-report=term \
        --junit-xml=test-results.xml \
        -v
fi

if [ $? -eq 0 ]; then
    print_message "$GREEN" "✓ Tests passed successfully"
else
    print_message "$RED" "✗ Tests failed"
    print_message "$YELLOW" "Continuing with SonarQube scan anyway..."
fi
echo

# Step 3: Run additional linters
print_message "$BLUE" "Step 3: Running additional linters..."

# Determine if we should use uv run or python -m
RUN_CMD="python -m"
if command -v uv &> /dev/null; then
    RUN_CMD="uv run"
fi

# Flake8 (Python linter)
print_message "$YELLOW" "Running flake8..."
$RUN_CMD flake8 . --max-line-length=100 --exclude=venv,__pycache__,.pytest_cache,build,dist || true

# MyPy (Type checker)
print_message "$YELLOW" "Running mypy..."
$RUN_CMD mypy banking_client.py --ignore-missing-imports || true

# Black (Code formatter check)
print_message "$YELLOW" "Checking code formatting with black..."
$RUN_CMD black --check . --exclude='/(\.git|\.pytest_cache|__pycache__|venv|build|dist)/' || true

echo

# Step 4: Check for sonar-scanner
print_message "$BLUE" "Step 4: Checking for SonarQube Scanner..."

SONAR_SCANNER=""

# Check for sonar-scanner command
if command -v sonar-scanner &> /dev/null; then
    SONAR_SCANNER="sonar-scanner"
    print_message "$GREEN" "✓ Found sonar-scanner: $(which sonar-scanner)"
elif command -v sonar-scanner.bat &> /dev/null; then
    SONAR_SCANNER="sonar-scanner.bat"
    print_message "$GREEN" "✓ Found sonar-scanner.bat"
else
    print_message "$YELLOW" "⚠ sonar-scanner not found in PATH"
    print_message "$YELLOW" "Attempting to use Docker-based scanner..."
    
    # Try Docker
    if command -v docker &> /dev/null; then
        print_message "$GREEN" "✓ Docker found. Will use Docker-based scanner"
        SONAR_SCANNER="docker"
    else
        print_message "$RED" "✗ Neither sonar-scanner nor Docker found"
        print_message "$YELLOW" ""
        print_message "$YELLOW" "Please install SonarQube Scanner:"
        print_message "$YELLOW" "  macOS:   brew install sonar-scanner"
        print_message "$YELLOW" "  Ubuntu:  apt install sonar-scanner"
        print_message "$YELLOW" "  Windows: choco install sonarscanner"
        print_message "$YELLOW" "  Or download from: https://docs.sonarqube.org/latest/analysis/scan/sonarscanner/"
        print_message "$YELLOW" ""
        print_message "$YELLOW" "Alternatively, use Docker:"
        print_message "$YELLOW" "  docker run --rm -v \$(pwd):/usr/src sonarsource/sonar-scanner-cli"
        exit 1
    fi
fi
echo

# Step 5: Run SonarQube Scanner
print_message "$BLUE" "Step 5: Running SonarQube Scanner..."
echo

# Check for SONAR_TOKEN environment variable
if [ -z "$SONAR_TOKEN" ]; then
    print_message "$YELLOW" "⚠ SONAR_TOKEN environment variable not set"
    print_message "$YELLOW" "For SonarCloud or authenticated SonarQube, set:"
    print_message "$YELLOW" "  export SONAR_TOKEN='your-token-here'"
    echo
fi

# Check for SONAR_HOST_URL (default to localhost)
if [ -z "$SONAR_HOST_URL" ]; then
    SONAR_HOST_URL="http://localhost:9000"
    print_message "$YELLOW" "Using default SonarQube server: $SONAR_HOST_URL"
    print_message "$YELLOW" "To use a different server, set: export SONAR_HOST_URL='https://your-server'"
    echo
fi

# Run the scanner
if [ "$SONAR_SCANNER" = "docker" ]; then
    # Docker-based scanner
    print_message "$BLUE" "Running SonarQube Scanner with Docker..."
    docker run --rm \
        -e SONAR_HOST_URL="$SONAR_HOST_URL" \
        -e SONAR_TOKEN="$SONAR_TOKEN" \
        -v "$(pwd):/usr/src" \
        --network host \
        sonarsource/sonar-scanner-cli
else
    # Native scanner
    print_message "$BLUE" "Running SonarQube Scanner (native)..."
    
    SONAR_ARGS=""
    if [ -n "$SONAR_TOKEN" ]; then
        SONAR_ARGS="$SONAR_ARGS -Dsonar.login=$SONAR_TOKEN"
    fi
    if [ -n "$SONAR_HOST_URL" ]; then
        SONAR_ARGS="$SONAR_ARGS -Dsonar.host.url=$SONAR_HOST_URL"
    fi
    
    $SONAR_SCANNER $SONAR_ARGS
fi

if [ $? -eq 0 ]; then
    echo
    print_message "$GREEN" "========================================"
    print_message "$GREEN" "  ✓ SonarQube Analysis Complete!  "
    print_message "$GREEN" "========================================"
    print_message "$GREEN" ""
    print_message "$GREEN" "View results at:"
    print_message "$GREEN" "  $SONAR_HOST_URL/dashboard?id=julius-baer-banking-client"
    print_message "$GREEN" ""
    print_message "$GREEN" "Coverage report (HTML) available at:"
    print_message "$GREEN" "  $(pwd)/htmlcov/index.html"
else
    print_message "$RED" "✗ SonarQube Analysis failed"
    exit 1
fi

