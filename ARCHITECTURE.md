# 🏗️ Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     FileShare Application                    │
└─────────────────────────────────────────────────────────────┘

┌──────────────────────┐         ┌──────────────────────┐
│   React Frontend     │◄────────│    Flask Backend     │
│   (Port 3000)        │  HTTP   │    (Port 5001)       │
│                      │  REST   │                      │
│  ┌────────────────┐  │  API    │  ┌────────────────┐  │
│  │  Dual Panes    │  │────────►│  │  File API      │  │
│  │                │  │         │  │                │  │
│  │ Local │ Remote │  │         │  │  Auth Layer    │  │
│  │       │        │  │         │  │                │  │
│  │  [📁] │  [📂]  │  │         │  │  File System   │  │
│  └────────────────┘  │         │  └────────────────┘  │
│                      │         │                      │
│  Drag & Drop         │         │  Path Validation     │
│  File Browser        │         │  CORS Support        │
│  Icons & UI          │         │  Token Auth          │
└──────────────────────┘         └──────────────────────┘
         │                                  │
         │                                  │
         ▼                                  ▼
┌──────────────────────┐         ┌──────────────────────┐
│   User's Browser     │         │   Shared Directory   │
│   (Any Device)       │         │   (File Storage)     │
└──────────────────────┘         └──────────────────────┘
```

## Technology Stack

### Frontend (UI Layer)
```
React 18
├── Vite (Build Tool)
├── Axios (HTTP Client)
├── Lucide React (Icons)
└── CSS Modules

Components:
├── App.jsx           - Main container
├── Header.jsx        - Top branding bar
├── Toolbar.jsx       - Global actions
└── FilePane.jsx      - Dual-pane file explorer
```

### Backend (API Layer)
```
Flask 3.0
├── Flask-CORS        - Cross-origin support
├── Python 3.12+      - Runtime
└── Standard Library  - File operations

API Endpoints:
├── /api/health       - Server status
├── /api/files        - List directory
├── /api/upload       - Upload files
├── /api/download     - Download files
├── /api/create-folder - Create directory
├── /api/delete       - Remove items
└── /api/rename       - Rename items
```

## Data Flow

### File Upload Flow
```
1. User drags file into Right Pane
   │
   ▼
2. Frontend validates file
   │
   ▼
3. FormData created with file + metadata
   │
   ▼
4. POST /api/upload with progress tracking
   │
   ▼
5. Backend validates token (if required)
   │
   ▼
6. Backend checks path security
   │
   ▼
7. File saved to shared/ directory
   │
   ▼
8. Success response sent
   │
   ▼
9. Frontend refreshes file list
   │
   ▼
10. User sees updated files
```

### File Download Flow
```
1. User clicks download button
   │
   ▼
2. Frontend constructs download URL
   │
   ▼
3. GET /api/download?path=...
   │
   ▼
4. Backend validates path security
   │
   ▼
5. File streamed from shared/ directory
   │
   ▼
6. Browser downloads file
```

## Security Layers

```
┌─────────────────────────────────────────┐
│          User Request                    │
└────────────────┬────────────────────────┘
                 │
                 ▼
         ┌───────────────┐
         │ CORS Check    │  ← Block unauthorized origins
         └───────┬───────┘
                 │
                 ▼
         ┌───────────────┐
         │ Token Auth    │  ← Verify auth token (if enabled)
         └───────┬───────┘
                 │
                 ▼
         ┌───────────────┐
         │ Path Security │  ← Prevent directory traversal
         └───────┬───────┘
                 │
                 ▼
         ┌───────────────┐
         │ File Ops      │  ← Execute safe operations
         └───────────────┘
```

## Component Hierarchy

```
App
├── Header
│   ├── Logo & Title
│   └── Server Info
│
├── Toolbar
│   ├── Token Button
│   └── Info Display
│
└── Main Content
    ├── FilePane (Left - Local)
    │   ├── Breadcrumb Navigation
    │   ├── File Browser Button
    │   └── Local File Display
    │
    ├── Divider (Resizable)
    │
    └── FilePane (Right - Remote)
        ├── Breadcrumb Navigation
        ├── Toolbar (Upload, New Folder, etc.)
        ├── File List Table
        │   ├── Checkboxes
        │   ├── File Icons
        │   ├── File Names
        │   └── Action Buttons
        └── Drag & Drop Zone
```

## API Communication

### Request Format
```javascript
// Upload
POST /api/upload
Content-Type: multipart/form-data
Body: {
  file: <binary>,
  path: "folder/subfolder",
  token: "secret123" (if auth enabled)
}

// Create Folder
POST /api/create-folder
Content-Type: application/json
Body: {
  name: "new-folder",
  path: "parent/path",
  token: "secret123"
}
```

### Response Format
```javascript
// Success
{
  "success": true,
  "files": [...],
  "path": "current/path"
}

// Error
{
  "success": false,
  "error": "Error message",
  "code": 400
}
```

## File Storage Structure

```
shared/                    ← Root shared directory
├── documents/
│   ├── report.pdf
│   └── notes.txt
├── images/
│   ├── photo.jpg
│   └── screenshot.png
├── projects/
│   └── code/
│       ├── app.py
│       └── config.json
└── important.xlsx
```

## Deployment Architecture

### Development
```
Local Machine
├── Terminal 1: Backend (Python)
│   └── http://localhost:5001
│
└── Terminal 2: Frontend (Vite Dev Server)
    └── http://localhost:3000
        └── Proxies /api → localhost:5001
```

### Production
```
Server
├── Backend (Gunicorn/uWSGI)
│   └── Port 5001 (internal)
│
├── Frontend (Static Files)
│   └── Nginx serves dist/
│
└── Nginx (Reverse Proxy)
    ├── Port 80/443 → Frontend
    └── /api → Backend (proxy_pass)
```

## Network Flow

### Same Machine
```
Browser → localhost:3000 (Frontend)
             │
             └─► localhost:5001 (Backend API)
                     │
                     └─► shared/ (Storage)
```

### Network (LAN)
```
Machine B → 192.168.1.100:3000 (Frontend)
                │
                └─► 192.168.1.100:5001 (Backend API)
                        │
                        └─► shared/ on Machine A
```

## State Management

```
React Component State
├── App Level
│   ├── config (server configuration)
│   ├── token (auth token)
│   └── paths (left & right pane paths)
│
└── FilePane Level
    ├── files (array of file objects)
    ├── loading (boolean)
    ├── error (error message)
    ├── selected (Set of selected files)
    └── dragOver (boolean)
```

## Performance Considerations

### Frontend
- **Lazy Loading**: Components load on demand
- **Virtual Scrolling**: For large file lists (future)
- **Debouncing**: Search and filter operations
- **Caching**: File list caching with React state

### Backend
- **Streaming**: Large files streamed, not loaded in memory
- **Path Caching**: Directory listings cached (future)
- **Async I/O**: Non-blocking file operations
- **Size Limits**: Configurable max upload size

## Error Handling

```
Error Occurs
    │
    ▼
Backend Catches Error
    │
    ├─► 400: Bad Request → Invalid input
    ├─► 401: Unauthorized → Bad/missing token
    ├─► 403: Forbidden → Access denied
    ├─► 404: Not Found → File/dir missing
    ├─► 413: Payload Too Large → File too big
    └─► 500: Server Error → Unexpected error
    │
    ▼
JSON Error Response
    │
    ▼
Frontend Catches
    │
    ├─► Display error message
    ├─► Log to console
    └─► Allow retry
```

## Browser Compatibility

```
✅ Chrome/Edge (90+)
✅ Firefox (88+)
✅ Safari (14+)
✅ Mobile browsers
   ├─ iOS Safari
   └─ Chrome Mobile
```

## Future Enhancements

```
Planned Features:
├── File preview (images, PDFs)
├── Drag between panes
├── File search/filter
├── Transfer queue
├── Batch download (zip)
├── File versioning
├── Share links
└── Collaborative features
```

---

**This architecture provides a solid foundation for a modern, scalable file sharing application!**
