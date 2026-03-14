"""
FileShare Backend API
A Flask-based RESTful API for file management operations.
"""

import os
from pathlib import Path
from flask import Flask, request, send_from_directory, abort, jsonify
from flask_cors import CORS
import mimetypes
import shutil
import socket
from dotenv import load_dotenv

# Get the project root directory (parent of backend/)
PROJECT_ROOT = Path(__file__).parent.parent

# Load environment variables from .env file in project root
load_dotenv(PROJECT_ROOT / ".env")

# ====== Configuration ======
# Handle SHARE_DIR: if relative path, resolve from project root; if absolute, use as-is
share_dir_value = os.environ.get("SHARE_DIR", "shared")
if Path(share_dir_value).is_absolute():
    SHARE_DIR = Path(share_dir_value)
else:
    # Relative paths are resolved from project root, not current working directory
    SHARE_DIR = (PROJECT_ROOT / share_dir_value).resolve()

MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "1000"))
ALLOW_DELETE = os.environ.get("ALLOW_DELETE", "1") == "1"
TOKEN = os.environ.get("FILESHARE_TOKEN", "")
PORT = int(os.environ.get("PORT", "5001"))
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
# ===========================

app = Flask(__name__)

# Configure CORS
if CORS_ORIGINS == "*":
    CORS(app, origins="*")  # Allow all origins (development)
else:
    # Parse comma-separated origins
    origins_list = [origin.strip() for origin in CORS_ORIGINS.split(",")]
    CORS(app, origins=origins_list)  # Allow specific origins (production)

app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

# Ensure shared directory exists
SHARE_DIR.mkdir(parents=True, exist_ok=True)


# ====== Security Functions ======
def require_token(token: str) -> None:
    """Validate authentication token if configured."""
    if TOKEN and token != TOKEN:
        abort(401, description="Unauthorized: Invalid or missing token")


def safe_path(subpath: str) -> Path:
    """
    Validates and returns a safe path within SHARE_DIR.
    Prevents path traversal attacks.
    """
    if not subpath:
        return SHARE_DIR

    # Normalize and resolve the path
    full_path = (SHARE_DIR / subpath).resolve()

    # Security check: ensure the path is within SHARE_DIR
    try:
        full_path.relative_to(SHARE_DIR)
    except ValueError:
        abort(403, description="Access denied: Path outside shared directory")

    return full_path


def safe_filename(name: str) -> str:
    """Sanitize filename to prevent path traversal."""
    base = os.path.basename(name)
    if base != name or base in ("", ".", "..") or "/" in name or "\\" in name:
        abort(400, description="Invalid filename")
    return base


# ====== Utility Functions ======
def get_system_ip() -> str:
    """Get the local network IP address from en0 interface."""
    try:
        import subprocess
        import re

        # Use ifconfig en0 to get WiFi/Ethernet IP (macOS/Linux)
        result = subprocess.check_output(
            ["ifconfig", "en0"], text=True, stderr=subprocess.DEVNULL
        )
        # Extract IPv4 address
        match = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)", result)
        if match:
            ip = match.group(1)
            return ip
    except Exception as e:
        print(f"Error getting IP from en0: {e}")
        return "127.0.0.1"


def human_size(n: int) -> str:
    """Convert bytes to human-readable format."""
    units = ["B", "KB", "MB", "GB", "TB"]
    f = float(n)
    for u in units:
        if f < 1024 or u == units[-1]:
            return f"{f:.1f} {u}" if u != "B" else f"{int(f)} {u}"
        f /= 1024


def get_file_type(path: Path) -> str:
    """Get human-readable file type."""
    if path.is_dir():
        return "folder"

    mime_type, _ = mimetypes.guess_type(str(path))
    if mime_type:
        return mime_type.split("/")[0]

    ext = path.suffix[1:].lower() if path.suffix else "file"
    return ext if ext else "file"


def get_file_info(path: Path) -> dict:
    """Get detailed information about a file or directory."""
    stat = path.stat()
    is_dir = path.is_dir()

    return {
        "name": path.name,
        "type": get_file_type(path),
        "is_dir": is_dir,
        "size": 0 if is_dir else stat.st_size,
        "size_h": "--" if is_dir else human_size(stat.st_size),
        "modified": int(stat.st_mtime),
        "permissions": oct(stat.st_mode)[-3:],
    }


def list_directory(dir_path: Path) -> list:
    """List all files and folders in a directory."""
    items = []

    try:
        for p in sorted(
            dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())
        ):
            items.append(get_file_info(p))
    except PermissionError:
        abort(403, description="Permission denied")
    except Exception as e:
        print(f"Error listing directory: {e}")
        abort(500, description="Error reading directory")

    return items


# ====== API Routes ======


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify(
        {
            "status": "ok",
            "share_dir": str(SHARE_DIR),
            "max_upload_mb": MAX_UPLOAD_MB,
            "allow_delete": ALLOW_DELETE,
            "token_required": bool(TOKEN),
            "ip": get_system_ip(),
            "port": PORT,
        }
    )


@app.route("/api/system-info", methods=["GET"])
def system_info():
    """Get system information including IP address."""
    return jsonify(
        {
            "success": True,
            "ip": get_system_ip(),
            "port": PORT,
        }
    )


@app.route("/api/files", methods=["GET"])
def list_files():
    """List files and folders in a directory."""
    subpath = request.args.get("path", "").strip()
    dir_path = safe_path(subpath)

    if not dir_path.exists():
        return jsonify({"error": "Directory not found"}), 404

    if not dir_path.is_dir():
        return jsonify({"error": "Not a directory"}), 400

    files = list_directory(dir_path)

    return jsonify(
        {
            "success": True,
            "path": subpath,
            "files": files,
            "parent": (
                str(dir_path.parent.relative_to(SHARE_DIR))
                if dir_path != SHARE_DIR
                else None
            ),
        }
    )


@app.route("/api/upload", methods=["POST"])
def upload_file():
    """Upload a file to the server."""
    require_token(request.form.get("token", ""))

    uploaded_file = request.files.get("file")
    if not uploaded_file or not uploaded_file.filename:
        abort(400, description="No file provided")

    subpath = request.form.get("path", "").strip()
    target_dir = safe_path(subpath)

    if not target_dir.exists():
        target_dir.mkdir(parents=True, exist_ok=True)

    filename = safe_filename(uploaded_file.filename)
    dest = target_dir / filename

    # Handle duplicate filenames
    if dest.exists():
        stem, suffix = dest.stem, dest.suffix
        counter = 1
        while True:
            candidate = target_dir / f"{stem}_{counter}{suffix}"
            if not candidate.exists():
                dest = candidate
                break
            counter += 1

    uploaded_file.save(dest)

    return jsonify(
        {
            "success": True,
            "filename": dest.name,
            "path": str(dest.relative_to(SHARE_DIR)),
        }
    )


@app.route("/api/download", methods=["GET"])
def download_file():
    """Download a file from the server."""
    subpath = request.args.get("path", "").strip()
    if not subpath:
        abort(400, description="No file path provided")

    file_path = safe_path(subpath)

    if not file_path.exists() or not file_path.is_file():
        abort(404, description="File not found")

    return send_from_directory(file_path.parent, file_path.name, as_attachment=True)


@app.route("/api/create-folder", methods=["POST"])
def create_folder():
    """Create a new folder."""
    data = request.get_json()
    require_token(data.get("token", ""))

    folder_name = safe_filename(data.get("name", "").strip())
    if not folder_name:
        abort(400, description="Invalid folder name")

    subpath = data.get("path", "").strip()
    parent_dir = safe_path(subpath)

    new_folder = parent_dir / folder_name

    if new_folder.exists():
        abort(400, description="Folder already exists")

    new_folder.mkdir(parents=True, exist_ok=True)

    return jsonify(
        {
            "success": True,
            "name": folder_name,
            "path": str(new_folder.relative_to(SHARE_DIR)),
        }
    )


@app.route("/api/delete", methods=["POST"])
def delete_items():
    """Delete files or folders."""
    if not ALLOW_DELETE:
        abort(403, description="Delete operation not allowed")

    data = request.get_json()
    require_token(data.get("token", ""))

    items = data.get("items", [])
    if not items:
        abort(400, description="No items specified")

    deleted = []
    errors = []

    for item_path in items:
        try:
            full_path = safe_path(item_path)
            if full_path.exists():
                if full_path.is_file():
                    full_path.unlink()
                    deleted.append(item_path)
                elif full_path.is_dir():
                    shutil.rmtree(full_path)
                    deleted.append(item_path)
            else:
                errors.append({"path": item_path, "error": "Not found"})
        except Exception as e:
            errors.append({"path": item_path, "error": str(e)})

    return jsonify(
        {
            "success": len(errors) == 0,
            "deleted": deleted,
            "errors": errors,
        }
    )


@app.route("/api/rename", methods=["POST"])
def rename_item():
    """Rename a file or folder."""
    data = request.get_json()
    require_token(data.get("token", ""))

    old_path = data.get("old_path", "").strip()
    new_name = safe_filename(data.get("new_name", "").strip())

    if not old_path or not new_name:
        abort(400, description="Invalid parameters")

    source = safe_path(old_path)
    if not source.exists():
        abort(404, description="Item not found")

    destination = source.parent / new_name
    if destination.exists():
        abort(400, description="An item with that name already exists")

    source.rename(destination)

    return jsonify(
        {
            "success": True,
            "new_path": str(destination.relative_to(SHARE_DIR)),
        }
    )


@app.errorhandler(400)
@app.errorhandler(401)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(413)
@app.errorhandler(500)
def handle_error(error):
    """Handle HTTP errors with consistent JSON response."""
    return jsonify(
        {
            "success": False,
            "error": error.description if hasattr(error, "description") else str(error),
            "code": error.code if hasattr(error, "code") else 500,
        }
    ), (error.code if hasattr(error, "code") else 500)


if __name__ == "__main__":
    print("🚀 FileShare Backend API")
    print(f"📁 Shared directory: {SHARE_DIR}")
    print(f"📊 Max upload size: {MAX_UPLOAD_MB} MB")
    print(f"🔒 Token auth: {'Enabled' if TOKEN else 'Disabled'}")
    print(f"🗑️  Delete allowed: {'Yes' if ALLOW_DELETE else 'No'}")
    print()
    print(f"Starting server on http://0.0.0.0:{PORT}")
    print("Press Ctrl+C to stop")
    print()

    app.run(host="0.0.0.0", port=PORT, debug=False)
