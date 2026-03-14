import React from 'react';
import { Folder } from 'lucide-react';
import './Header.css';

/**
 * Header component displaying app branding and system information.
 * @param {Object} props
 * @param {Object} props.config - Configuration object from backend
 */
function Header({ config }) {
  return (
    <header className="header">
      <div className="header-left">
        <Folder size={24} />
        <div>
          <h1>FileShare</h1>
          <span className="subtitle">Remote File Manager</span>
        </div>
      </div>
      <div className="header-right">
        {config.ip && (
          <div className="info-badge">
            <span>🌐 {config.ip}:{config.port}</span>
          </div>
        )}
        <div className="info-badge">
          <span>📁 {config.share_dir}</span>
        </div>
        {config.token_required && (
          <div className="info-badge">
            <span>🔒 Auth Required</span>
          </div>
        )}
      </div>
    </header>
  );
}

export default Header;
