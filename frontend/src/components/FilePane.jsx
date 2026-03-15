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
  ArrowUp,
  ArrowDown,
  Lock,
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
 * FilePane Component
 * 
 * The main file browser interface providing comprehensive file management capabilities.
 * 
 * Features:
 * - File/folder listing with sorting and filtering
 * - Drag-and-drop file upload
 * - Single and batch file operations (upload, download, delete, rename, move, copy)
 * - Folder upload support with directory structure preservation
 * - Breadcrumb navigation
 * - Selection management with checkbox support
 * - Hidden file toggle
 * - Upload progress tracking
 * - Restricted file/folder handling
 * 
 * @component
 * @param {Object} props
 * @param {string} props.currentPath - Current directory path
 * @param {Function} props.onPathChange - Callback when path changes
 * @param {Object} props.config - Backend configuration
 * @param {string} props.token - Authentication token
 * @param {Function} props.onRenderActions - Callback to render action buttons in header
 */
function FilePane({ currentPath, onPathChange, config, token, onRenderActions }) {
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
  const [showHidden, setShowHidden] = useState(config.allow_show_hidden || false);
  const [sortBy, setSortBy] = useState('name');
  const [sortOrder, setSortOrder] = useState('asc');
  const fileInputRef = useRef(null);
  const folderInputRef = useRef(null);

  useEffect(() => {
    loadFiles();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentPath, showHidden]);

  const loadFiles = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const data = await api.listFiles(currentPath, showHidden);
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
    // Prevent interaction with restricted files/directories
    if (file.restricted) {
      return;
    }
    
    if (file.is_dir) {
      const newPath = currentPath ? `${currentPath}/${file.name}` : file.name;
      handleNavigate(newPath);
    } else if (e.shiftKey || e.ctrlKey || e.metaKey) {
      toggleSelection(file.name);
    }
  };

  const toggleSelection = (name) => {
    // Find the file to check if it's restricted
    const file = files.find(f => f.name === name);
    if (file && file.restricted) {
      return; // Don't allow selection of restricted items
    }
    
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

  const handleFolderUpload = async (e) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;

    setLoading(true);
    const fileArray = Array.from(files);
    
    // Extract file list with relative paths for folder structure preservation
    // webkitRelativePath provides the full path from the selected folder
    const fileList = fileArray.map(file => {
      // Get the relative path from the webkitRelativePath
      // webkitRelativePath includes the folder name, e.g., "MyFolder/subfolder/file.txt"
      const fullPath = file.webkitRelativePath || file.name;
      // Remove the first component (the selected folder name) to get relative path
      const pathParts = fullPath.split('/');
      const relativePath = pathParts.length > 1 ? pathParts.slice(0, -1).join('/') : '';
      
      return {
        file,
        relativePath,
      };
    });

    try {
      const result = await api.uploadFolder(fileList, currentPath, token, (progress, completed, total, fileName) => {
        setUploadProgress({
          fileName: fileName,
          fileIndex: completed,
          totalFiles: total,
          progress: progress,
        });
      });

      if (result.errors.length > 0) {
        setError(`Uploaded ${result.completedFiles - result.errors.length}/${result.totalFiles} files. ${result.errors.length} failed.`);
      } else {
        setError(null);
      }
      
      await loadFiles();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setUploadProgress(null);
      // Reset the file input
      if (folderInputRef.current) {
        folderInputRef.current.value = '';
      }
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
    const url = file.is_dir ? api.getFolderDownloadUrl(fullPath) : api.getDownloadUrl(fullPath);
    window.open(url, '_blank');
  };

  const handleDownloadSelected = () => {
    if (selected.size === 0) return;
    
    // Download each selected item (both files and folders)
    const selectedItems = files.filter(f => selected.has(f.name));
    
    selectedItems.forEach(item => {
      handleDownload(item);
    });
  };

  // Check if any selected items are downloadable (files or folders)
  const hasDownloadableSelection = () => {
    if (selected.size === 0) return false;
    // Allow download of both files and folders
    return selected.size > 0;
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
    // Show lock icon for restricted items
    if (file.restricted) return Lock;
    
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

  const formatDate = (timestamp) => {
    if (!timestamp) return '--';
    const date = new Date(timestamp * 1000); // Convert Unix timestamp to milliseconds
    const now = new Date();
    const diffMs = now - date;
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    
    // Smart date formatting based on recency
    // If today, show time
    if (diffDays === 0) {
      return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }
    // If within a week, show day and time
    else if (diffDays < 7) {
      return date.toLocaleDateString([], { weekday: 'short', hour: '2-digit', minute: '2-digit' });
    }
    // If this year, show month and day
    else if (date.getFullYear() === now.getFullYear()) {
      return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
    }
    // Otherwise show full date
    else {
      return date.toLocaleDateString([], { year: 'numeric', month: 'short', day: 'numeric' });
    }
  };

  const handleSort = (column) => {
    if (sortBy === column) {
      // Toggle sort order if clicking the same column
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      // Set new column and default to ascending
      setSortBy(column);
      setSortOrder('asc');
    }
  };

  const getSortIcon = (column) => {
    const isActive = sortBy === column;
    const iconClass = isActive ? 'sort-icon-active' : 'sort-icon-inactive';
    
    if (isActive) {
      return sortOrder === 'asc' ? 
        <ArrowUp size={14} className={iconClass} /> : 
        <ArrowDown size={14} className={iconClass} />;
    }
    
    // Show inactive up arrow for non-active columns
    return <ArrowUp size={14} className={iconClass} />;
  };

  // Backend handles filtering, so use files directly
  const visibleFiles = files;

  // Sort files based on current sort column and order
  // Folders are always kept at the top when sorting by name
  const sortedFiles = [...visibleFiles].sort((a, b) => {
    let aVal, bVal;

    // Always keep folders at the top when sorting by name
    if (sortBy === 'name') {
      if (a.is_dir !== b.is_dir) {
        return a.is_dir ? -1 : 1;
      }
    }

    switch (sortBy) {
      case 'name':
        aVal = a.name.toLowerCase();
        bVal = b.name.toLowerCase();
        break;
      case 'type':
        aVal = a.type.toLowerCase();
        bVal = b.type.toLowerCase();
        break;
      case 'size':
        aVal = a.size || 0;
        bVal = b.size || 0;
        break;
      case 'modified':
        aVal = a.modified || 0;
        bVal = b.modified || 0;
        break;
      default:
        return 0;
    }

    if (aVal < bVal) return sortOrder === 'asc' ? -1 : 1;
    if (aVal > bVal) return sortOrder === 'asc' ? 1 : -1;
    return 0;
  });

  // Update actions in header when dependencies change
  useEffect(() => {
    if (!onRenderActions) return;
    
    const actions = (
      <>
        <button
          className="btn btn-header"
          onClick={() => fileInputRef.current?.click()}
          disabled={loading}
          title="Upload files"
        >
          <Upload size={16} />
        </button>
        <button
          className="btn btn-header"
          onClick={() => folderInputRef.current?.click()}
          disabled={loading}
          title="Upload folder"
        >
          <FolderPlus size={16} />
          <Upload size={12} style={{ marginLeft: '-4px', marginTop: '-6px' }} />
        </button>
        <button
          className="btn btn-header"
          onClick={() => setShowNewFolder(true)}
          disabled={loading}
          title="Create new folder"
        >
          <FolderPlus size={16} />
        </button>
        <button
          className="btn btn-header"
          onClick={loadFiles}
          disabled={loading}
          title="Refresh"
        >
          <RefreshCw size={16} className={loading ? 'spinning' : ''} />
        </button>
        <button
          className={`btn btn-header ${showHidden ? 'btn-active' : ''}`}
          onClick={() => setShowHidden(!showHidden)}
          disabled={loading}
          title={showHidden ? 'Hide hidden files' : 'Show hidden files'}
        >
          {showHidden ? <Eye size={16} /> : <EyeOff size={16} />}
        </button>
        <button
          className="btn btn-header"
          onClick={handleDownloadSelected}
          disabled={loading || !hasDownloadableSelection()}
          title={hasDownloadableSelection() ? `Download ${selected.size} item(s)` : 'Select items to download'}
        >
          <Download size={16} />
        </button>
        {config.allow_rename && selected.size === 1 && (
          <button
            className="btn btn-header"
            onClick={() => {
              const fileName = Array.from(selected)[0];
              const file = files.find(f => f.name === fileName);
              setRenameItem(file);
              setShowRenameModal(true);
            }}
            disabled={loading}
            title="Rename selected item"
          >
            <Edit2 size={16} />
          </button>
        )}
        {config.allow_move && selected.size > 0 && (
          <button
            className="btn btn-header"
            onClick={() => setShowMoveModal(true)}
            disabled={loading}
            title={`Move ${selected.size} item(s)`}
          >
            <Move size={16} />
          </button>
        )}
        {config.allow_copy && selected.size > 0 && (
          <button
            className="btn btn-header"
            onClick={() => setShowCopyModal(true)}
            disabled={loading}
            title={`Copy ${selected.size} item(s)`}
          >
            <Copy size={16} />
          </button>
        )}
        {config.allow_delete && selected.size > 0 && (
          <button
            className="btn btn-header btn-danger"
            onClick={handleDelete}
            disabled={loading}
            title={`Delete ${selected.size} item(s)`}
          >
            <Trash2 size={16} />
          </button>
        )}
      </>
    );
    
    onRenderActions(actions);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loading, selected.size, showHidden, config.allow_show_hidden, config.allow_rename, config.allow_move, config.allow_copy, config.allow_delete]);

  return (
    <div className="file-pane">
      <div className="breadcrumb">
        {getBreadcrumbs().map((crumb, index) => (
          <React.Fragment key={crumb.path}>
            {index > 0 && <ChevronRight size={14} />}
            <button
              className="breadcrumb-item"
              onClick={() => handleNavigate(crumb.path)}
              title={index === 0 ? config.share_dir : crumb.name}
            >
              {index === 0 && <Home size={14} />}
              {crumb.name}
            </button>
          </React.Fragment>
        ))}
      </div>

      {uploadProgress && (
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
          setDragOver(true);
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

        {!loading && !error && visibleFiles.length === 0 && (
          <div className="empty-state">
            <Folder size={48} strokeWidth={1} />
            <p>No files in this directory</p>
            <p className="hint">
              {showHidden 
                ? 'Drag files here or click Upload' 
                : 'Try enabling "Show Hidden" to see hidden files'}
            </p>
          </div>
        )}

        {!loading && !error && visibleFiles.length > 0 && (
          <table className="file-table">
            <thead>
              <tr>
                <th style={{ width: '40px' }}>
                  <input
                    type="checkbox"
                    checked={selected.size > 0 && selected.size === visibleFiles.filter(f => !f.restricted).length && visibleFiles.filter(f => !f.restricted).length > 0}
                    onChange={(e) => {
                      if (e.target.checked) {
                        // Only select non-restricted files
                        setSelected(new Set(visibleFiles.filter(f => !f.restricted).map(f => f.name)));
                      } else {
                        setSelected(new Set());
                      }
                    }}
                  />
                </th>
                <th className="sortable" onClick={() => handleSort('name')}>
                  <div className="th-content">
                    <span>Name</span>
                    {getSortIcon('name')}
                  </div>
                </th>
                <th className="sortable" style={{ width: '140px' }} onClick={() => handleSort('type')}>
                  <div className="th-content">
                    <span>Type</span>
                    {getSortIcon('type')}
                  </div>
                </th>
                <th className="sortable" style={{ width: '100px' }} onClick={() => handleSort('size')}>
                  <div className="th-content">
                    <span>Size</span>
                    {getSortIcon('size')}
                  </div>
                </th>
                <th className="sortable" style={{ width: '180px' }} onClick={() => handleSort('modified')}>
                  <div className="th-content">
                    <span>Last Modified</span>
                    {getSortIcon('modified')}
                  </div>
                </th>
              </tr>
            </thead>
            <tbody>
              {sortedFiles.map((file) => {
                const IconComponent = getFileIcon(file);
                const isRestricted = file.restricted;
                return (
                  <tr
                    key={file.name}
                    className={`file-row ${selected.has(file.name) ? 'selected' : ''} ${isRestricted ? 'file-row-restricted' : ''}`}
                    onClick={(e) => handleFileClick(file, e)}
                    style={isRestricted ? { cursor: 'not-allowed' } : {}}
                  >
                    <td onClick={(e) => e.stopPropagation()}>
                      <input
                        type="checkbox"
                        checked={selected.has(file.name)}
                        onChange={() => toggleSelection(file.name)}
                        disabled={isRestricted}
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
                    <td className="file-modified">{formatDate(file.modified)}</td>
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

      <input
        ref={folderInputRef}
        type="file"
        webkitdirectory="true"
        directory="true"
        multiple
        style={{ display: 'none' }}
        onChange={handleFolderUpload}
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
