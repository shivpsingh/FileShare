import os
from pathlib import Path
from flask import (
    Flask,
    request,
    redirect,
    url_for,
    send_from_directory,
    abort,
    render_template_string,
    jsonify,
)
from werkzeug.utils import secure_filename
import mimetypes

# ====== Config ======
SHARE_DIR = Path(os.environ.get("SHARE_DIR", "shared")).resolve()
MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "1000"))  # adjust if needed
ALLOW_DELETE = os.environ.get("ALLOW_DELETE", "1") == "1"

# Optional simple auth (set env var FILESHARE_TOKEN to require it)
TOKEN = os.environ.get("FILESHARE_TOKEN", "")  # e.g. "mysecret"
# ====================

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

SHARE_DIR.mkdir(parents=True, exist_ok=True)

HTML = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>FileShare - WinSCP-like Interface</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { 
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
      background: #f5f5f5; 
      color: #333;
      height: 100vh;
      display: flex;
      flex-direction: column;
    }
    
    /* Header */
    .header {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white;
      padding: 16px 24px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.1);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .header h1 { font-size: 24px; font-weight: 600; }
    .header-info { font-size: 13px; opacity: 0.9; }
    
    /* Toolbar */
    .toolbar {
      background: white;
      padding: 12px 24px;
      border-bottom: 1px solid #e0e0e0;
      display: flex;
      gap: 12px;
      align-items: center;
      flex-wrap: wrap;
    }
    .btn {
      padding: 8px 16px;
      border-radius: 6px;
      border: 1px solid #ddd;
      background: white;
      cursor: pointer;
      font-size: 14px;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.2s;
      font-family: inherit;
      color: #333;
      text-decoration: none;
    }
    .btn:hover { background: #f5f5f5; border-color: #999; }
    .btn-primary {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      border-color: #667eea;
      color: white;
    }
    .btn-primary:hover { transform: translateY(-1px); box-shadow: 0 4px 8px rgba(102,126,234,0.3); }
    .btn-danger { color: #d32f2f; }
    .btn-danger:hover { background: #ffebee; border-color: #d32f2f; }
    
    /* Main Content */
    .container {
      flex: 1;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      padding: 24px;
      gap: 16px;
    }
    
    /* Breadcrumb */
    .breadcrumb {
      background: white;
      padding: 12px 16px;
      border-radius: 8px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.1);
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 14px;
    }
    .breadcrumb a {
      color: #667eea;
      text-decoration: none;
      padding: 4px 8px;
      border-radius: 4px;
      transition: background 0.2s;
    }
    .breadcrumb a:hover { background: #f0f0f0; }
    .breadcrumb span { color: #999; }
    
    /* File Explorer */
    .explorer {
      flex: 1;
      background: white;
      border-radius: 8px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.08);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    
    /* Drop Zone */
    .drop-zone {
      border: 3px dashed #ddd;
      border-radius: 8px;
      padding: 40px;
      text-align: center;
      margin: 16px;
      transition: all 0.3s;
      background: #fafafa;
    }
    .drop-zone.drag-over {
      border-color: #667eea;
      background: #f0f4ff;
      transform: scale(1.02);
    }
    .drop-zone-icon { font-size: 48px; margin-bottom: 12px; opacity: 0.5; }
    .drop-zone-text { color: #666; font-size: 16px; margin-bottom: 8px; }
    .drop-zone-hint { color: #999; font-size: 13px; }
    
    /* File List */
    .file-list {
      flex: 1;
      overflow-y: auto;
    }
    .file-table {
      width: 100%;
      border-collapse: collapse;
    }
    .file-table thead {
      background: #f8f8f8;
      position: sticky;
      top: 0;
      z-index: 10;
    }
    .file-table th {
      padding: 12px 16px;
      text-align: left;
      font-weight: 600;
      font-size: 13px;
      color: #666;
      border-bottom: 2px solid #e0e0e0;
      cursor: pointer;
      user-select: none;
    }
    .file-table th:hover { background: #f0f0f0; }
    .file-table td {
      padding: 12px 16px;
      border-bottom: 1px solid #f0f0f0;
      font-size: 14px;
    }
    .file-row {
      transition: background 0.2s;
      cursor: pointer;
    }
    .file-row:hover { background: #f8f9fa; }
    .file-row.selected { background: #e3f2fd; }
    
    .file-icon {
      width: 24px;
      height: 24px;
      display: inline-block;
      margin-right: 8px;
      vertical-align: middle;
      font-size: 20px;
    }
    .file-name {
      display: flex;
      align-items: center;
      font-weight: 500;
    }
    .file-type { color: #999; font-size: 12px; text-transform: uppercase; }
    
    /* Progress */
    .upload-progress {
      position: fixed;
      bottom: 24px;
      right: 24px;
      background: white;
      border-radius: 8px;
      box-shadow: 0 4px 16px rgba(0,0,0,0.2);
      padding: 16px;
      min-width: 320px;
      max-width: 400px;
      z-index: 1000;
      display: none;
    }
    .upload-progress.active { display: block; }
    .progress-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
    }
    .progress-title { font-weight: 600; font-size: 14px; }
    .progress-close {
      background: none;
      border: none;
      font-size: 20px;
      cursor: pointer;
      color: #999;
      padding: 0;
      width: 24px;
      height: 24px;
    }
    .progress-bar-bg {
      height: 8px;
      background: #e0e0e0;
      border-radius: 4px;
      overflow: hidden;
      margin-bottom: 8px;
    }
    .progress-bar {
      height: 100%;
      background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
      transition: width 0.3s;
      border-radius: 4px;
    }
    .progress-text { font-size: 12px; color: #666; }
    
    /* Modal */
    .modal {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      background: rgba(0,0,0,0.5);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 2000;
    }
    .modal.active { display: flex; }
    .modal-content {
      background: white;
      border-radius: 12px;
      padding: 24px;
      min-width: 400px;
      max-width: 500px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    }
    .modal-header {
      font-size: 18px;
      font-weight: 600;
      margin-bottom: 16px;
    }
    .modal-body { margin-bottom: 20px; }
    .modal-footer {
      display: flex;
      gap: 12px;
      justify-content: flex-end;
    }
    .form-group {
      margin-bottom: 16px;
    }
    .form-label {
      display: block;
      margin-bottom: 6px;
      font-weight: 500;
      font-size: 14px;
    }
    .form-input {
      width: 100%;
      padding: 10px 12px;
      border: 1px solid #ddd;
      border-radius: 6px;
      font-size: 14px;
      font-family: inherit;
    }
    .form-input:focus {
      outline: none;
      border-color: #667eea;
      box-shadow: 0 0 0 3px rgba(102,126,234,0.1);
    }
    
    /* Empty State */
    .empty-state {
      text-align: center;
      padding: 60px 20px;
      color: #999;
    }
    .empty-state-icon { font-size: 64px; margin-bottom: 16px; opacity: 0.3; }
    .empty-state-text { font-size: 16px; }
    
    /* Utilities */
    .hidden { display: none !important; }
    .text-muted { color: #999; }
    input[type="file"] { display: none; }
    
    /* Responsive */
    @media (max-width: 768px) {
      .toolbar { padding: 8px 16px; }
      .container { padding: 12px; }
      .file-table th, .file-table td { padding: 8px 12px; }
      .modal-content { min-width: 90%; margin: 20px; }
    }
  </style>
</head>
<body>
  <div class="header">
    <div>
      <h1>📂 FileShare</h1>
      <div class="header-info">WinSCP-like File Manager</div>
    </div>
    <div class="header-info">
      <span id="connectionInfo">Server: {{ share_dir }}</span>
    </div>
  </div>
  
  <div class="toolbar">
    <button class="btn btn-primary" onclick="document.getElementById('fileInput').click()">
      📤 Upload Files
    </button>
    <button class="btn" onclick="showCreateFolderModal()">
      📁 New Folder
    </button>
    <button class="btn" onclick="refreshFiles()">
      🔄 Refresh
    </button>
    {% if allow_delete %}
    <button class="btn btn-danger" onclick="deleteSelected()" id="deleteBtn" style="display:none;">
      🗑️ Delete
    </button>
    {% endif %}
    <div style="flex: 1;"></div>
    <span class="text-muted" style="font-size: 13px;">Max: {{ max_mb }} MB</span>
  </div>
  
  <div class="container">
    <div class="breadcrumb" id="breadcrumb">
      <span>📍</span>
      <a href="#" onclick="navigateTo(''); return false;">Home</a>
    </div>
    
    <div class="explorer">
      <div class="drop-zone" id="dropZone">
        <div class="drop-zone-icon">📥</div>
        <div class="drop-zone-text">Drag & Drop Files Here</div>
        <div class="drop-zone-hint">or click "Upload Files" button above</div>
      </div>
      
      <div class="file-list" id="fileList" style="display: none;">
        <table class="file-table">
          <thead>
            <tr>
              <th style="width: 40px;">
                <input type="checkbox" id="selectAll" onchange="toggleSelectAll()">
              </th>
              <th onclick="sortBy('name')">Name</th>
              <th onclick="sortBy('type')" style="width: 100px;">Type</th>
              <th onclick="sortBy('size')" style="width: 120px;">Size</th>
              <th style="width: 200px;">Actions</th>
            </tr>
          </thead>
          <tbody id="fileTableBody">
          </tbody>
        </table>
      </div>
      
      <div class="empty-state" id="emptyState" style="display: none;">
        <div class="empty-state-icon">📭</div>
        <div class="empty-state-text">No files in this directory</div>
      </div>
    </div>
  </div>
  
  <div class="upload-progress" id="uploadProgress">
    <div class="progress-header">
      <div class="progress-title">Uploading...</div>
      <button class="progress-close" onclick="closeProgress()">×</button>
    </div>
    <div class="progress-bar-bg">
      <div class="progress-bar" id="progressBar"></div>
    </div>
    <div class="progress-text" id="progressText">0% - Preparing...</div>
  </div>
  
  <!-- Create Folder Modal -->
  <div class="modal" id="createFolderModal">
    <div class="modal-content">
      <div class="modal-header">Create New Folder</div>
      <div class="modal-body">
        <div class="form-group">
          <label class="form-label">Folder Name</label>
          <input type="text" class="form-input" id="folderNameInput" placeholder="Enter folder name">
        </div>
        {% if token_required %}
        <div class="form-group">
          <label class="form-label">Token</label>
          <input type="password" class="form-input" id="tokenInput" placeholder="Enter token">
        </div>
        {% endif %}
      </div>
      <div class="modal-footer">
        <button class="btn" onclick="hideCreateFolderModal()">Cancel</button>
        <button class="btn btn-primary" onclick="createFolder()">Create</button>
      </div>
    </div>
  </div>
  
  <input type="file" id="fileInput" multiple onchange="handleFileSelect(event)">
  
  <script>
    let currentPath = '';
    let files = [];
    let selectedFiles = new Set();
    const tokenRequired = {{ 'true' if token_required else 'false' }};
    
    // Initialize
    document.addEventListener('DOMContentLoaded', function() {
      loadFiles();
      setupDragDrop();
    });
    
    // Drag and Drop
    function setupDragDrop() {
      const dropZone = document.getElementById('dropZone');
      const fileList = document.getElementById('fileList');
      
      [dropZone, fileList].forEach(element => {
        element.addEventListener('dragover', (e) => {
          e.preventDefault();
          dropZone.classList.add('drag-over');
        });
        
        element.addEventListener('dragleave', (e) => {
          e.preventDefault();
          dropZone.classList.remove('drag-over');
        });
        
        element.addEventListener('drop', (e) => {
          e.preventDefault();
          dropZone.classList.remove('drag-over');
          const files = Array.from(e.dataTransfer.files);
          if (files.length > 0) {
            uploadFiles(files);
          }
        });
      });
    }
    
    // Load files
    async function loadFiles() {
      try {
        const response = await fetch(`/api/files?path=${encodeURIComponent(currentPath)}`);
        const data = await response.json();
        files = data.files || [];
        updateBreadcrumb();
        renderFiles();
      } catch (error) {
        console.error('Error loading files:', error);
        alert('Error loading files');
      }
    }
    
    function updateBreadcrumb() {
      const breadcrumb = document.getElementById('breadcrumb');
      let html = '<span>📍</span><a href="#" onclick="navigateTo(\\'\\'); return false;">Home</a>';
      
      if (currentPath) {
        const parts = currentPath.split('/').filter(p => p);
        let path = '';
        parts.forEach((part, i) => {
          path += part;
          html += ` <span>/</span> <a href="#" onclick="navigateTo('${path}'); return false;">${part}</a>`;
          if (i < parts.length - 1) path += '/';
        });
      }
      
      breadcrumb.innerHTML = html;
    }
    
    function renderFiles() {
      const fileList = document.getElementById('fileList');
      const dropZone = document.getElementById('dropZone');
      const emptyState = document.getElementById('emptyState');
      const tbody = document.getElementById('fileTableBody');
      
      if (files.length === 0) {
        fileList.style.display = 'none';
        dropZone.style.display = 'block';
        emptyState.style.display = 'none';
      } else {
        fileList.style.display = 'block';
        dropZone.style.display = 'none';
        emptyState.style.display = 'none';
        
        tbody.innerHTML = files.map(file => {
          const icon = file.is_dir ? '📁' : getFileIcon(file.name);
          const typeText = file.is_dir ? 'Folder' : (file.type || 'File');
          const sizeText = file.is_dir ? '--' : file.size_h;
          const nameDisplay = file.is_dir ? `<strong>${file.name}</strong>` : file.name;
          
          return `
            <tr class="file-row" data-name="${file.name}" data-is-dir="${file.is_dir}">
              <td>
                <input type="checkbox" class="file-checkbox" value="${file.name}" 
                  onchange="updateSelection()" ${file.is_dir ? '' : ''}>
              </td>
              <td onclick="handleFileClick('${file.name}', ${file.is_dir})">
                <div class="file-name">
                  <span class="file-icon">${icon}</span>
                  ${nameDisplay}
                </div>
              </td>
              <td class="file-type">${typeText}</td>
              <td>${sizeText}</td>
              <td>
                ${file.is_dir ? 
                  '<button class="btn" onclick="navigateTo(\\'' + (currentPath ? currentPath + '/' : '') + file.name + '\\'); event.stopPropagation();">Open</button>' :
                  '<a href="/api/download?path=' + encodeURIComponent((currentPath ? currentPath + '/' : '') + file.name) + '" class="btn" onclick="event.stopPropagation()">⬇️ Download</a>'
                }
              </td>
            </tr>
          `;
        }).join('');
      }
      
      selectedFiles.clear();
      updateSelection();
    }
    
    function getFileIcon(filename) {
      const ext = filename.split('.').pop().toLowerCase();
      const iconMap = {
        'pdf': '📄', 'doc': '📝', 'docx': '📝', 'txt': '📝',
        'xls': '📊', 'xlsx': '📊', 'csv': '📊',
        'jpg': '🖼️', 'jpeg': '🖼️', 'png': '🖼️', 'gif': '🖼️', 'svg': '🖼️',
        'mp4': '🎥', 'avi': '🎥', 'mov': '🎥',
        'mp3': '🎵', 'wav': '🎵',
        'zip': '📦', 'rar': '📦', 'tar': '📦', 'gz': '📦',
        'js': '📜', 'py': '📜', 'java': '📜', 'cpp': '📜', 'html': '📜', 'css': '📜'
      };
      return iconMap[ext] || '📄';
    }
    
    function handleFileClick(name, isDir) {
      if (isDir) {
        navigateTo((currentPath ? currentPath + '/' : '') + name);
      }
    }
    
    function navigateTo(path) {
      currentPath = path;
      loadFiles();
    }
    
    function refreshFiles() {
      loadFiles();
    }
    
    // Selection
    function toggleSelectAll() {
      const selectAll = document.getElementById('selectAll');
      const checkboxes = document.querySelectorAll('.file-checkbox');
      checkboxes.forEach(cb => {
        cb.checked = selectAll.checked;
      });
      updateSelection();
    }
    
    function updateSelection() {
      const checkboxes = document.querySelectorAll('.file-checkbox:checked');
      selectedFiles = new Set(Array.from(checkboxes).map(cb => cb.value));
      const deleteBtn = document.getElementById('deleteBtn');
      if (deleteBtn) {
        deleteBtn.style.display = selectedFiles.size > 0 ? 'inline-flex' : 'none';
      }
    }
    
    // Upload
    function handleFileSelect(event) {
      const files = Array.from(event.target.files);
      if (files.length > 0) {
        uploadFiles(files);
      }
      event.target.value = ''; // Reset input
    }
    
    async function uploadFiles(fileList) {
      const token = tokenRequired ? prompt('Enter token:') : '';
      if (tokenRequired && !token) return;
      
      const progressDiv = document.getElementById('uploadProgress');
      const progressBar = document.getElementById('progressBar');
      const progressText = document.getElementById('progressText');
      
      progressDiv.classList.add('active');
      
      for (let i = 0; i < fileList.length; i++) {
        const file = fileList[i];
        const formData = new FormData();
        formData.append('file', file);
        formData.append('path', currentPath);
        if (tokenRequired) formData.append('token', token);
        
        try {
          const xhr = new XMLHttpRequest();
          
          xhr.upload.addEventListener('progress', (e) => {
            if (e.lengthComputable) {
              const percent = Math.round((e.loaded / e.total) * 100);
              progressBar.style.width = percent + '%';
              progressText.textContent = `${percent}% - Uploading ${file.name} (${i + 1}/${fileList.length})`;
            }
          });
          
          xhr.addEventListener('load', () => {
            if (xhr.status === 200) {
              if (i === fileList.length - 1) {
                progressText.textContent = '✓ Upload complete!';
                setTimeout(() => {
                  closeProgress();
                  loadFiles();
                }, 1000);
              }
            } else {
              alert('Upload failed: ' + xhr.responseText);
              closeProgress();
            }
          });
          
          xhr.addEventListener('error', () => {
            alert('Upload error');
            closeProgress();
          });
          
          xhr.open('POST', '/api/upload');
          xhr.send(formData);
          
          await new Promise(resolve => xhr.addEventListener('loadend', resolve));
        } catch (error) {
          console.error('Upload error:', error);
          alert('Upload failed');
          closeProgress();
        }
      }
    }
    
    function closeProgress() {
      const progressDiv = document.getElementById('uploadProgress');
      progressDiv.classList.remove('active');
      document.getElementById('progressBar').style.width = '0%';
    }
    
    // Create Folder
    function showCreateFolderModal() {
      document.getElementById('createFolderModal').classList.add('active');
      document.getElementById('folderNameInput').value = '';
      document.getElementById('folderNameInput').focus();
    }
    
    function hideCreateFolderModal() {
      document.getElementById('createFolderModal').classList.remove('active');
    }
    
    async function createFolder() {
      const name = document.getElementById('folderNameInput').value.trim();
      if (!name) {
        alert('Please enter a folder name');
        return;
      }
      
      const token = tokenRequired ? document.getElementById('tokenInput').value : '';
      if (tokenRequired && !token) {
        alert('Please enter token');
        return;
      }
      
      try {
        const response = await fetch('/api/create-folder', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name, path: currentPath, token })
        });
        
        if (response.ok) {
          hideCreateFolderModal();
          loadFiles();
        } else {
          const error = await response.text();
          alert('Error: ' + error);
        }
      } catch (error) {
        console.error('Error:', error);
        alert('Failed to create folder');
      }
    }
    
    // Delete
    async function deleteSelected() {
      if (selectedFiles.size === 0) return;
      
      if (!confirm(`Delete ${selectedFiles.size} item(s)?`)) return;
      
      const token = tokenRequired ? prompt('Enter token:') : '';
      if (tokenRequired && !token) return;
      
      try {
        const items = Array.from(selectedFiles);
        const response = await fetch('/api/delete', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ 
            items: items.map(name => (currentPath ? currentPath + '/' : '') + name),
            token 
          })
        });
        
        if (response.ok) {
          loadFiles();
        } else {
          const error = await response.text();
          alert('Error: ' + error);
        }
      } catch (error) {
        console.error('Error:', error);
        alert('Failed to delete items');
      }
    }
    
    // Sort (basic implementation)
    let sortColumn = 'name';
    let sortAscending = true;
    
    function sortBy(column) {
      if (sortColumn === column) {
        sortAscending = !sortAscending;
      } else {
        sortColumn = column;
        sortAscending = true;
      }
      
      files.sort((a, b) => {
        // Directories first
        if (a.is_dir !== b.is_dir) return a.is_dir ? -1 : 1;
        
        let aVal = a[column] || '';
        let bVal = b[column] || '';
        
        if (column === 'size') {
          aVal = a.size || 0;
          bVal = b.size || 0;
        }
        
        return sortAscending ? 
          (aVal > bVal ? 1 : -1) :
          (aVal < bVal ? 1 : -1);
      });
      
      renderFiles();
    }
  </script>
</body>
</html>
"""


def require_token(form_token: str) -> None:
    if TOKEN and form_token != TOKEN:
        abort(401, description="Unauthorized (bad or missing token).")


def safe_path(subpath: str) -> Path:
    """Validates and returns a safe path within SHARE_DIR."""
    if not subpath:
        return SHARE_DIR
    
    # Resolve the path and ensure it's within SHARE_DIR
    full_path = (SHARE_DIR / subpath).resolve()
    
    # Security check: ensure the path is within SHARE_DIR
    try:
        full_path.relative_to(SHARE_DIR)
    except ValueError:
        abort(403, description="Access denied: path outside shared directory")
    
    return full_path


def safe_filename(name: str) -> str:
    # Prevent path traversal (e.g., ../../etc/passwd)
    # Only allow base name, no directories
    base = os.path.basename(name)
    if base != name or base in ("", ".", "..") or "/" in name or "\\" in name:
        abort(400, description="Invalid filename.")
    return base


def human_size(n: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    f = float(n)
    for u in units:
        if f < 1024 or u == units[-1]:
            return f"{f:.1f} {u}" if u != "B" else f"{int(f)} {u}"
        f /= 1024


def get_file_type(path: Path) -> str:
    """Get human-readable file type."""
    if path.is_dir():
        return "Folder"
    
    mime_type, _ = mimetypes.guess_type(str(path))
    if mime_type:
        return mime_type.split('/')[0].capitalize()
    
    ext = path.suffix[1:].upper() if path.suffix else "File"
    return ext if ext else "File"


def list_directory(dir_path: Path) -> list:
    """List all files and folders in a directory."""
    items = []
    
    try:
        for p in sorted(dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            is_dir = p.is_dir()
            size = 0 if is_dir else p.stat().st_size
            
            items.append({
                "name": p.name,
                "is_dir": is_dir,
                "size": size,
                "size_h": human_size(size),
                "type": get_file_type(p),
            })
    except Exception as e:
        print(f"Error listing directory: {e}")
    
    return items


@app.route("/", methods=["GET"])
def index():
    """Serve the main UI."""
    return render_template_string(
        HTML,
        share_dir=str(SHARE_DIR),
        max_mb=MAX_UPLOAD_MB,
        allow_delete=ALLOW_DELETE,
        token_required=bool(TOKEN),
    )


@app.route("/api/files", methods=["GET"])
def api_list_files():
    """API endpoint to list files in a directory."""
    subpath = request.args.get("path", "").strip()
    dir_path = safe_path(subpath)
    
    if not dir_path.exists():
        return jsonify({"error": "Directory not found"}), 404
    
    if not dir_path.is_dir():
        return jsonify({"error": "Not a directory"}), 400
    
    files = list_directory(dir_path)
    return jsonify({"files": files, "path": subpath})


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """API endpoint to upload a file."""
    require_token(request.form.get("token", ""))
    
    f = request.files.get("file")
    if not f or not f.filename:
        abort(400, description="No file provided.")
    
    subpath = request.form.get("path", "").strip()
    target_dir = safe_path(subpath)
    
    if not target_dir.exists():
        target_dir.mkdir(parents=True, exist_ok=True)
    
    name = safe_filename(f.filename)
    dest = target_dir / name
    
    # If name exists, append a counter
    if dest.exists():
        stem, suffix = dest.stem, dest.suffix
        i = 1
        while True:
            candidate = target_dir / f"{stem}_{i}{suffix}"
            if not candidate.exists():
                dest = candidate
                break
            i += 1
    
    f.save(dest)
    return jsonify({"success": True, "filename": dest.name})


@app.route("/api/download", methods=["GET"])
def api_download():
    """API endpoint to download a file."""
    subpath = request.args.get("path", "").strip()
    if not subpath:
        abort(400, description="No file path provided.")
    
    file_path = safe_path(subpath)
    
    if not file_path.exists() or not file_path.is_file():
        abort(404, description="File not found.")
    
    directory = file_path.parent
    filename = file_path.name
    
    return send_from_directory(directory, filename, as_attachment=True)


@app.route("/api/create-folder", methods=["POST"])
def api_create_folder():
    """API endpoint to create a new folder."""
    data = request.get_json()
    require_token(data.get("token", ""))
    
    folder_name = safe_filename(data.get("name", "").strip())
    if not folder_name:
        abort(400, description="Invalid folder name.")
    
    subpath = data.get("path", "").strip()
    parent_dir = safe_path(subpath)
    
    new_folder = parent_dir / folder_name
    
    if new_folder.exists():
        abort(400, description="Folder already exists.")
    
    new_folder.mkdir(parents=True, exist_ok=True)
    return jsonify({"success": True, "name": folder_name})


@app.route("/api/delete", methods=["POST"])
def api_delete():
    """API endpoint to delete files or folders."""
    if not ALLOW_DELETE:
        abort(403, description="Delete not allowed.")
    
    data = request.get_json()
    require_token(data.get("token", ""))
    
    items = data.get("items", [])
    if not items:
        abort(400, description="No items specified.")
    
    deleted = []
    for item_path in items:
        try:
            full_path = safe_path(item_path)
            if full_path.exists():
                if full_path.is_file():
                    full_path.unlink()
                    deleted.append(item_path)
                elif full_path.is_dir():
                    # Delete directory and all contents
                    import shutil
                    shutil.rmtree(full_path)
                    deleted.append(item_path)
        except Exception as e:
            print(f"Error deleting {item_path}: {e}")
    
    return jsonify({"success": True, "deleted": deleted})


# Legacy routes for backward compatibility
@app.route("/upload", methods=["POST"])
def upload():
    require_token(request.form.get("token", ""))
    f = request.files.get("file")
    if not f or not f.filename:
        abort(400, description="No file provided.")
    name = safe_filename(f.filename)
    dest = SHARE_DIR / name
    # If name exists, append a counter
    if dest.exists():
        stem, suffix = dest.stem, dest.suffix
        i = 1
        while True:
            candidate = SHARE_DIR / f"{stem}_{i}{suffix}"
            if not candidate.exists():
                dest = candidate
                break
            i += 1
    f.save(dest)
    return redirect(url_for("index"))


@app.route("/files/<path:filename>", methods=["GET"])
def download(filename):
    name = safe_filename(filename)
    if not (SHARE_DIR / name).exists():
        abort(404)
    return send_from_directory(SHARE_DIR, name, as_attachment=True)


@app.route("/delete/<path:filename>", methods=["POST"])
def delete(filename):
    if not ALLOW_DELETE:
        abort(403)
    require_token(request.form.get("token", ""))
    name = safe_filename(filename)
    p = SHARE_DIR / name
    if p.exists() and p.is_file():
        p.unlink()
    return redirect(url_for("index"))


if __name__ == "__main__":
    # IMPORTANT: host=0.0.0.0 makes it reachable from other machines on the LAN
    # Use port 8000 (change if you want)
    app.run(host="0.0.0.0", port=8000, debug=False)
