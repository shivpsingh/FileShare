import axios from 'axios';

// Dynamically determine backend URL based on current browser URL
const getApiBaseUrl = () => {
  // Allow override via environment variable
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL;
  }

  const hostname = window.location.hostname;
  const backendPort = 5001;
  console.log(`http://${hostname}:${backendPort}/api`);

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

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const api = {
  // Health check
  async getHealth() {
    const { data } = await client.get('/health');
    return data;
  },

  // Get system information
  async getSystemInfo() {
    const { data } = await client.get('/system-info');
    return data;
  },

  // File operations
  async listFiles(path = '') {
    const { data } = await client.get('/files', {
      params: { path },
    });
    return data;
  },

  async uploadFile(file, path = '', token = '') {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('path', path);
    if (token) formData.append('token', token);

    const { data } = await client.post('/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: (progressEvent) => {
        const percentCompleted = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total
        );
        // You can emit this via event emitter if needed
        console.log(`Upload progress: ${percentCompleted}%`);
      },
    });

    return data;
  },

  getDownloadUrl(path) {
    const hostname = window.location.hostname;
    const backendPort = 5001;
    
    // Use absolute URL with same logic as getApiBaseUrl
    let baseUrl;
    if (hostname === 'localhost' || hostname === '127.0.0.1') {
      baseUrl = '/api';
    } else {
      baseUrl = `http://${hostname}:${backendPort}/api`;
    }
    
    return `${baseUrl}/download?path=${encodeURIComponent(path)}`;
  },

  async createFolder(name, path = '', token = '') {
    const { data } = await client.post('/create-folder', {
      name,
      path,
      token,
    });
    return data;
  },

  async deleteItems(items, token = '') {
    const { data } = await client.post('/delete', {
      items,
      token,
    });
    return data;
  },

  async renameItem(oldPath, newName, token = '') {
    const { data } = await client.post('/rename', {
      old_path: oldPath,
      new_name: newName,
      token,
    });
    return data;
  },
};

// Error handling interceptor
client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      const message = error.response.data?.error || error.message;
      throw new Error(message);
    } else if (error.request) {
      throw new Error('No response from server. Please check your connection.');
    } else {
      throw new Error(error.message);
    }
  }
);
