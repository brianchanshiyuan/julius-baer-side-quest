#!/bin/bash
#
# Activate Virtual Environment and Run SonarQube Scan
# ====================================================
#
# This is a convenience script that:
# 1. Finds and activates the project's .venv
# 2. Runs the SonarQube analysis
# 3. Deactivates the venv when done
#
# Usage:
#   ./activate_and_scan.sh
#

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

print_message() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

print_message "$BLUE" "========================================"
print_message "$BLUE" "  Activate venv & Run SonarQube Scan  "
print_message "$BLUE" "========================================"
echo

# Find virtual environment
VENV_PATH=""

# Check in multiple locations
if [ -d ".venv" ]; then
    VENV_PATH=".venv"
elif [ -d "../../.venv" ]; then
    VENV_PATH="../../.venv"
elif [ -d "../.venv" ]; then
    VENV_PATH="../.venv"
fi

if [ -z "$VENV_PATH" ]; then
    print_message "$RED" "✗ No virtual environment found!"
    print_message "$YELLOW" ""
    print_message "$YELLOW" "Please create a virtual environment first:"
    print_message "$YELLOW" "  python -m venv .venv"
    print_message "$YELLOW" "  source .venv/bin/activate"
    print_message "$YELLOW" "  pip install -r requirements.txt"
    exit 1
fi

print_message "$GREEN" "✓ Found virtual environment: $VENV_PATH"
echo

# Activate virtual environment
if [ -f "$VENV_PATH/bin/activate" ]; then
    print_message "$BLUE" "Activating virtual environment..."
    source "$VENV_PATH/bin/activate"
    print_message "$GREEN" "✓ Virtual environment activated"
    echo
    
    # Display Python info
    print_message "$BLUE" "Python environment:"
    print_message "$YELLOW" "  Python: $(which python)"
    print_message "$YELLOW" "  Version: $(python --version)"
    echo
    
    # Run the scan script
    print_message "$BLUE" "Running SonarQube analysis..."
    echo
    ./run_sonar_scan.sh
    
    # Note: The virtual environment will remain active in the current shell
    print_message "$GREEN" ""
    print_message "$GREEN" "✓ Analysis complete!"
    print_message "$YELLOW" "Note: Virtual environment is still active in this shell"
    print_message "$YELLOW" "To deactivate, run: deactivate"
else
    print_message "$RED" "✗ Virtual environment activation script not found!"
    exit 1
fi

