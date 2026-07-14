@echo off
REM Build script for Windows - Creates standalone .exe executable
REM This script packages the stress-testing engine for distribution

echo.
echo ========================================
echo Insurance Risk Stress-Testing Engine
echo Building Standalone Executable
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10+ from python.org
    pause
    exit /b 1
)

REM Check if pip dependencies are installed
echo Checking dependencies...
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    pip install -r requirements.txt
) else (
    echo Dependencies already installed
)

echo.
echo Building executable...
echo.

REM Run PyInstaller
pyinstaller pyinstaller_config.spec --distpath=./dist --buildpath=./build --specpath=.

if errorlevel 1 (
    echo.
    echo ERROR: Build failed!
    pause
    exit /b 1
)

echo.
echo ========================================
echo BUILD SUCCESSFUL
echo ========================================
echo.
echo Executable location: dist\InsuranceStressTest.exe
echo.
echo Usage:
echo   InsuranceStressTest.exe --excel data.xlsx --baseline-нмп 1.5 --baseline-нвла 0.8
echo.
echo For help, run:
echo   InsuranceStressTest.exe --help
echo.
pause
