"""Security functions for FileShare Backend.

Provides authentication, path validation, and access control.
"""

import os
from pathlib import Path

from flask import abort

from .config import Config


def require_token(token: str) -> None:
    """Validate authentication token if configured.

    Args:
        token: The token to validate.

    Raises:
        401 error if token is invalid or missing.
    """
    if Config.TOKEN and token != Config.TOKEN:
        abort(401, description="Unauthorized: Invalid or missing token")


def safe_path(subpath: str) -> Path:
    """Validate and return a safe path within SHARE_DIR.

    Prevents path traversal attacks by ensuring the resolved path
    is within the shared directory.

    Args:
        subpath: Relative path within the shared directory.

    Returns:
        Path: Validated absolute path within SHARE_DIR.

    Raises:
        403 error if path is outside shared directory.
    """
    if not subpath:
        return Config.SHARE_DIR

    # Normalize and resolve the path
    full_path = (Config.SHARE_DIR / subpath).resolve()

    # Security check: ensure the path is within SHARE_DIR
    try:
        full_path.relative_to(Config.SHARE_DIR)
    except ValueError:
        abort(403, description="Access denied: Path outside shared directory")

    return full_path


def safe_filename(name: str) -> str:
    """Sanitize filename to prevent path traversal.

    Args:
        name: Filename to sanitize.

    Returns:
        str: Sanitized basename.

    Raises:
        400 error if filename is invalid.
    """
    base = os.path.basename(name)
    if base != name or base in ("", ".", "..") or "/" in name or "\\" in name:
        abort(400, description="Invalid filename")
    return base


def is_path_restricted(path: Path) -> bool:
    """Check if a path is within a restricted directory.

    Args:
        path: Path to check.

    Returns:
        bool: True if path is in a restricted directory, False otherwise.
    """
    if not Config.RESTRICTED_DIRS:
        return False

    resolved_path = path.resolve()

    for restricted_dir in Config.RESTRICTED_DIRS:
        try:
            # Check if path is the restricted dir itself or a subdirectory
            resolved_path.relative_to(restricted_dir)
            return True
        except ValueError:
            # path is not under this restricted directory
            continue

    return False


def contains_hidden_component(path: Path) -> bool:
    """Check if a path contains any hidden file or directory component.

    Args:
        path: Path to check.

    Returns:
        bool: True if path contains any component starting with '.', False otherwise.
    """
    # Check all parts of the path relative to SHARE_DIR
    try:
        rel_path = path.relative_to(Config.SHARE_DIR)
        # Check each part of the relative path
        for part in rel_path.parts:
            if part.startswith("."):
                return True
    except ValueError:
        # path is not under SHARE_DIR, shouldn't happen due to safe_path check
        pass

    return False
