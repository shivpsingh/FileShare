# 📂 FileShare - Modern File Manager

A professional file sharing application with a clean, WinSCP-inspired interface. Built with React frontend and Flask backend for a clean separation of concerns and modern user experience.

## ✨ Features

### 🎨 Modern Interface
- **WinSCP-Inspired Design**: Professional interface for remote file management
- **Modern React UI**: Smooth, responsive interface with component architecture
- **Clean Separation**: Backend API + Frontend client architecture
- **Responsive Design**: Works seamlessly on desktop, tablet, and mobile

### 🚀 Advanced Functionality
- **Drag & Drop Upload**: Simply drag files into the browser
- **Multi-File Upload**: Upload multiple files with progress tracking
- **Directory Navigation**: Browse folders with breadcrumb navigation
- **Batch Operations**: Select multiple files for deletion
- **Real-time Updates**: Instant feedback on all operations
- **File Icons**: Smart icons based on file types
- **Sortable Views**: Organize files by name, type, or size

### 🔒 Security Features
- **Optional Token Authentication**: Protect operations with authentication
- **Path Traversal Protection**: Secure file handling
- **CORS Support**: Configurable cross-origin access
- **Input Validation**: All inputs sanitized and validated

## 🏗️ Architecture

## 🏗️ Architecture

```
FileShare/
├── backend/          # Flask REST API
│   ├── app.py       # Main API server with all endpoints
│   ├── requirements.txt  # Python dependencies
│   └── pyproject.toml    # Python tooling config (Black, isort)
├── frontend/         # React Application
│   ├── src/
│   │   ├── components/    # React components
│   │   │   ├── FilePane.jsx   # Main file browser interface
│   │   │   ├── Header.jsx     # Application header
│   │   │   └── Toolbar.jsx    # Authentication toolbar
│   │   ├── services/      # API client
│   │   │   └── api.js         # Backend API communication
│   │   ├── App.jsx        # Main app component
│   │   ├── App.css        # Application styles
│   │   └── main.jsx       # Entry point
│   ├── package.json       # Node.js dependencies
│   └── vite.config.js     # Vite build configuration
├── shared/          # Default file storage directory
├── docs/            # Additional documentation
│   ├── ARCHITECTURE.md    # Detailed architecture
│   ├── MIGRATION.md       # Migration guide
│   └── QUICKSTART.md      # Quick start guide
├── .env.example     # Backend config template
├── start-dev.sh     # Unix development startup script
├── start-dev.bat    # Windows development startup script
└── README.md        # This file
```

### Architecture Overview

**Backend (Flask)**
- RESTful API design with JSON responses
- Secure file operations with path traversal protection
- Configurable permissions and restrictions
- Optional token-based authentication
- CORS support for cross-origin requests

**Frontend (React + Vite)**
- Modern component-based architecture
- Dynamic API URL detection
- Real-time upload progress tracking
- Responsive and mobile-friendly design
- Drag-and-drop file upload support

**Communication**
- HTTP REST API (JSON)
- FormData for file uploads
- Direct file downloads via URL

## 🚀 Quick Start

### Prerequisites
- Python 3.12 or higher
- Node.js 18 or higher
- npm or yarn

### Installation

#### 1. Clone or Download
```bash
git clone <repository-url>
cd FileShare
```

#### 2. Setup Backend
```bash
cd backend
pip install -r requirements.txt
```

#### 3. Setup Frontend
```bash
cd frontend
npm install
```

### Running the Application

#### Development Mode (Recommended)

**Terminal 1 - Backend:**
```bash
cd backend
python app.py
```
The API will run on `http://localhost:5001`

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```
The UI will run on `http://localhost:3000`

Open `http://localhost:3000` in your browser.

#### Production Build

**Build Frontend:**
```bash
cd frontend
npm run build
```

**Serve Production:**
```bash
cd backend
# Configure Flask to serve the built frontend
python app.py
```

## ⚙️ Configuration

### Backend Configuration

The backend uses environment variables that can be configured via a `.env` file in the root directory.

**Quick Setup:**
1. Copy the example file: `cp .env.example .env`
2. Edit `.env` to customize settings

**Available Options:**
```bash
# Port for the backend API (default: 5001)
PORT=5001

# Directory where files are stored (default: shared)
SHARE_DIR=shared

# Maximum upload size in MB (default: 1000)
MAX_UPLOAD_MB=1000

# Allow file deletion (1=enabled, 0=disabled, default: 1)
ALLOW_DELETE=1

# Allow file rename (1=enabled, 0=disabled, default: 0)
ALLOW_RENAME=0

# Allow file move (1=enabled, 0=disabled, default: 0)
ALLOW_MOVE=0

# Allow file copy (1=enabled, 0=disabled, default: 0)
ALLOW_COPY=0

# Allow showing hidden files (1=visible by default, 0=hidden by default)\n# Users can always toggle from UI. When shown, hidden files appear as restricted with lock icon.\nALLOW_SHOW_HIDDEN=0

# Authentication token (optional, leave empty to disable)
FILESHARE_TOKEN=your-secret-token

# CORS Configuration (default: * for all origins)
# For production, specify exact origins (comma-separated)
CORS_ORIGINS=*
# Example: CORS_ORIGINS=http://localhost:3000,http://192.168.1.100:3000

# Restricted directories (semicolon-separated, optional)
# Files in these directories cannot be modified or deleted
RESTRICTED_DIRS=
# Example: RESTRICTED_DIRS=shared/readonly;shared/protected
```

Alternatively, set environment variables directly:
```bash
export PORT=5001
export SHARE_DIR="/path/to/shared/folder"
export MAX_UPLOAD_MB="500"
export ALLOW_DELETE="1"
export FILESHARE_TOKEN="your-secret-token"
```

### Frontend Configuration

The frontend uses a `.env` file in the `frontend/` directory.

**Quick Setup:**
1. Copy the example: `cp frontend/.env.example frontend/.env`
2. Edit `frontend/.env` to set your API URL

**Configuration:**
```env
# API endpoint (default: http://localhost:5001/api)
VITE_API_URL=http://localhost:5001/api

# For network access, use your server's IP:
# VITE_API_URL=http://192.168.1.100:5001/api
```

## 📖 Usage Guide

### File Management Interface

The interface provides full file management on the server:
- Upload, download, delete, and organize files
- Create folders and navigate directories
- Drag files directly into the interface to upload

### File Operations

#### Uploading Files
1. **Drag & Drop**: Drag files directly into the file pane
2. **Upload Button**: Click "Upload" and select files
3. **Progress**: Watch real-time upload progress

#### Creating Folders
1. Click "New Folder" button in the toolbar
2. Enter folder name
3. Folder appears immediately

#### Navigation
- Click folder names to enter them
- Use breadcrumb navigation at the top
- Click "Home" to return to root

#### Downloading Files
- Click the download icon next to any file
- File downloads to your browser's folder

#### Deleting Files
1. Check boxes next to files/folders
2. Click "Delete" button
3. Confirm deletion

## 🌐 Network Access

### Local Development
- Backend: `http://localhost:5001`
- Frontend: `http://localhost:3000`

### Production/Network Access

**Find Your IP:**
```bash
# macOS/Linux
ifconfig | grep "inet "

# Windows
ipconfig
```

**Access from Other Machines:**
1. Start backend on Machine A with: `python app.py`
2. Note Machine A's IP (e.g., 192.168.1.100)
3. Update frontend `.env`: `VITE_API_URL=http://192.168.1.100:5001/api`
4. Build and serve frontend
5. Access from any machine on the network

## 🛠️ Development

### Backend API Documentation

#### Core Endpoints

**Health Check**
```
GET /api/health
Returns server status and configuration
Response: { status, share_dir, max_upload_mb, allow_delete, allow_rename, 
           allow_move, allow_copy, allow_show_hidden, token_required, ip, port }
```

**File Listing**
```
GET /api/files?path=<path>&show_hidden=<bool>
List files and directories at the specified path
Query Parameters:
  - path: Directory path (optional, default: root)
  - show_hidden: Show hidden files (optional, default: false)
Response: { success, path, files[], parent }
```

**File Upload**
```
POST /api/upload
Content-Type: multipart/form-data
Upload a file to the server
Form Data:
  - file: File to upload (required)
  - path: Destination directory (optional)
  - relative_path: Relative path for folder uploads (optional)
  - token: Auth token if required (optional)
Response: { success, filename, path }
```

**File Download**
```
GET /api/download?path=<path>
Download a file
Query Parameters:
  - path: File path (required)
Returns: File as attachment
```

**Folder Download**
```
GET /api/download-folder?path=<path>
Download a folder as ZIP archive
Query Parameters:
  - path: Folder path (required)
Returns: ZIP file containing folder contents
```

**Create Folder**
```
POST /api/create-folder
Create a new directory
JSON Body: { name, path, token }
Response: { success, name, path }
```

**Delete Items**
```
POST /api/delete
Delete files or folders (requires ALLOW_DELETE=1)
JSON Body: { items[], token }
Response: { success, deleted[], errors[] }
```

**Rename Item**
```
POST /api/rename
Rename a file or folder (requires ALLOW_RENAME=1)
JSON Body: { old_path, new_name, token }
Response: { success, new_path }
```

**Move Items**
```
POST /api/move
Move files/folders to different directory (requires ALLOW_MOVE=1)
JSON Body: { items[], dest_path, token }
Response: { success, moved[], errors[] }
```

**Copy Items**
```
POST /api/copy
Copy files/folders to different directory (requires ALLOW_COPY=1)
JSON Body: { items[], dest_path, token }
Response: { success, copied[], errors[] }
```

### Frontend Components

```
App.jsx          - Main application container
Header.jsx       - Top header with branding
Toolbar.jsx      - Global toolbar
FilePane.jsx     - File explorer component
```

### Tech Stack

**Backend:**
- Flask 3.0
- Flask-CORS
- Python 3.12+

**Frontend:**
- React 18
- Vite (build tool)
- Axios (HTTP client)
- Lucide React (icons)

## 🔒 Security Considerations

### Token Authentication
Enable token auth for secure operations:
```bash
export FILESHARE_TOKEN="your-secure-token"
python backend/app.py
```

Users must provide the token for:
- Uploading files
- Creating folders
- Deleting files
- Renaming files

### Network Security
- Use HTTPS in production with reverse proxy (nginx/Apache)
- Configure firewall rules appropriately
- Consider VPN for remote access
- Enable CORS only for trusted origins

### Best Practices
- Change default ports in production
- Use strong tokens (32+ characters)
- Regularly update dependencies
- Review server logs
- Implement rate limiting for production

## 📦 Deployment

### Docker Deployment (Recommended)

Create `Dockerfile`:
```dockerfile
FROM python:3.12-slim
FROM node:18-alpine AS frontend
# ... build frontend ...
# ... setup backend ...
```

### Manual Deployment
1. Build frontend: `cd frontend && npm run build`
2. Configure Flask to serve static files
3. Use gunicorn/uWSGI for production
4. Setup nginx as reverse proxy
5. Configure SSL certificates

## 🤝 Contributing

Contributions welcome! Areas for improvement:
- File preview functionality
- Batch download (zip)
- File search and filtering
- Transfer queue management
- Keyboard shortcuts
- Theme customization
- Multi-language support

## 📄 License

This project is open source and available for personal and commercial use.

## 🙏 Acknowledgments

- Inspired by WinSCP's excellent file management interface
- Built with React, Flask, and modern web technologies
- Designed for developers who need easy file sharing

---

**Made with ❤️ for seamless file sharing between machines**