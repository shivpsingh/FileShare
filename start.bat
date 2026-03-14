@echo off
REM FileShare Startup Script for Windows
REM This script makes it easy to start the file sharing server

echo.
echo 🚀 Starting FileShare Server...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Python is not installed
    echo Please install Python 3.12 or higher from python.org
    pause
    exit /b 1
)

REM Check if Flask is installed
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo 📦 Installing Flask...
    pip install flask
    echo.
)

REM Get local IP address
echo 📡 Network Information:
echo    Local access: http://localhost:8000

for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    set IP=%%a
    set IP=!IP:~1!
    echo    Network access: http://!IP!:8000
    goto :found_ip
)
:found_ip

echo.

REM Set default environment variables if not already set
if not defined SHARE_DIR set SHARE_DIR=shared
if not defined MAX_UPLOAD_MB set MAX_UPLOAD_MB=1000
if not defined ALLOW_DELETE set ALLOW_DELETE=1

echo ⚙️  Configuration:
echo    Shared folder: %SHARE_DIR%
echo    Max upload: %MAX_UPLOAD_MB%MB
if "%ALLOW_DELETE%"=="1" (
    echo    Delete allowed: Yes
) else (
    echo    Delete allowed: No
)
if defined FILESHARE_TOKEN echo    Token auth: ✅ Enabled
echo.

echo ✅ Server starting...
echo    Press Ctrl+C to stop
echo.

REM Start the server
python main.py
