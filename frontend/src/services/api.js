import axios from 'axios';

/**
 * API Service for FileShare Backend
 * 
 * Provides a comprehensive client for all backend file operations including:
 * - File and folder listing
 * - File upload (single, multiple, and folder upload support)
 * - File and folder download
 * - File operations: create, delete, rename, move, copy
 * 
 * The service automatically handles:
 * - Dynamic base URL determination (localhost vs IP access)
 * - Authentication token injection
 * - Upload progress tracking
 * - Error handling and user-friendly error messages
 */

// Constants
const DEFAULT_BACKEND_PORT = 5001;
const DEFAULT_TIMEOUT = 30000;

/**
 * Dynamically determine backend URL based on current browser URL.
 * @returns {string} The API base URL
 */
const getApiBaseUrl = () => {
  // Allow override via environment variable
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL;
  }

  const hostname = window.location.hostname;
  const backendPort = DEFAULT_BACKEND_PORT;

  // If accessing via localhost, use relative path to leverage Vite proxy in dev mode
  if (hostname === 'localhost' || hostname === '127.0.0.1') {
    // In development, Vite proxy will handle /api requests
    // In production, these will go to the same origin
    return '/api';
  }

  // If accessing via IP address, use absolute URL to backend
  return `http://${hostname}:${backendPort}/api`;
};

const API_BASE_URL = getApiBaseUrl();

/**
 * Helper to get the base URL for constructing download URLs.
 * Uses same logic as getApiBaseUrl but as a function so URLs are dynamic.
 * @returns {string} The API base URL
 */
const getBaseUrlForDownloads = () => {
  const hostname = window.location.hostname;
  
  if (hostname === 'localhost' || hostname === '127.0.0.1') {
    return '/api';
  }
  
  return `http://${hostname}:${DEFAULT_BACKEND_PORT}/api`;
};

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: DEFAULT_TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * API client for FileShare backend operations.
 */
export const api = {
  /**
   * Health check endpoint.
   * @returns {Promise<Object>} Server health and configuration
   */
  async getHealth() {
    const { data } = await client.get('/health');
    return data;
  },

  /**
   * List files in a directory.
   * @param {string} path - Directory path
   * @param {boolean} showHidden - Whether to show hidden files
   * @returns {Promise<Object>} List of files and directories
   */
  async listFiles(path = '', showHidden = false) {
    const { data } = await client.get('/files', {
      params: { path, show_hidden: showHidden },
    });
    return data;
  },

  /**
   * Upload a file to the server.
   * @param {File} file - File object to upload
   * @param {string} path - Destination path
   * @param {string} token - Authentication token
   * @param {Function} onProgress - Optional callback for upload progress (0-100)
   * @param {string} relativePath - Optional relative path within the destination (for folder uploads)
   * @returns {Promise<Object>} Upload result
   */
  async uploadFile(file, path = '', token = '', onProgress = null, relativePath = '') {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('path', path);
    if (token) formData.append('token', token);
    if (relativePath) formData.append('relative_path', relativePath);

    const { data } = await client.post('/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(percentCompleted);
        }
      },
    });

    return data;
  },

  /**
   * Upload multiple files (for folder upload support).
   * @param {Array<{file: File, relativePath: string}>} fileList - Array of files with their relative paths
   * @param {string} path - Destination path
   * @param {string} token - Authentication token
   * @param {Function} onProgress - Optional callback for overall progress (0-100)
   * @returns {Promise<Object>} Upload result with success/error details
   */
  async uploadFolder(fileList, path = '', token = '', onProgress = null) {
    const totalFiles = fileList.length;
    let completedFiles = 0;
    const errors = [];

    for (const { file, relativePath } of fileList) {
      try {
        await this.uploadFile(file, path, token, null, relativePath);
        completedFiles++;
        
        if (onProgress) {
          const percentCompleted = Math.round((completedFiles / totalFiles) * 100);
          onProgress(percentCompleted, completedFiles, totalFiles, file.name);
        }
      } catch (error) {
        errors.push({ file: file.name, error: error.message });
        completedFiles++; // Still count as processed
        
        if (onProgress) {
          const percentCompleted = Math.round((completedFiles / totalFiles) * 100);
          onProgress(percentCompleted, completedFiles, totalFiles, file.name);
        }
      }
    }

    return {
      success: errors.length === 0,
      totalFiles,
      completedFiles,
      errors,
    };
  },

  /**
   * Get download URL for a file.
   * @param {string} path - File path
   * @returns {string} Download URL
   */
  getDownloadUrl(path) {
    return `${getBaseUrlForDownloads()}/download?path=${encodeURIComponent(path)}`;
  },

  /**
   * Get download URL for a folder (as ZIP).
   * @param {string} path - Folder path
   * @returns {string} Download URL
   */
  getFolderDownloadUrl(path) {
    return `${getBaseUrlForDownloads()}/download-folder?path=${encodeURIComponent(path)}`;
  },

  /**
   * Create a new folder.
   * @param {string} name - Folder name
   * @param {string} path - Parent directory path
   * @param {string} token - Authentication token
   * @returns {Promise<Object>} Creation result
   */
  async createFolder(name, path = '', token = '') {
    const { data } = await client.post('/create-folder', {
      name,
      path,
      token,
    });
    return data;
  },

  /**
   * Delete files or folders.
   * @param {string[]} items - Array of paths to delete
   * @param {string} token - Authentication token
   * @returns {Promise<Object>} Deletion result
   */
  async deleteItems(items, token = '') {
    const { data } = await client.post('/delete', {
      items,
      token,
    });
    return data;
  },

  /**
   * Rename a file or folder.
   * @param {string} oldPath - Current path
   * @param {string} newName - New name
   * @param {string} token - Authentication token
   * @returns {Promise<Object>} Rename result
   */
  async renameItem(oldPath, newName, token = '') {
    const { data } = await client.post('/rename', {
      old_path: oldPath,
      new_name: newName,
      token,
    });
    return data;
  },

  /**
   * Move files or folders to a different directory.
   * @param {string[]} items - Array of paths to move
   * @param {string} destPath - Destination directory path
   * @param {string} token - Authentication token
   * @returns {Promise<Object>} Move result
   */
  async moveItems(items, destPath, token = '') {
    const { data } = await client.post('/move', {
      items,
      dest_path: destPath,
      token,
    });
    return data;
  },

  /**
   * Copy files or folders to a different directory.
   * @param {string[]} items - Array of paths to copy
   * @param {string} destPath - Destination directory path
   * @param {string} token - Authentication token
   * @returns {Promise<Object>} Copy result
   */
  async copyItems(items, destPath, token = '') {
    const { data } = await client.post('/copy', {
      items,
      dest_path: destPath,
      token,
    });
    return data;
  },

  /**
   * List all gists.
   * @param {string} token - Authentication token
   * @returns {Promise<Object>} List of gists
   */
  async listGists(token = '') {
    const { data } = await client.get('/gists', {
      params: token ? { token } : {},
    });
    return data;
  },

  /**
   * Create a new gist.
   * @param {Object} gistData - Gist data
   * @param {string} gistData.title - Gist title
   * @param {string} gistData.content - Gist content
   * @param {string} token - Authentication token
   * @returns {Promise<Object>} Created gist
   */
  async createGist(gistData, token = '') {
    const { data } = await client.post('/gists', {
      ...gistData,
      token,
    });
    return data;
  },

  /**
   * Delete a gist by ID.
   * @param {string} gistId - Gist ID
   * @param {string} token - Authentication token
   * @returns {Promise<Object>} Deletion result
   */
  async deleteGist(gistId, token = '') {
    const { data } = await client.delete(`/gists/${gistId}`, {
      params: token ? { token } : {},
    });
    return data;
  },
};

// Error handling interceptor
// Transforms API errors into user-friendly messages
// Handles three types of errors:
// 1. Response errors (4xx, 5xx) - extracts error message from response
// 2. Request errors (no response) - indicates connectivity issue
// 3. Setup errors - generic error message
client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      // Server responded with error status
      const message = error.response.data?.error || error.message;
      throw new Error(message);
    } else if (error.request) {
      // Request made but no response received
      throw new Error('No response from server. Please check your connection.');
    } else {
      // Error setting up request
      throw new Error(error.message);
    }
  }
);
