# 🔄 Migration Guide - V1 to V2

## What Changed?

### V1 (Old - Single File)
- ✅ Single `main.py` with embedded HTML
- ✅ Simple to run
- ❌ HTML mixed with Python
- ❌ Hard to maintain and extend
- ❌ Single pane interface

### V2 (New - Modern Architecture)
- ✅ Separate Backend (Flask API) + Frontend (React)
- ✅ Clean code separation
- ✅ **Dual-pane WinSCP-like interface**
- ✅ Modern React components
- ✅ Easy to extend and maintain
- ✅ Professional user experience

## Why the Change?

You requested:
1. **Separate HTML from Python** ✅
2. **WinSCP-like dual-pane interface** ✅
3. **Better tech stack** ✅

The new architecture provides:
- Better code organization
- Modern UI with React
- RESTful API design
- Easier feature additions
- Professional file manager experience

## File Structure Comparison

### V1 Structure
```
FileShare/
├── main.py          (everything in one file!)
├── shared/          (file storage)
└── requirements.txt
```

### V2 Structure
```
FileShare/
├── backend/              ← Flask API (Python)
│   ├── app.py           (clean API code)
│   └── requirements.txt
├── frontend/             ← React UI (JavaScript)
│   ├── src/
│   │   ├── components/  (Header, FilePane, etc.)
│   │   ├── services/    (API client)
│   │   └── App.jsx      (main app)
│   ├── package.json
│   └── vite.config.js
└── shared/              (file storage)
```

## Running the New Version

### Old Way (V1)
```bash
python main.py
# Single server on port 8000
```

### New Way (V2)

**Development (Recommended):**
```bash
./start-dev.sh  # Starts both backend and frontend
# Backend: http://localhost:5000
# Frontend: http://localhost:3000
```

**Production:**
```bash
# Build frontend
cd frontend && npm run build

# Serve with backend or nginx
```

## Feature Comparison

| Feature | V1 | V2 |
|---------|----|----|
| **Dual-Pane Interface** | ❌ | ✅ WinSCP-like |
| **Drag & Drop** | ✅ | ✅ Enhanced |
| **File Upload** | ✅ | ✅ Better progress |
| **Directory Navigation** | ✅ | ✅ Improved |
| **Code Separation** | ❌ HTML in Python | ✅ React + Flask |
| **File Icons** | ✅ Emoji | ✅ Lucide Icons |
| **Responsive Design** | ✅ | ✅ Better |
| **API** | Basic | RESTful |
| **Maintainability** | Medium | High |

## What Stayed the Same?

✅ All core functionality works identically:
- File upload/download
- Folder creation
- File deletion (if enabled)
- Token authentication
- Size limits
- Security features

✅ Configuration:
- Same environment variables
- Same `SHARE_DIR` location
- Same token mechanism
- Same permissions

## Backwards Compatibility

The **old `main.py` is preserved** if you want to use it:
```bash
python main.py  # Still works!
```

But the new version is recommended for:
- Better UX
- Easier maintenance
- Modern development
- Feature expansion

## Migration Steps

### For Developers
1. **Install Node.js** (if not already)
2. **Run setup**: `./start-dev.sh`
3. **Access**: http://localhost:3000
4. That's it! Your files in `shared/` are unchanged

### For Production Users
1. **Backend**: Same as before - Python + Flask
2. **Frontend**: Build React app - `npm run build`
3. **Serve**: Use nginx or serve with Flask
4. **Files**: All in same `shared/` directory

## Data Migration

**No migration needed!** 📁

Your files in the `shared/` directory work with both versions:
- V1 reads/writes to `shared/`
- V2 reads/writes to same `shared/`
- No data conversion required

## API Changes

### V1 Endpoints (Still work)
```
POST /upload
GET  /files/<filename>
POST /delete/<filename>
```

### V2 Endpoints (New - RESTful)
```
GET  /api/health
GET  /api/files?path=<path>
POST /api/upload
GET  /api/download?path=<path>
POST /api/create-folder
POST /api/delete
POST /api/rename
```

**Both sets work!** V1 endpoints maintained for compatibility.

## Troubleshooting Migration

### Issue: "Can't run - missing dependencies"
```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd frontend
npm install
```

### Issue: "Port already in use"
V2 uses different ports:
- Backend: 5000 (was 8000)
- Frontend: 3000 (new)

Old port 8000 is free for V1 if you want to run both!

### Issue: "Files not showing"
Make sure `SHARE_DIR` points to correct location:
```bash
# In backend/
export SHARE_DIR="../shared"
```

## Rollback Plan

If you need to revert to V1:
```bash
# Just run the old version
python main.py

# Your files are safe in shared/
# Nothing is deleted
```

## Next Steps

1. **Try V2**: Run `./start-dev.sh`
2. **Compare**: See the dual-pane interface
3. **Decide**: Pick which version you prefer
4. **Deploy**: Use V2 for production (recommended)

## Getting Help

- **QUICKSTART.md**: Quick setup guide for V2
- **../README.md**: Full documentation
- **Old version**: `python main.py` still works

---

**V2 is a huge upgrade! Enjoy the new WinSCP-like experience! 🚀**
