import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import FilePane from './components/FilePane';
import Toolbar from './components/Toolbar';
import { api } from './services/api';
import './App.css';

function App() {
  const [config, setConfig] = useState(null);
  const [leftPath, setLeftPath] = useState('');
  const [rightPath, setRightPath] = useState('');
  const [token, setToken] = useState('');
  const [showTokenModal, setShowTokenModal] = useState(false);

  useEffect(() => {
    loadConfig();
  }, []);

  const loadConfig = async () => {
    try {
      const data = await api.getHealth();
      setConfig(data);
    } catch (error) {
      console.error('Failed to load config:', error);
    }
  };

  const handleTokenSubmit = (newToken) => {
    setToken(newToken);
    setShowTokenModal(false);
  };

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
      <Header config={config} />
      <Toolbar 
        config={config}
        onTokenClick={() => setShowTokenModal(true)}
      />
      <div className="main-content">
        <FilePane
          title="Local Files"
          side="left"
          currentPath={leftPath}
          onPathChange={setLeftPath}
          config={config}
          token={token}
          isLocal={true}
        />
        <div className="divider" />
        <FilePane
          title="Remote Files"
          side="right"
          currentPath={rightPath}
          onPathChange={setRightPath}
          config={config}
          token={token}
          isLocal={false}
        />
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
