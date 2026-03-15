"""Configuration management for FileShare Backend.

Loads and manages all environment variables and application settings.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Get the project root directory (parent of backend/)
PROJECT_ROOT = Path(__file__).parent.parent

# Load environment variables from .env file in project root
load_dotenv(PROJECT_ROOT / ".env")

# Constants
BYTES_PER_KB = 1024
DEFAULT_IP = "127.0.0.1"
NETWORK_INTERFACE = "en0"


class Config:
    """Application configuration."""

    # Handle SHARE_DIR: if relative path, resolve from project root; if absolute, use as-is
    share_dir_value = os.environ.get("SHARE_DIR", "shared")
    if Path(share_dir_value).is_absolute():
        SHARE_DIR = Path(share_dir_value)
    else:
        # Relative paths are resolved from project root, not current working directory
        SHARE_DIR = (PROJECT_ROOT / share_dir_value).resolve()

    # File operation limits and permissions
    MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "1000"))
    ALLOW_DELETE = os.environ.get("ALLOW_DELETE", "1") == "1"
    ALLOW_RENAME = os.environ.get("ALLOW_RENAME", "0") == "1"
    ALLOW_MOVE = os.environ.get("ALLOW_MOVE", "0") == "1"
    ALLOW_COPY = os.environ.get("ALLOW_COPY", "0") == "1"
    ALLOW_SHOW_HIDDEN = os.environ.get("ALLOW_SHOW_HIDDEN", "0") == "1"

    # Authentication and network configuration
    TOKEN = os.environ.get("FILESHARE_TOKEN", "")
    PORT = int(os.environ.get("PORT", "5001"))
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")

    # Parse restricted directories (semicolon-separated)
    # Restricted directories cannot be modified but can be viewed
    restricted_dirs_value = os.environ.get("RESTRICTED_DIRS", "")
    RESTRICTED_DIRS = []
    if restricted_dirs_value:
        for dir_path in restricted_dirs_value.split(";"):
            dir_path = dir_path.strip()
            if not dir_path:
                continue
            # Handle relative or absolute paths
            if Path(dir_path).is_absolute():
                RESTRICTED_DIRS.append(Path(dir_path).resolve())
            else:
                RESTRICTED_DIRS.append((PROJECT_ROOT / dir_path).resolve())

    # Flask configuration
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * BYTES_PER_KB * BYTES_PER_KB

    @classmethod
    def init_app(cls):
        """Initialize application directories."""
        cls.SHARE_DIR.mkdir(parents=True, exist_ok=True)
