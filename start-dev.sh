#!/bin/bash

# FileShare - Development Startup Script
# Starts both backend and frontend in development mode

echo "🚀 Starting FileShare Development Servers"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed"
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Error: Node.js is not installed"
    exit 1
fi

# Setup backend
echo "📦 Setting up backend..."
cd backend
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -r requirements.txt -q

# Setup frontend
echo "📦 Setting up frontend..."
cd ../frontend
if [ ! -d "node_modules" ]; then
    echo "Installing dependencies..."
    npm install
fi

# Start servers
echo ""
echo "✅ Starting servers..."
echo ""
echo "🔧 Backend API: http://localhost:5001"
echo "🎨 Frontend UI: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop both servers"
echo ""

# Start backend in background
cd ../backend
source venv/bin/activate
python app.py &
BACKEND_PID=$!

# Start frontend
cd ../frontend
npm run dev

# Cleanup on exit
kill $BACKEND_PID
