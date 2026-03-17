import React from 'react';
import { Folder, FileText } from 'lucide-react';
import { useLocation } from 'react-router-dom';
import './Header.css';

/**
 * Header component displaying app branding, system information, and file actions.
 * @param {Object} props
 * @param {Object} props.config - Configuration object from backend
 * @param {React.ReactNode} props.actions - File operation buttons
 */
function Header({ config, actions }) {
  const location = useLocation();
  const isGistsPage = location.pathname === '/gists';

  const handleGistsClick = () => {
    window.open('/gists', '_blank');
  };

  return (
    <header className="header">
      <div className="header-left">
        <Folder size={24} />
        <div>
          <h1>FileShare</h1>
          <span className="subtitle">{isGistsPage ? 'Code Snippets & Notes' : 'Remote File Manager'}</span>
        </div>
      </div>
      <div className="header-center">
        {actions}
      </div>
      <div className="header-right">
        {!isGistsPage && (
          <button className="btn btn-gists" onClick={handleGistsClick} title="Open Gists">
            <FileText size={16} />
            Gists
          </button>
        )}
        <div className="info-badge">
          <span>📤 Max: {config.max_upload_mb}MB</span>
        </div>
        {config.ip && (
          <div className="info-badge">
            <span>🌐 {config.ip}:{config.port}</span>
          </div>
        )}
        {config.token_required && (
          <div className="info-badge">
            <span>🔒 Auth</span>
          </div>
        )}
      </div>
    </header>
  );
}

export default Header;
