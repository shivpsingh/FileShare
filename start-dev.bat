@echo off
REM FileShare - Development Startup Script
REM Starts both backend and frontend in development mode

echo.
echo 🚀 Starting FileShare Development Servers
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Python is not installed
    exit /b 1
)

REM Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Node.js is not installed
    exit /b 1
)

REM Setup backend
echo 📦 Setting up backend...
cd backend
if not exist venv (
    echo Creating virtual environment...
    python -m venv .venv
)
call .venv\Scripts\activate
pip install -r requirements.txt -q

REM Setup frontend
echo 📦 Setting up frontend...
cd ..\frontend
if not exist node_modules (
    echo Installing dependencies...
    call npm install
)

echo.
echo ✅ Starting servers...
echo.
echo 🔧 Backend API: http://localhost:5001
echo 🎨 Frontend UI: http://localhost:3000
echo.
echo Press Ctrl+C to stop both servers
echo.

REM Start backend in background
cd ..\backend
call .venv\Scripts\activate
start /B python -m src.app

REM Start frontend (runs in foreground)
cd ..\frontend
call npm run dev

REM When npm exits, kill any remaining Python processes
taskkill /F /IM python.exe /FI "WINDOWTITLE eq FileShare*" >nul 2>&1
