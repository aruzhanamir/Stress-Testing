#!/bin/bash
# Build script for macOS/Linux - Creates standalone executable
# This script packages the stress-testing engine for distribution

echo ""
echo "========================================"
echo "Insurance Risk Stress-Testing Engine"
echo "Building Standalone Executable"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.10+ from python.org or via Homebrew:"
    echo "  brew install python@3.11"
    exit 1
fi

# Check Python version
PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "✓ Python $PYTHON_VERSION detected"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing required packages..."
pip install -q -r requirements.txt

echo "✓ Dependencies installed"
echo ""
echo "Building executable..."
echo ""

# Run PyInstaller
pyinstaller pyinstaller_config.spec --distpath=./dist --buildpath=./build --specpath=.

if [ $? -ne 0 ]; then
    echo ""
    echo "ERROR: Build failed!"
    exit 1
fi

echo ""
echo "========================================"
echo "BUILD SUCCESSFUL"
echo "========================================"
echo ""
echo "Executable location: dist/InsuranceStressTest"
echo ""
echo "Usage:"
echo "  ./dist/InsuranceStressTest --excel data.xlsx --baseline-нмп 1.5 --baseline-нвла 0.8"
echo ""
echo "For help, run:"
echo "  ./dist/InsuranceStressTest --help"
echo ""
