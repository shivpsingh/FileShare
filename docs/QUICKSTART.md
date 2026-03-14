# 🚀 Quick Start Guide - FileShare v2.0

## Architecture Overview

FileShare now uses a **modern dual-architecture**:
- **Backend**: Flask REST API (Python) on port 5001
- **Frontend**: React Application (JavaScript) on port 3000
- **WinSCP-like**: Dual-pane interface (local + remote)

## Quick Setup

### One-Command Start (Development)

**macOS/Linux:**
```bash
chmod +x start-dev.sh
./start-dev.sh
```

**Windows:**
```batch
start-dev.bat
```

This automatically:
1. Sets up Python virtual environment
2. Installs backend dependencies
3. Installs frontend dependencies
4. Starts both servers
5. Opens at http://localhost:3000

## Configuration (Optional)

### Environment Variables

Both backend and frontend can be configured using `.env` files:

**Backend Configuration (`.env` in root):**
```bash
# Copy the example file
cp .env.example .env

# Edit .env to customize:
# - PORT (default: 5001)
# - SHARE_DIR (default: shared)
# - MAX_UPLOAD_MB (default: 1000)
# - ALLOW_DELETE (default: 1)
# - FILESHARE_TOKEN (optional authentication)
```

**Frontend Configuration (`frontend/.env`):**
```bash
# Copy the example file
cp frontend/.env.example frontend/.env

# Edit to set your API URL
# Local: http://localhost:5001/api
# Network: http://192.168.1.100:5001/api
```

The default configuration works for local development, so this step is **optional** unless you need custom settings.

## Manual Setup

### Step 1: Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Backend runs on: **http://localhost:5001**

### Step 2: Frontend Setup

Open a **new terminal**:

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on: **http://localhost:3000**

### Step 3: Access the App

Open your browser to: **http://localhost:3000**

## Understanding the Dual-Pane Interface

### Left Pane (Local)
- **Browser Files**: Browse files on your computer
- **Read-Only**: For selecting files to upload
- Click "Browse Files" to select local files

### Right Pane (Remote)
- **Server Files**: Files stored on the server
- **Full Management**: Upload, download, delete, organize
- Drag files here to upload

## Common Tasks

### Upload Files

**Method 1: Drag & Drop**
- Drag files from your desktop into the **right pane**
- Watch upload progress in real-time

**Method 2: Upload Button**
1. Click "Upload" in right pane toolbar
2. Select files
3. Files upload automatically

**Method 3: From Left Pane**
1. Click "Browse Files" in left pane
2. Select files
3. They appear in right pane browser file picker
4. Upload to server from there

### Create Folders
1. Click "New Folder" in right pane
2. Enter folder name
3. Folder created instantly

### Navigate Folders
- Click folder names to open
- Use breadcrumb navigation at top
- Click "Home" to return to root

### Download Files
- Click download icon (⬇️) next to any file
- File downloads to your browser's folder

### Delete Files
1. Check boxes next to items
2. Click "Delete" button
3. Confirm

## Configuration

### Backend Environment Variables

Create `.env` in the **root directory** or set in terminal:

**.env file (recommended):**
```bash
# Copy the example file
cp .env.example .env

# Edit .env with your settings
PORT=5001
SHARE_DIR=shared
MAX_UPLOAD_MB=1000
ALLOW_DELETE=1
FILESHARE_TOKEN=your-secret-token
CORS_ORIGINS=*
```

**Or export directly:**
```bash
export PORT=5001
export SHARE_DIR="shared"
export MAX_UPLOAD_MB="1000"
export ALLOW_DELETE="1"
export FILESHARE_TOKEN="your-secret-token"
export CORS_ORIGINS="*"
```

### Frontend Environment Variables

Create `frontend/.env`:

```bash
# Copy the example file
cp frontend/.env.example frontend/.env

# Backend API URL (change for network access)
VITE_API_URL=http://localhost:5001/api
```

## Network Access (Production)

### Setup for LAN Access

**1. Find Your Server's IP**
```bash
# macOS/Linux
ifconfig | grep "inet "

# Windows
ipconfig
```

**2. Configure Backend**
```bash
cd backend
# Edit app.py if needed (it already listens on 0.0.0.0:5001)
python app.py
```

**3. Configure Frontend**
Edit `frontend/.env`:
```env
VITE_API_URL=http://192.168.1.100:5001/api  # Use your server IP
```

**4. Build Production Frontend**
```bash
cd frontend
npm run build
```

**5. Serve Frontend**
- Use nginx/Apache to serve `frontend/dist`
- Or use Flask to serve static files
- Or deploy to Vercel/Netlify with API proxy

**6. Access from Other Machines**
Open browser to: `http://192.168.1.100:3000`

## Token Authentication

### Enable Auth

```bash
export FILESHARE_TOKEN="my-secret-123"
cd backend
python app.py
```

### Using Token in UI

1. Click "Set Token" button in toolbar
2. Enter your token
3. Token is required for:
   - Uploading files
   - Creating folders
   - Deleting files
   - Renaming files

## Troubleshooting

### Backend Issues

**Port conflict (already in use):**
```bash
# Change port in backend/app.py or set PORT environment variable:
export PORT=5002  # Use any available port
# Or edit backend/app.py if hardcoding is needed
```

**Module not found:**
```bash
cd backend
pip install -r requirements.txt
```

**CORS errors:**
- Check Flask-CORS is installed: `pip install flask-cors`
- Verify frontend is hitting correct API URL
- Check CORS_ORIGINS in `.env` file (default: `*` allows all)
- For production, set specific origins: `CORS_ORIGINS=http://your-domain.com`

### Frontend Issues

**Port 3000 already in use:**
```bash
# Vite will automatically try 3001, 3002, etc.
# Or change in vite.config.js
```

**API connection failed:**
- Ensure backend is running on port 5001
- Check `frontend/.env` has correct URL
- Verify CORS is enabled

**npm install fails:**
```bash
# Clear cache and retry
rm -rf node_modules package-lock.json
npm install
```

### Network Access Issues

**Can't access from another machine:**
1. Check firewall allows ports 5001 and 3000
2. Verify both machines on same network
3. Try pinging server: `ping 192.168.1.100`
4. Check backend `host="0.0.0.0"` (not localhost)

## Development Tips

### Hot Reload
- Frontend: Changes auto-reload (Vite HMR)
- Backend: Restart server after code changes
- Or use `flask run --debug` for auto-reload

### Debugging

**Backend:**
```python
# In backend/app.py
app.run(host="0.0.0.0", port=5001, debug=True)  # Enable debug mode
```

**Frontend:**
```bash
# Check browser console (F12)
# Network tab shows API calls
# Console shows errors
```

### Running Tests
```bash
# Backend (if you add tests)
cd backend
pytest

# Frontend (if you add tests)
cd frontend
npm test
```

## Production Deployment

### Docker (Recommended)

Create `docker-compose.yml`:
```yaml
version: '3.8'
services:
  backend:
    build: ./backend
    ports:
      - "5001:5001"
    volumes:
      - ./shared:/app/shared
    environment:
      - FILESHARE_TOKEN=${TOKEN}
      - PORT=5001
  
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend
```

Run:
```bash
docker-compose up
```

### Traditional Server

**With nginx:**
1. Build frontend: `cd frontend && npm run build`
2. Serve `frontend/dist` with nginx
3. Proxy `/api` to Flask backend
4. Use gunicorn for Flask: `gunicorn -w 4 -b 0.0.0.0:5001 app:app`

## Quick Reference

### Keyboard Shortcuts
- `Space` - Select/deselect file
- `Ctrl/Cmd + A` - Select all
- `Delete` - Delete selected (if enabled)
- `F5` - Refresh file list

### File Type Icons
- 📁 Folders
- 📄 Documents
- 🖼️ Images
- 🎥 Videos
- 🎵 Audio
- 📦 Archives
- 📜 Code files

### Supported Operations
- ✅ Upload (drag-drop or button)
- ✅ Download
- ✅ Delete (if enabled)
- ✅ Create folders
- ✅ Navigate directories
- ✅ Multi-select
- ✅ Token auth

## Getting Help

- Check ../README.md for detailed docs
- Review browser console for errors
- Check backend terminal for API logs
- Open an issue on GitHub

---

**Happy File Sharing! 📂✨**
