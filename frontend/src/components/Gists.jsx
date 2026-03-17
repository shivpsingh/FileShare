import React, { useState, useEffect } from 'react';
import { FileText, Plus, List, Trash2, Calendar, Code, ArrowUpDown, X } from 'lucide-react';
import { api } from '../services/api';
import './Gists.css';

/**
 * Gists Component
 * 
 * Provides a GitHub Gists-like interface for saving and managing code snippets and notes.
 * 
 * Features:
 * - Create new gists with title and content
 * - List all saved gists
 * - View gist details
 * - Delete gists
 * - Syntax-highlighted display
 * 
 * @component
 * @param {Object} props
 * @param {Object} props.config - Backend configuration
 * @param {string} props.token - Authentication token
 * @param {Function} props.onRenderActions - Callback to render action buttons in header
 */
function Gists({ config, token, onRenderActions }) {
  const [gists, setGists] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showEditor, setShowEditor] = useState(false);
  const [selectedGist, setSelectedGist] = useState(null);
  const [viewMode, setViewMode] = useState('list'); // 'list' or 'view'
  const [sortBy, setSortBy] = useState('created_at');
  const [sortOrder, setSortOrder] = useState('desc');

  useEffect(() => {
    loadGists();
  }, []);

  useEffect(() => {
    // Render action buttons in header
    const actions = (
      <div className="gist-actions">
        <button 
          className="btn btn-primary" 
          onClick={() => setShowEditor(true)}
          title="Create New Gist"
        >
          <Plus size={16} />
          Create Gist
        </button>
        <button 
          className="btn" 
          onClick={loadGists}
          title="Refresh Gist List"
        >
          <List size={16} />
          List Gists
        </button>
      </div>
    );
    onRenderActions(actions);
    
    return () => onRenderActions(null);
  }, [onRenderActions]);

  const loadGists = async () => {
    setLoading(true);
    setError(null);
    setViewMode('list');
    
    try {
      const data = await api.listGists(token);
      setGists(data.gists || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateGist = async (gistData) => {
    try {
      await api.createGist(gistData, token);
      setShowEditor(false);
      loadGists();
    } catch (err) {
      alert(`Failed to create gist: ${err.message}`);
    }
  };

  const handleDeleteGist = async (gistId) => {
    if (!window.confirm('Are you sure you want to delete this gist?')) {
      return;
    }

    try {
      await api.deleteGist(gistId, token);
      loadGists();
    } catch (err) {
      alert(`Failed to delete gist: ${err.message}`);
    }
  };

  const handleViewGist = (gist) => {
    setSelectedGist(gist);
    setViewMode('view');
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
  };

  const handleSort = (column) => {
    if (sortBy === column) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(column);
      setSortOrder(column === 'created_at' ? 'desc' : 'asc');
    }
  };

  const getSortIcon = (column) => {
    if (sortBy !== column) {
      return <ArrowUpDown size={14} className="sort-icon-inactive" />;
    }
    return (
      <ArrowUpDown 
        size={14} 
        className={`sort-icon-active ${sortOrder === 'desc' ? 'rotate-180' : ''}`}
      />
    );
  };

  const sortedGists = [...gists].sort((a, b) => {
    let aVal = a[sortBy];
    let bVal = b[sortBy];

    if (sortBy === 'created_at') {
      aVal = new Date(aVal).getTime();
      bVal = new Date(bVal).getTime();
    } else {
      aVal = aVal?.toLowerCase() || '';
      bVal = bVal?.toLowerCase() || '';
    }

    if (sortOrder === 'asc') {
      return aVal > bVal ? 1 : -1;
    } else {
      return aVal < bVal ? 1 : -1;
    }
  });

  if (showEditor) {
    return (
      <div className="gists-container">
        <GistEditor 
          onSave={handleCreateGist}
          onCancel={() => setShowEditor(false)}
        />
      </div>
    );
  }

  if (viewMode === 'view' && selectedGist) {
    return (
      <div className="gists-container">
        <div className="gist-view">
          <div className="gist-view-header">
            <button className="btn" onClick={() => setViewMode('list')}>
              ← Back to List
            </button>
            <button 
              className="btn btn-danger" 
              onClick={() => handleDeleteGist(selectedGist.id)}
            >
              <Trash2 size={16} />
              Delete
            </button>
          </div>
          <div className="gist-view-content">
            <h2>{selectedGist.title}</h2>
            <div className="gist-meta">
              <span><Calendar size={14} /> {formatDate(selectedGist.created_at)}</span>
            </div>
            <pre className="gist-code">{selectedGist.content}</pre>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="gists-container">
      {loading && (
        <div className="loading">
          <div className="spinner"></div>
          <p>Loading gists...</p>
        </div>
      )}

      {error && (
        <div className="error-banner">
          <p>Error: {error}</p>
        </div>
      )}

      {!loading && !error && gists.length === 0 && (
        <div className="empty-state">
          <FileText size={48} />
          <h2>No Gists Yet</h2>
          <p>Create your first gist to save code snippets and notes.</p>
          <button className="btn btn-primary" onClick={() => setShowEditor(true)}>
            <Plus size={16} />
            Create Your First Gist
          </button>
        </div>
      )}

      {!loading && !error && gists.length > 0 && (
        <div className="gists-list">
          <div className="gists-list-header">
            <h2>My Gists ({gists.length})</h2>
          </div>
          <div className="gists-table-container">
            <table className="gists-table">
              <thead>
                <tr>
                  <th className="sortable" style={{ width: '30%' }} onClick={() => handleSort('title')}>
                    <div className="th-content">
                      <span>Title</span>
                      {getSortIcon('title')}
                    </div>
                  </th>
                  <th style={{ width: '35%' }}>Preview</th>
                  <th className="sortable" style={{ width: '20%' }} onClick={() => handleSort('created_at')}>
                    <div className="th-content">
                      <span>Created</span>
                      {getSortIcon('created_at')}
                    </div>
                  </th>
                  <th style={{ width: '15%' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {sortedGists.map((gist) => (
                  <tr key={gist.id} className="gist-row">
                    <td>
                      <div className="gist-title">
                        <Code size={16} />
                        <span>{gist.title}</span>
                      </div>
                    </td>
                    <td>
                      <div className="gist-preview">
                        {gist.content.substring(0, 100)}
                        {gist.content.length > 100 && '...'}
                      </div>
                    </td>
                    <td>
                      <div className="gist-date">
                        {formatDate(gist.created_at)}
                      </div>
                    </td>
                    <td>
                      <div className="gist-actions-cell">
                        <button
                          className="btn-icon-table"
                          onClick={() => handleDeleteGist(gist.id)}
                          title="Delete Gist"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * GistEditor Component
 * 
 * Modal-like editor for creating new gists.
 * 
 * @component
 * @param {Object} props
 * @param {Function} props.onSave - Callback when gist is saved
 * @param {Function} props.onCancel - Callback when editor is cancelled
 */
function GistEditor({ onSave, onCancel }) {
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [saving, setSaving] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!title.trim()) {
      alert('Please enter a title for your gist.');
      return;
    }
    
    if (!content.trim()) {
      alert('Please enter some content for your gist.');
      return;
    }

    setSaving(true);
    await onSave({ title: title.trim(), content: content.trim() });
    setSaving(false);
  };

  return (
    <div className={`gist-editor-overlay ${isFullscreen ? 'fullscreen' : ''}`}>
      <div className="gist-editor">
        <div className="gist-editor-header">
          <h2>Create New Gist</h2>
          <div className="header-actions">
            <button 
              type="button"
              className="btn" 
              onClick={() => setIsFullscreen(!isFullscreen)}
              disabled={saving}
            >
              {isFullscreen ? '⊟ Normal' : '⊡ Fullscreen'}
            </button>
            <button className="btn" onClick={onCancel} disabled={saving}>
              <X size={16} />
              Cancel
            </button>
          </div>
        </div>
        <form onSubmit={handleSubmit} className="gist-editor-form">
          <div className="form-group-compact">
            <input
              id="gist-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Enter a descriptive title for your gist..."
              autoFocus
              disabled={saving}
              className="title-input"
            />
          </div>
          <div className="form-group-content">
            <textarea
              id="gist-content"
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Paste your code, notes, or text here...&#10;&#10;This editor expands to use all available space for easier editing."
              disabled={saving}
              className="content-textarea"
            />
          </div>
          <div className="form-actions">
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? 'Saving...' : 'Save Gist'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default Gists;
