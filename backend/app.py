"""FileShare Backend API.

A Flask-based RESTful API for file management operations.
"""

import mimetypes
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, abort, jsonify, request, send_file, send_from_directory
from flask_cors import CORS

# Get the project root directory (parent of backend/)
PROJECT_ROOT = Path(__file__).parent.parent

# Load environment variables from .env file in project root
load_dotenv(PROJECT_ROOT / ".env")

# Constants
BYTES_PER_KB = 1024
DEFAULT_IP = "127.0.0.1"
NETWORK_INTERFACE = "en0"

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
ALLOW_RENAME = os.environ.get("ALLOW_RENAME", "0") == "1"
ALLOW_MOVE = os.environ.get("ALLOW_MOVE", "0") == "1"
ALLOW_COPY = os.environ.get("ALLOW_COPY", "0") == "1"
ALLOW_SHOW_HIDDEN = os.environ.get("ALLOW_SHOW_HIDDEN", "0") == "1"
TOKEN = os.environ.get("FILESHARE_TOKEN", "")
PORT = int(os.environ.get("PORT", "5001"))
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")

# Parse restricted directories (semicolon-separated)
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
# ===========================

app = Flask(__name__)

# Configure CORS
if CORS_ORIGINS == "*":
    CORS(app, origins="*")  # Allow all origins (development)
else:
    # Parse comma-separated origins
    origins_list = [origin.strip() for origin in CORS_ORIGINS.split(",")]
    CORS(app, origins=origins_list)  # Allow specific origins (production)

app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * BYTES_PER_KB * BYTES_PER_KB

# Ensure shared directory exists
SHARE_DIR.mkdir(parents=True, exist_ok=True)


# ====== Security Functions ======
def require_token(token: str) -> None:
    """Validate authentication token if configured.

    Args:
        token: The token to validate.

    Raises:
        401 error if token is invalid or missing.
    """
    if TOKEN and token != TOKEN:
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
    if not RESTRICTED_DIRS:
        return False

    resolved_path = path.resolve()

    for restricted_dir in RESTRICTED_DIRS:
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
        rel_path = path.relative_to(SHARE_DIR)
        # Check each part of the relative path
        for part in rel_path.parts:
            if part.startswith('.'):
                return True
    except ValueError:
        # path is not under SHARE_DIR, shouldn't happen due to safe_path check
        pass
    
    return False


# ====== Utility Functions ======
def get_system_ip() -> str:
    """Get the local network IP address from en0 interface.

    Returns:
        str: The IPv4 address if found, otherwise '127.0.0.1'.
    """
    try:
        # Use ifconfig en0 to get WiFi/Ethernet IP (macOS/Linux)
        result = subprocess.check_output(
            ["ifconfig", NETWORK_INTERFACE], text=True, stderr=subprocess.DEVNULL
        )
        # Extract IPv4 address
        match = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)", result)
        if match:
            ip = match.group(1)
            return ip
    except Exception as e:
        print(f"Error getting IP from {NETWORK_INTERFACE}: {e}")
        return DEFAULT_IP


def human_size(n: int) -> str:
    """Convert bytes to human-readable format.

    Args:
        n: Number of bytes.

    Returns:
        str: Human-readable size string (e.g., '1.5 MB').
    """
    units = ["B", "KB", "MB", "GB", "TB"]
    f = float(n)
    for u in units:
        if f < BYTES_PER_KB or u == units[-1]:
            return f"{f:.1f} {u}" if u != "B" else f"{int(f)} {u}"
        f /= BYTES_PER_KB


def get_file_type(path: Path) -> str:
    """Get human-readable file type.

    Args:
        path: Path object to analyze.

    Returns:
        str: File type description.
    """
    if path.is_dir():
        return "Folder"

    # Get MIME type and extension
    mime_type, _ = mimetypes.guess_type(str(path))
    ext = path.suffix[1:].lower() if path.suffix else ""

    # Map common file types to readable names
    type_map = {
        # Documents
        "pdf": "PDF Document",
        "doc": "Word Document",
        "docx": "Word Document",
        "xls": "Excel Spreadsheet",
        "xlsx": "Excel Spreadsheet",
        "ppt": "PowerPoint Presentation",
        "pptx": "PowerPoint Presentation",
        "txt": "Text File",
        "rtf": "Rich Text File",
        "odt": "OpenDocument Text",
        "ods": "OpenDocument Spreadsheet",
        
        # Images
        "jpg": "JPEG Image",
        "jpeg": "JPEG Image",
        "png": "PNG Image",
        "gif": "GIF Image",
        "bmp": "Bitmap Image",
        "svg": "SVG Image",
        "ico": "Icon File",
        "webp": "WebP Image",
        "tiff": "TIFF Image",
        "tif": "TIFF Image",
        
        # Videos
        "mp4": "MP4 Video",
        "avi": "AVI Video",
        "mov": "QuickTime Video",
        "mkv": "MKV Video",
        "wmv": "Windows Media Video",
        "flv": "Flash Video",
        "webm": "WebM Video",
        "m4v": "MPEG-4 Video",
        
        # Audio
        "mp3": "MP3 Audio",
        "wav": "WAV Audio",
        "flac": "FLAC Audio",
        "aac": "AAC Audio",
        "ogg": "Ogg Audio",
        "wma": "Windows Media Audio",
        "m4a": "MPEG-4 Audio",
        
        # Archives
        "zip": "ZIP Archive",
        "rar": "RAR Archive",
        "7z": "7-Zip Archive",
        "tar": "TAR Archive",
        "gz": "GZ Archive",
        "bz2": "BZ2 Archive",
        "xz": "XZ Archive",
        
        # Code
        "py": "Python File",
        "js": "JavaScript File",
        "jsx": "React JSX File",
        "ts": "TypeScript File",
        "tsx": "React TSX File",
        "java": "Java File",
        "c": "C Source File",
        "cpp": "C++ Source File",
        "h": "C Header File",
        "hpp": "C++ Header File",
        "cs": "C# File",
        "php": "PHP File",
        "rb": "Ruby File",
        "go": "Go File",
        "rs": "Rust File",
        "swift": "Swift File",
        "kt": "Kotlin File",
        
        # Web
        "html": "HTML File",
        "htm": "HTML File",
        "css": "CSS File",
        "scss": "SCSS File",
        "sass": "Sass File",
        "less": "Less File",
        "json": "JSON File",
        "xml": "XML File",
        "yaml": "YAML File",
        "yml": "YAML File",
        
        # Fonts
        "ttf": "TrueType Font",
        "otf": "OpenType Font",
        "woff": "WOFF Font",
        "woff2": "WOFF2 Font",
        
        # Other
        "md": "Markdown File",
        "log": "Log File",
        "sql": "SQL File",
        "db": "Database File",
        "sqlite": "SQLite Database",
        "csv": "CSV File",
        "tsv": "TSV File",
        "ini": "INI Configuration",
        "cfg": "Configuration File",
        "conf": "Configuration File",
        "sh": "Shell Script",
        "bat": "Batch Script",
        "exe": "Executable File",
        "dll": "DLL Library",
        "iso": "ISO Disk Image",
        "dmg": "DMG Disk Image",
    }

    # Check extension-based type first
    if ext in type_map:
        return type_map[ext]

    # Fallback to MIME type categories
    if mime_type:
        main_type = mime_type.split("/")[0]
        if main_type == "image":
            return "Image File"
        elif main_type == "video":
            return "Video File"
        elif main_type == "audio":
            return "Audio File"
        elif main_type == "text":
            return "Text File"
        elif main_type == "application":
            sub_type = mime_type.split("/")[1]
            if "pdf" in sub_type:
                return "PDF Document"
            elif "zip" in sub_type or "compressed" in sub_type:
                return "Archive File"
            elif "json" in sub_type:
                return "JSON File"
            elif "xml" in sub_type:
                return "XML File"
            return "Application File"

    # Final fallback - show extension or generic file
    if ext:
        return f"{ext.upper()} File"
    return "File"


def get_file_info(path: Path) -> dict:
    """Get detailed information about a file or directory.

    Args:
        path: Path object to analyze.

    Returns:
        dict: File information including name, type, size, etc.
    """
    stat = path.stat()
    is_dir = path.is_dir()
    
    # Mark as restricted if in restricted directory OR if it's a hidden file
    is_restricted = is_path_restricted(path) or path.name.startswith('.')

    return {
        "name": path.name,
        "type": get_file_type(path),
        "is_dir": is_dir,
        "size": 0 if is_dir else stat.st_size,
        "size_h": "--" if is_dir else human_size(stat.st_size),
        "modified": int(stat.st_mtime),
        "permissions": oct(stat.st_mode)[-3:],
        "restricted": is_restricted,
    }


def list_directory(dir_path: Path, show_hidden: bool = False) -> list:
    """List all files and folders in a directory.

    Args:
        dir_path: Path to directory to list.
        show_hidden: Whether to include hidden files/directories.

    Returns:
        list: List of file information dictionaries.
    """
    items = []

    try:
        for p in sorted(
            dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())
        ):
            # Filter hidden files based on parameter
            if not show_hidden and p.name.startswith("."):
                continue
            # Include restricted directories in listing (they will be marked as restricted)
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
            "allow_rename": ALLOW_RENAME,
            "allow_move": ALLOW_MOVE,
            "allow_copy": ALLOW_COPY,
            "allow_show_hidden": ALLOW_SHOW_HIDDEN,
            "token_required": bool(TOKEN),
            "ip": get_system_ip(),
            "port": PORT,
        }
    )


@app.route("/api/files", methods=["GET"])
def list_files():
    """List files and folders in a directory."""
    subpath = request.args.get("path", "").strip()
    show_hidden = request.args.get("show_hidden", "false").lower() == "true"
    
    dir_path = safe_path(subpath)

    if not dir_path.exists():
        return jsonify({"error": "Directory not found"}), 404

    if not dir_path.is_dir():
        return jsonify({"error": "Not a directory"}), 400

    files = list_directory(dir_path, show_hidden=show_hidden)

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
    relative_path = request.form.get("relative_path", "").strip()
    
    # If relative_path is provided, combine it with subpath to support folder uploads
    if relative_path:
        # Normalize relative_path (replace backslashes with forward slashes)
        relative_path = relative_path.replace("\\", "/")
        full_subpath = os.path.join(subpath, relative_path) if subpath else relative_path
        target_dir = safe_path(full_subpath)
        # Extract just the filename from the uploaded file (it might contain path separators)
        filename = os.path.basename(uploaded_file.filename)
        # Validate the basename doesn't have path traversal attempts
        if filename in ("", ".", "..") or "\\" in filename:
            abort(400, description="Invalid filename")
    else:
        target_dir = safe_path(subpath)
        # For regular uploads, use safe_filename validation
        filename = safe_filename(uploaded_file.filename)

    # Create all necessary parent directories
    if not target_dir.exists():
        target_dir.mkdir(parents=True, exist_ok=True)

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

    # Check if path contains hidden components when ALLOW_SHOW_HIDDEN is disabled
    if not ALLOW_SHOW_HIDDEN and contains_hidden_component(file_path):
        abort(403, description="Access to hidden files is not allowed")

    return send_from_directory(file_path.parent, file_path.name, as_attachment=True)


@app.route("/api/download-folder", methods=["GET"])
def download_folder():
    """Download a folder as a ZIP archive."""
    subpath = request.args.get("path", "").strip()
    if not subpath:
        abort(400, description="No folder path provided")

    folder_path = safe_path(subpath)

    if not folder_path.exists():
        abort(404, description="Folder not found")
    
    if not folder_path.is_dir():
        abort(400, description="Path is not a folder")

    # Check if path contains hidden components when ALLOW_SHOW_HIDDEN is disabled
    if not ALLOW_SHOW_HIDDEN and contains_hidden_component(folder_path):
        abort(403, description="Access to hidden folders is not allowed")

    # Check if path is in a restricted directory
    if is_path_restricted(folder_path):
        abort(403, description="Cannot download restricted folders")

    # Create a temporary ZIP file
    try:
        # Create temp file in the system temp directory
        temp_fd, temp_zip_path = tempfile.mkstemp(suffix='.zip', prefix='fileshare_')
        os.close(temp_fd)  # Close the file descriptor, we'll use the path
        
        # Create ZIP archive
        with zipfile.ZipFile(temp_zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Walk through the directory and add all files
            for root, dirs, files in os.walk(folder_path):
                # Filter out hidden files/folders if needed
                if not ALLOW_SHOW_HIDDEN:
                    # Remove hidden directories from traversal
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                    # Filter out hidden files
                    files = [f for f in files if not f.startswith('.')]
                
                for file in files:
                    file_path = Path(root) / file
                    # Calculate the archive name (relative to the folder being zipped)
                    arcname = file_path.relative_to(folder_path.parent)
                    zipf.write(file_path, arcname)
        
        # Get a clean folder name for the download
        folder_name = folder_path.name
        download_name = f"{folder_name}.zip"
        
        # Send the file and schedule cleanup
        response = send_file(
            temp_zip_path,
            mimetype='application/zip',
            as_attachment=True,
            download_name=download_name
        )
        
        # Add a callback to clean up the temp file after sending
        @response.call_on_close
        def cleanup():
            try:
                if os.path.exists(temp_zip_path):
                    os.unlink(temp_zip_path)
            except Exception as e:
                print(f"Error cleaning up temp file: {e}")
        
        return response
        
    except Exception as e:
        # Clean up temp file on error
        try:
            if 'temp_zip_path' in locals() and os.path.exists(temp_zip_path):
                os.unlink(temp_zip_path)
        except:
            pass
        abort(500, description=f"Error creating ZIP archive: {str(e)}")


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
            # Check if path contains hidden components when ALLOW_SHOW_HIDDEN is disabled
            if not ALLOW_SHOW_HIDDEN and contains_hidden_component(full_path):
                errors.append(
                    {
                        "path": item_path,
                        "error": "Cannot delete hidden files (access restricted)",
                    }
                )
                continue

            # Check if path is in a restricted directory
            if is_path_restricted(full_path):
                errors.append(
                    {
                        "path": item_path,
                        "error": "Cannot delete items in restricted directory",
                    }
                )
                continue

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
    if not ALLOW_RENAME:
        abort(403, description="Rename operation not allowed")

    data = request.get_json()
    require_token(data.get("token", ""))

    old_path = data.get("old_path", "").strip()
    new_name = safe_filename(data.get("new_name", "").strip())

    if not old_path or not new_name:
        abort(400, description="Invalid parameters")

    source = safe_path(old_path)
    if not source.exists():
        abort(404, description="Item not found")

    # Check if source contains hidden components when ALLOW_SHOW_HIDDEN is disabled
    if not ALLOW_SHOW_HIDDEN and contains_hidden_component(source):
        abort(403, description="Cannot rename hidden files (access restricted)")

    # Check if new name is hidden when ALLOW_SHOW_HIDDEN is disabled
    if not ALLOW_SHOW_HIDDEN and new_name.startswith('.'):
        abort(403, description="Cannot rename to hidden files (access restricted)")

    # Check if source is in a restricted directory
    if is_path_restricted(source):
        abort(403, description="Cannot rename items in restricted directory")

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


@app.route("/api/move", methods=["POST"])
def move_items():
    """Move files or folders to a different directory."""
    if not ALLOW_MOVE:
        abort(403, description="Move operation not allowed")

    data = request.get_json()
    require_token(data.get("token", ""))

    items = data.get("items", [])
    dest_path = data.get("dest_path", "").strip()

    if not items:
        abort(400, description="No items specified")

    destination_dir = safe_path(dest_path)
    if not destination_dir.exists():
        abort(404, description="Destination directory not found")
    if not destination_dir.is_dir():
        abort(400, description="Destination must be a directory")

    moved = []
    errors = []

    for item_path in items:
        try:
            source = safe_path(item_path)
            if not source.exists():
                errors.append({"path": item_path, "error": "Not found"})
                continue

            # Check if source is in a restricted directory
            if is_path_restricted(source):
                errors.append(
                    {
                        "path": item_path,
                        "error": "Cannot move items from restricted directory",
                    }
                )
                continue

            # Prevent moving to a subdirectory of itself
            try:
                destination_dir.relative_to(source)
                errors.append(
                    {
                        "path": item_path,
                        "error": "Cannot move to subdirectory of itself",
                    }
                )
                continue
            except ValueError:
                pass  # Not a subdirectory, OK to proceed

            dest = destination_dir / source.name
            if dest.exists():
                errors.append(
                    {"path": item_path, "error": "Item already exists in destination"}
                )
                continue

            shutil.move(str(source), str(dest))
            moved.append(
                {"old_path": item_path, "new_path": str(dest.relative_to(SHARE_DIR))}
            )
        except Exception as e:
            errors.append({"path": item_path, "error": str(e)})

    return jsonify(
        {
            "success": len(errors) == 0,
            "moved": moved,
            "errors": errors,
        }
    )


@app.route("/api/copy", methods=["POST"])
def copy_items():
    """Copy files or folders to a different directory."""
    if not ALLOW_COPY:
        abort(403, description="Copy operation not allowed")

    data = request.get_json()
    require_token(data.get("token", ""))

    items = data.get("items", [])
    dest_path = data.get("dest_path", "").strip()

    if not items:
        abort(400, description="No items specified")

    destination_dir = safe_path(dest_path)
    if not destination_dir.exists():
        abort(404, description="Destination directory not found")
    if not destination_dir.is_dir():
        abort(400, description="Destination must be a directory")

    copied = []
    errors = []

    for item_path in items:
        try:
            source = safe_path(item_path)
            if not source.exists():
                errors.append({"path": item_path, "error": "Not found"})
                continue

            # Check if source contains hidden components when ALLOW_SHOW_HIDDEN is disabled
            if not ALLOW_SHOW_HIDDEN and contains_hidden_component(source):
                errors.append(
                    {
                        "path": item_path,
                        "error": "Cannot copy hidden files (access restricted)",
                    }
                )
                continue

            # Check if source is in a restricted directory
            if is_path_restricted(source):
                errors.append(
                    {
                        "path": item_path,
                        "error": "Cannot copy items from restricted directory",
                    }
                )
                continue

            dest = destination_dir / source.name

            # Handle duplicate names
            if dest.exists():
                stem = source.stem if source.is_file() else source.name
                suffix = source.suffix if source.is_file() else ""
                counter = 1
                while True:
                    if source.is_file():
                        candidate = destination_dir / f"{stem}_copy{counter}{suffix}"
                    else:
                        candidate = destination_dir / f"{stem}_copy{counter}"
                    if not candidate.exists():
                        dest = candidate
                        break
                    counter += 1

            if source.is_file():
                shutil.copy2(str(source), str(dest))
            else:
                shutil.copytree(str(source), str(dest))

            copied.append(
                {"old_path": item_path, "new_path": str(dest.relative_to(SHARE_DIR))}
            )
        except Exception as e:
            errors.append({"path": item_path, "error": str(e)})

    return jsonify(
        {
            "success": len(errors) == 0,
            "copied": copied,
            "errors": errors,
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
