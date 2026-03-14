import React, { useState, useEffect, useRef } from 'react';
import {
  ChevronRight,
  Home,
  Upload,
  FolderPlus,
  RefreshCw,
  Trash2,
  Download,
  Folder,
  File,
  FileText,
  FileImage,
  FileVideo,
  FileAudio,
  FileArchive,
  FileCode,
  Edit2,
  Move,
  Copy,
  Eye,
  EyeOff,
} from 'lucide-react';
import { api } from '../services/api';
import './FilePane.css';

const FILE_ICONS = {
  folder: Folder,
  text: FileText,
  image: FileImage,
  video: FileVideo,
  audio: FileAudio,
  application: FileArchive,
  code: FileCode,
  default: File,
};

/**
 * FilePane component for displaying and managing files.
 * 
 * @param {Object} props
 * @param {string} props.title - Pane title
 * @param {string} props.side - Side identifier ('left' or 'right')
 * @param {string} props.currentPath - Current directory path
 * @param {Function} props.onPathChange - Callback when path changes
 * @param {Object} props.config - Backend configuration
 * @param {string} props.token - Authentication token
 * @param {boolean} props.isLocal - Whether this is the local file pane
 */
function FilePane({ title, side, currentPath, onPathChange, config, token, isLocal }) {
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [selected, setSelected] = useState(new Set());
  const [dragOver, setDragOver] = useState(false);
  const [showNewFolder, setShowNewFolder] = useState(false);
  const [showRenameModal, setShowRenameModal] = useState(false);
  const [showMoveModal, setShowMoveModal] = useState(false);
  const [showCopyModal, setShowCopyModal] = useState(false);
  const [renameItem, setRenameItem] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(null);
  const [showHidden, setShowHidden] = useState(true);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (!isLocal) {
      loadFiles();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentPath, isLocal]);

  const loadFiles = async () => {
    if (isLocal) return; // Local file browsing uses browser APIs
    
    setLoading(true);
    setError(null);
    
    try {
      const data = await api.listFiles(currentPath);
      setFiles(data.files || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleNavigate = (path) => {
    onPathChange(path);
    setSelected(new Set());
  };

  const handleFileClick = (file, e) => {
    if (file.is_dir) {
      const newPath = currentPath ? `${currentPath}/${file.name}` : file.name;
      handleNavigate(newPath);
    } else if (e.shiftKey || e.ctrlKey || e.metaKey) {
      toggleSelection(file.name);
    }
  };

  const toggleSelection = (name) => {
    const newSelected = new Set(selected);
    if (newSelected.has(name)) {
      newSelected.delete(name);
    } else {
      newSelected.add(name);
    }
    setSelected(newSelected);
  };

  const handleUpload = async (files) => {
    if (!files || files.length === 0) return;
    if (isLocal) {
      alert('Local pane is for browsing only. Upload to remote pane.');
      return;
    }

    setLoading(true);
    const fileArray = Array.from(files);
    const totalFiles = fileArray.length;
    
    try {
      for (let i = 0; i < fileArray.length; i++) {
        const file = fileArray[i];
        setUploadProgress({
          fileName: file.name,
          fileIndex: i + 1,
          totalFiles: totalFiles,
          progress: 0,
        });
        
        await api.uploadFile(file, currentPath, token, (progress) => {
          setUploadProgress({
            fileName: file.name,
            fileIndex: i + 1,
            totalFiles: totalFiles,
            progress: progress,
          });
        });
      }
      await loadFiles();
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setUploadProgress(null);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    
    const droppedFiles = Array.from(e.dataTransfer.files);
    if (droppedFiles.length > 0) {
      handleUpload(droppedFiles);
    }
  };

  const handleCreateFolder = async (folderName) => {
    if (!folderName.trim()) return;
    
    try {
      await api.createFolder(folderName, currentPath, token);
      await loadFiles();
      setShowNewFolder(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async () => {
    if (selected.size === 0) return;
    
    if (!confirm(`Delete ${selected.size} item(s)?`)) return;
    
    try {
      const items = Array.from(selected).map(name => 
        currentPath ? `${currentPath}/${name}` : name
      );
      await api.deleteItems(items, token);
      await loadFiles();
      setSelected(new Set());
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDownload = (file) => {
    const fullPath = currentPath ? `${currentPath}/${file.name}` : file.name;
    const url = api.getDownloadUrl(fullPath);
    window.open(url, '_blank');
  };

  const handleRename = async (newName) => {
    if (!newName.trim() || !renameItem) return;
    
    try {
      const fullPath = currentPath ? `${currentPath}/${renameItem.name}` : renameItem.name;
      await api.renameItem(fullPath, newName, token);
      await loadFiles();
      setShowRenameModal(false);
      setRenameItem(null);
      setSelected(new Set());
    } catch (err) {
      setError(err.message);
    }
  };

  const handleMove = async (destPath) => {
    if (selected.size === 0) return;
    
    try {
      const items = Array.from(selected).map(name => 
        currentPath ? `${currentPath}/${name}` : name
      );
      await api.moveItems(items, destPath, token);
      await loadFiles();
      setShowMoveModal(false);
      setSelected(new Set());
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCopy = async (destPath) => {
    if (selected.size === 0) return;
    
    try {
      const items = Array.from(selected).map(name => 
        currentPath ? `${currentPath}/${name}` : name
      );
      await api.copyItems(items, destPath, token);
      await loadFiles();
      setShowCopyModal(false);
      setSelected(new Set());
    } catch (err) {
      setError(err.message);
    }
  };

  const getBreadcrumbs = () => {
    if (!currentPath) return [{ name: 'Home', path: '' }];
    
    const parts = currentPath.split('/');
    const crumbs = [{ name: 'Home', path: '' }];
    
    let acc = '';
    parts.forEach(part => {
      acc = acc ? `${acc}/${part}` : part;
      crumbs.push({ name: part, path: acc });
    });
    
    return crumbs;
  };

  const getFileIcon = (file) => {
    if (file.is_dir) return FILE_ICONS.folder;
    
    const type = file.type?.toLowerCase() || '';
    if (type.includes('text') || type.includes('pdf') || ['txt', 'md', 'pdf'].includes(type)) {
      return FILE_ICONS.text;
    }
    if (type.includes('image') || ['jpg', 'png', 'gif', 'svg'].includes(type)) {
      return FILE_ICONS.image;
    }
    if (type.includes('video') || ['mp4', 'avi', 'mov'].includes(type)) {
      return FILE_ICONS.video;
    }
    if (type.includes('audio') || ['mp3', 'wav'].includes(type)) {
      return FILE_ICONS.audio;
    }
    if (['zip', 'rar', 'tar', 'gz'].includes(type)) {
      return FILE_ICONS.application;
    }
    if (['js', 'py', 'java', 'cpp', 'html', 'css'].includes(type)) {
      return FILE_ICONS.code;
    }
    
    return FILE_ICONS.default;
  };

  // Filter files based on showHidden toggle
  const visibleFiles = showHidden 
    ? files 
    : files.filter(file => !file.name.startsWith('.'));

  return (
    <div className={`file-pane ${side}`}>
      <div className="pane-header">
        <h3>{title}</h3>
        {isLocal && (
          <span className="local-badge">Browser Only</span>
        )}
      </div>

      <div className="breadcrumb">
        {getBreadcrumbs().map((crumb, index) => (
          <React.Fragment key={crumb.path}>
            {index > 0 && <ChevronRight size={14} />}
            <button
              className="breadcrumb-item"
              onClick={() => handleNavigate(crumb.path)}
            >
              {index === 0 && <Home size={14} />}
              {crumb.name}
            </button>
          </React.Fragment>
        ))}
      </div>

      {!isLocal && (
        <div className="pane-toolbar">
          <button
            className="btn btn-sm"
            onClick={() => fileInputRef.current?.click()}
            disabled={loading}
          >
            <Upload size={16} />
            Upload
          </button>
          <button
            className="btn btn-sm"
            onClick={() => setShowNewFolder(true)}
            disabled={loading}
          >
            <FolderPlus size={16} />
            New Folder
          </button>
          <button
            className="btn btn-sm"
            onClick={loadFiles}
            disabled={loading}
          >
            <RefreshCw size={16} className={loading ? 'spinning' : ''} />
          </button>
          {config.allow_show_hidden && (
            <button
              className={`btn btn-sm ${showHidden ? 'btn-active' : ''}`}
              onClick={() => setShowHidden(!showHidden)}
              disabled={loading}
              title={showHidden ? 'Hide hidden files' : 'Show hidden files'}
            >
              {showHidden ? <Eye size={16} /> : <EyeOff size={16} />}
              {showHidden ? 'Showing Hidden' : 'Hidden Files'}
            </button>
          )}
          {config.allow_rename && selected.size === 1 && (
            <button
              className="btn btn-sm"
              onClick={() => {
                const fileName = Array.from(selected)[0];
                const file = files.find(f => f.name === fileName);
                setRenameItem(file);
                setShowRenameModal(true);
              }}
              disabled={loading}
            >
              <Edit2 size={16} />
              Rename
            </button>
          )}
          {config.allow_move && selected.size > 0 && (
            <button
              className="btn btn-sm"
              onClick={() => setShowMoveModal(true)}
              disabled={loading}
            >
              <Move size={16} />
              Move ({selected.size})
            </button>
          )}
          {config.allow_copy && selected.size > 0 && (
            <button
              className="btn btn-sm"
              onClick={() => setShowCopyModal(true)}
              disabled={loading}
            >
              <Copy size={16} />
              Copy ({selected.size})
            </button>
          )}
          {config.allow_delete && selected.size > 0 && (
            <button
              className="btn btn-sm btn-danger"
              onClick={handleDelete}
              disabled={loading}
            >
              <Trash2 size={16} />
              Delete ({selected.size})
            </button>
          )}
        </div>
      )}

      {uploadProgress && !isLocal && (
        <div className="upload-progress-container">
          <div className="upload-progress-header">
            <span className="upload-file-name">
              Uploading: {uploadProgress.fileName}
            </span>
            <span className="upload-file-count">
              ({uploadProgress.fileIndex} of {uploadProgress.totalFiles})
            </span>
          </div>
          <div className="progress-bar">
            <div 
              className="progress-bar-fill" 
              style={{ width: `${uploadProgress.progress}%` }}
            >
              <span className="progress-text">{uploadProgress.progress}%</span>
            </div>
          </div>
        </div>
      )}

      <div
        className={`file-list ${dragOver ? 'drag-over' : ''}`}
        onDragOver={(e) => {
          e.preventDefault();
          if (!isLocal) setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
      >
        {error && (
          <div className="error-message">
            ❌ {error}
          </div>
        )}

        {loading && !error && (
          <div className="loading-state">
            <div className="spinner"></div>
            <span>Loading...</span>
          </div>
        )}

        {!loading && !error && visibleFiles.length === 0 && !isLocal && (
          <div className="empty-state">
            <Folder size={48} strokeWidth={1} />
            <p>{files.length === 0 ? 'No files in this directory' : 'No visible files'}</p>
            <p className="hint">
              {files.length === 0 
                ? 'Drag files here or click Upload' 
                : 'All files are hidden. Toggle "Show Hidden" to see them.'}
            </p>
          </div>
        )}

        {!loading && !error && isLocal && (
          <div className="empty-state">
            <FileText size={48} strokeWidth={1} />
            <p>Local File Browser</p>
            <p className="hint">Use browser's file picker to select files</p>
            <button
              className="btn btn-primary"
              style={{ marginTop: '16px' }}
              onClick={() => fileInputRef.current?.click()}
            >
              Browse Files
            </button>
          </div>
        )}

        {!loading && !error && visibleFiles.length > 0 && !isLocal && (
          <table className="file-table">
            <thead>
              <tr>
                <th style={{ width: '40px' }}>
                  <input
                    type="checkbox"
                    checked={selected.size === visibleFiles.length && visibleFiles.length > 0}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setSelected(new Set(visibleFiles.map(f => f.name)));
                      } else {
                        setSelected(new Set());
                      }
                    }}
                  />
                </th>
                <th>Name</th>
                <th style={{ width: '100px' }}>Type</th>
                <th style={{ width: '100px' }}>Size</th>
                <th style={{ width: '80px' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {visibleFiles.map((file) => {
                const IconComponent = getFileIcon(file);
                return (
                  <tr
                    key={file.name}
                    className={`file-row ${selected.has(file.name) ? 'selected' : ''}`}
                    onClick={(e) => handleFileClick(file, e)}
                  >
                    <td onClick={(e) => e.stopPropagation()}>
                      <input
                        type="checkbox"
                        checked={selected.has(file.name)}
                        onChange={() => toggleSelection(file.name)}
                      />
                    </td>
                    <td>
                      <div className="file-name">
                        <IconComponent size={18} />
                        <span>{file.name}</span>
                      </div>
                    </td>
                    <td className="file-type">{file.type}</td>
                    <td>{file.size_h}</td>
                    <td onClick={(e) => e.stopPropagation()}>
                      {!file.is_dir && (
                        <button
                          className="btn btn-sm"
                          onClick={() => handleDownload(file)}
                          title="Download"
                        >
                          <Download size={14} />
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      <input
        ref={fileInputRef}
        type="file"
        multiple
        style={{ display: 'none' }}
        onChange={(e) => handleUpload(Array.from(e.target.files))}
      />

      {showNewFolder && (
        <NewFolderModal
          onSubmit={handleCreateFolder}
          onClose={() => setShowNewFolder(false)}
        />
      )}

      {showRenameModal && renameItem && (
        <RenameModal
          item={renameItem}
          onSubmit={handleRename}
          onClose={() => {
            setShowRenameModal(false);
            setRenameItem(null);
          }}
        />
      )}

      {showMoveModal && (
        <DestinationModal
          title="Move Items"
          action="Move"
          currentPath={currentPath}
          onSubmit={handleMove}
          onClose={() => setShowMoveModal(false)}
        />
      )}

      {showCopyModal && (
        <DestinationModal
          title="Copy Items"
          action="Copy"
          currentPath={currentPath}
          onSubmit={handleCopy}
          onClose={() => setShowCopyModal(false)}
        />
      )}
    </div>
  );
}

/**
 * Modal for creating a new folder.
 * 
 * @param {Object} props
 * @param {Function} props.onSubmit - Callback when folder name is submitted
 * @param {Function} props.onClose - Callback to close modal
 */
function NewFolderModal({ onSubmit, onClose }) {
  const [name, setName] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (name.trim()) {
      onSubmit(name.trim());
      setName('');
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h3>Create New Folder</h3>
        <form onSubmit={handleSubmit}>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Folder name"
            autoFocus
            className="input"
          />
          <div className="modal-actions">
            <button type="button" onClick={onClose} className="btn">
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Create
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

/**
 * Modal for renaming a file or folder.
 * 
 * @param {Object} props
 * @param {Object} props.item - Item to rename
 * @param {Function} props.onSubmit - Callback when new name is submitted
 * @param {Function} props.onClose - Callback to close modal
 */
function RenameModal({ item, onSubmit, onClose }) {
  const [name, setName] = useState(item.name);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (name.trim() && name !== item.name) {
      onSubmit(name.trim());
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h3>Rename {item.is_dir ? 'Folder' : 'File'}</h3>
        <form onSubmit={handleSubmit}>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="New name"
            autoFocus
            className="input"
          />
          <div className="modal-actions">
            <button type="button" onClick={onClose} className="btn">
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Rename
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

/**
 * Modal for selecting destination folder for move/copy operations.
 * 
 * @param {Object} props
 * @param {string} props.title - Modal title
 * @param {string} props.action - Action button text (e.g., "Move" or "Copy")
 * @param {string} props.currentPath - Current directory path
 * @param {Function} props.onSubmit - Callback when destination is selected
 * @param {Function} props.onClose - Callback to close modal
 */
function DestinationModal({ title, action, currentPath, onSubmit, onClose }) {
  const [destPath, setDestPath] = useState('');
  const [folders, setFolders] = useState([]);
  const [browsePath, setBrowsePath] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadFolders();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [browsePath]);

  const loadFolders = async () => {
    setLoading(true);
    try {
      const data = await api.listFiles(browsePath);
      // Only show directories
      const dirs = (data.files || []).filter(f => f.is_dir);
      setFolders(dirs);
    } catch (err) {
      console.error('Error loading folders:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleNavigate = (folderName) => {
    const newPath = browsePath ? `${browsePath}/${folderName}` : folderName;
    setBrowsePath(newPath);
  };

  const handleGoUp = () => {
    if (!browsePath) return;
    const parts = browsePath.split('/');
    parts.pop();
    setBrowsePath(parts.join('/'));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit(destPath || browsePath);
  };

  const getBreadcrumbs = () => {
    if (!browsePath) return [{ name: 'Home', path: '' }];
    
    const parts = browsePath.split('/');
    const crumbs = [{ name: 'Home', path: '' }];
    
    let acc = '';
    parts.forEach(part => {
      acc = acc ? `${acc}/${part}` : part;
      crumbs.push({ name: part, path: acc });
    });
    
    return crumbs;
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal modal-large" onClick={(e) => e.stopPropagation()}>
        <h3>{title}</h3>
        
        <div className="breadcrumb" style={{ marginBottom: '10px' }}>
          {getBreadcrumbs().map((crumb, index) => (
            <React.Fragment key={crumb.path}>
              {index > 0 && <ChevronRight size={14} />}
              <button
                type="button"
                className="breadcrumb-item"
                onClick={() => setBrowsePath(crumb.path)}
              >
                {index === 0 && <Home size={14} />}
                {crumb.name}
              </button>
            </React.Fragment>
          ))}
        </div>

        <div className="folder-browser">
          {loading && <div className="loading-state"><div className="spinner"></div></div>}
          
          {!loading && folders.length === 0 && (
            <div className="empty-state">
              <p>No folders in this directory</p>
            </div>
          )}
          
          {!loading && folders.length > 0 && (
            <div className="folder-list">
              {folders.map((folder) => (
                <button
                  key={folder.name}
                  type="button"
                  className="folder-item"
                  onClick={() => handleNavigate(folder.name)}
                >
                  <Folder size={18} />
                  <span>{folder.name}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        <form onSubmit={handleSubmit}>
          <div style={{ marginTop: '16px' }}>
            <label style={{ display: 'block', marginBottom: '8px', fontSize: '14px' }}>
              Or enter path manually:
            </label>
            <input
              type="text"
              value={destPath}
              onChange={(e) => setDestPath(e.target.value)}
              placeholder={`Current: ${browsePath || '/'}`}
              className="input"
            />
          </div>
          
          <div className="modal-actions">
            <button type="button" onClick={onClose} className="btn">
              Cancel
            </button>
            <button 
              type="submit" 
              className="btn btn-primary"
              disabled={browsePath === currentPath && !destPath}
            >
              {action} Here
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default FilePane;
