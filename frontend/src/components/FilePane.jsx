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

function FilePane({ title, side, currentPath, onPathChange, config, token, isLocal }) {
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [selected, setSelected] = useState(new Set());
  const [dragOver, setDragOver] = useState(false);
  const [showNewFolder, setShowNewFolder] = useState(false);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (!isLocal) {
      loadFiles();
    }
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
    try {
      for (const file of files) {
        await api.uploadFile(file, currentPath, token);
      }
      await loadFiles();
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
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

        {!loading && !error && files.length === 0 && !isLocal && (
          <div className="empty-state">
            <Folder size={48} strokeWidth={1} />
            <p>No files in this directory</p>
            <p className="hint">Drag files here or click Upload</p>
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

        {!loading && !error && files.length > 0 && !isLocal && (
          <table className="file-table">
            <thead>
              <tr>
                <th style={{ width: '40px' }}>
                  <input
                    type="checkbox"
                    checked={selected.size === files.length}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setSelected(new Set(files.map(f => f.name)));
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
              {files.map((file) => {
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
    </div>
  );
}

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

export default FilePane;
