#!/bin/bash

# FileShare Startup Script
# This script makes it easy to start the file sharing server

echo "🚀 Starting FileShare Server..."
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed"
    echo "Please install Python 3.12 or higher"
    exit 1
fi

# Check if Flask is installed
if ! python3 -c "import flask" 2>/dev/null; then
    echo "📦 Installing Flask..."
    pip install flask
    echo ""
fi

# Get local IP address
echo "📡 Network Information:"
echo "   Local access: http://localhost:8000"
if command -v ifconfig &> /dev/null; then
    IP=$(ifconfig | grep "inet " | grep -v 127.0.0.1 | awk '{print $2}' | head -n1)
    if [ ! -z "$IP" ]; then
        echo "   Network access: http://$IP:8000"
    fi
fi
echo ""

# Set default environment variables if not already set
export SHARE_DIR="${SHARE_DIR:-shared}"
export MAX_UPLOAD_MB="${MAX_UPLOAD_MB:-1000}"
export ALLOW_DELETE="${ALLOW_DELETE:-1}"

echo "⚙️  Configuration:"
echo "   Shared folder: $SHARE_DIR"
echo "   Max upload: ${MAX_UPLOAD_MB}MB"
echo "   Delete allowed: $([ "$ALLOW_DELETE" = "1" ] && echo "Yes" || echo "No")"
[ ! -z "$FILESHARE_TOKEN" ] && echo "   Token auth: ✅ Enabled"
echo ""

echo "✅ Server starting..."
echo "   Press Ctrl+C to stop"
echo ""

# Start the server
python3 main.py
