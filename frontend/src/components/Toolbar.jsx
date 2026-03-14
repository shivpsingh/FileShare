import React from 'react';
import { Key } from 'lucide-react';
import './Toolbar.css';

/**
 * Toolbar component with authentication.
 * @param {Object} props
 * @param {Object} props.config - Configuration object from backend
 * @param {Function} props.onTokenClick - Callback when token button is clicked
 */
function Toolbar({ config, onTokenClick }) {
  if (!config.token_required) {
    return null;
  }
  
  return (
    <div className="toolbar">
      <div className="toolbar-section">
        <button className="btn" onClick={onTokenClick} title="Set Authentication Token">
          <Key size={16} />
          Set Token
        </button>
      </div>
    </div>
  );
}

export default Toolbar;
