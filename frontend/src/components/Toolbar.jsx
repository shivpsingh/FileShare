import React from 'react';
import { Key, Info } from 'lucide-react';
import './Toolbar.css';

/**
 * Toolbar component with authentication and info display.
 * @param {Object} props
 * @param {Object} props.config - Configuration object  from backend
 * @param {Function} props.onTokenClick - Callback when token button is clicked
 */
function Toolbar({ config, onTokenClick }) {
  return (
    <div className="toolbar">
      <div className="toolbar-section">
        {config.token_required && (
          <button className="btn" onClick={onTokenClick} title="Set Authentication Token">
            <Key size={16} />
            Set Token
          </button>
        )}
      </div>
      
      <div className="toolbar-section">
        <div className="info-text">
          <Info size={14} />
          <span>Max upload: {config.max_upload_mb} MB</span>
          {!config.allow_delete && <span>• Delete disabled</span>}
        </div>
      </div>
    </div>
  );
}

export default Toolbar;
