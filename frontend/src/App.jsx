import React, { useState, useEffect, useCallback } from 'react';
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import Header from './components/Header';
import FilePane from './components/FilePane';
import Toolbar from './components/Toolbar';
import Gists from './components/Gists';
import { api } from './services/api';
import './App.css';

/**
 * Main application component.
 * Manages configuration, authentication token, and file interface.
 */
function App() {
  const [config, setConfig] = useState(null);
  const [currentPath, setCurrentPath] = useState('');
  const [token, setToken] = useState('');
  const [showTokenModal, setShowTokenModal] = useState(false);
  const [fileActions, setFileActions] = useState(null);

  useEffect(() => {
    loadConfig();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadConfig = async () => {
    try {
      const data = await api.getHealth();
      setConfig(data);
    } catch (error) {
      console.error('Failed to load config:', error);
    }
  };

  const handleTokenSubmit = useCallback((newToken) => {
    setToken(newToken);
    setShowTokenModal(false);
  }, []);

  if (!config) {
    return (
      <div className="loading">
        <div className="spinner"></div>
        <p>Loading...</p>
      </div>
    );
  }

  return (
    <>
      <Header config={config} actions={fileActions} />
      <Toolbar 
        config={config}
        onTokenClick={() => setShowTokenModal(true)}
      />
      <div className="main-content">
        <Routes>
          <Route 
            path="/" 
            element={
              <FilePane
                currentPath={currentPath}
                onPathChange={setCurrentPath}
                config={config}
                token={token}
                onRenderActions={setFileActions}
              />
            } 
          />
          <Route 
            path="/gists" 
            element={
              <Gists
                config={config}
                token={token}
                onRenderActions={setFileActions}
              />
            } 
          />
        </Routes>
      </div>

      {showTokenModal && (
        <TokenModal
          onSubmit={handleTokenSubmit}
          onClose={() => setShowTokenModal(false)}
        />
      )}
    </>
  );
}

/**
 * Modal for entering authentication token.
 * @param {Object} props
 * @param {Function} props.onSubmit - Callback when token is submitted
 * @param {Function} props.onClose - Callback to close modal
 */
function TokenModal({ onSubmit, onClose }) {
  const [tokenValue, setTokenValue] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (tokenValue.trim()) {
      onSubmit(tokenValue.trim());
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h3>Enter Authentication Token</h3>
        <form onSubmit={handleSubmit}>
          <input
            type="password"
            value={tokenValue}
            onChange={(e) => setTokenValue(e.target.value)}
            placeholder="Enter token"
            autoFocus
            className="input"
          />
          <div className="modal-actions">
            <button type="button" onClick={onClose} className="btn">
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Submit
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default App;
