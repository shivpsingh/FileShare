"""API routes for FileShare Backend.

Defines all REST API endpoints for file operations.
"""

import os
import shutil
import tempfile
import zipfile
import json
import uuid
from datetime import datetime
from pathlib import Path

from flask import Blueprint, abort, jsonify, request, send_file, send_from_directory

from .config import Config
from .security import (
    contains_hidden_component,
    is_path_restricted,
    require_token,
    safe_filename,
    safe_path,
)
from .utils import get_system_ip, list_directory

# Create Blueprint for API routes
api = Blueprint("api", __name__, url_prefix="/api")


@api.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify(
        {
            "status": "ok",
            "share_dir": str(Config.SHARE_DIR),
            "max_upload_mb": Config.MAX_UPLOAD_MB,
            "allow_delete": Config.ALLOW_DELETE,
            "allow_rename": Config.ALLOW_RENAME,
            "allow_move": Config.ALLOW_MOVE,
            "allow_copy": Config.ALLOW_COPY,
            "allow_show_hidden": Config.ALLOW_SHOW_HIDDEN,
            "token_required": bool(Config.TOKEN),
            "ip": get_system_ip(),
            "port": Config.PORT,
        }
    )


@api.route("/files", methods=["GET"])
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
                str(dir_path.parent.relative_to(Config.SHARE_DIR))
                if dir_path != Config.SHARE_DIR
                else None
            ),
        }
    )


@api.route("/upload", methods=["POST"])
def upload_file():
    """Upload a file to the server.

    Supports both single file uploads and folder uploads with relative paths.
    For folder uploads, creates necessary directory structure automatically.
    Handles duplicate filenames by appending counter (e.g., file_1.txt).

    Form Data:
        file: File to upload (required)
        path: Destination directory path (optional, default: root)
        relative_path: Relative path within destination for folder uploads (optional)
        token: Authentication token if required (optional)

    Returns:
        JSON with upload success status and file details
    """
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
        full_subpath = (
            os.path.join(subpath, relative_path) if subpath else relative_path
        )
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
            "path": str(dest.relative_to(Config.SHARE_DIR)),
        }
    )


@api.route("/download", methods=["GET"])
def download_file():
    """Download a file from the server."""
    subpath = request.args.get("path", "").strip()
    if not subpath:
        abort(400, description="No file path provided")

    file_path = safe_path(subpath)

    if not file_path.exists() or not file_path.is_file():
        abort(404, description="File not found")

    # Check if path contains hidden components when ALLOW_SHOW_HIDDEN is disabled
    if not Config.ALLOW_SHOW_HIDDEN and contains_hidden_component(file_path):
        abort(403, description="Access to hidden files is not allowed")

    return send_from_directory(file_path.parent, file_path.name, as_attachment=True)


@api.route("/download-folder", methods=["GET"])
def download_folder():
    """Download a folder as a ZIP archive.

    Creates a temporary ZIP file containing all folder contents (recursively).
    Respects ALLOW_SHOW_HIDDEN setting - excludes hidden files/folders if disabled.
    ZIP file is automatically cleaned up after download completes.

    Query Parameters:
        path: Folder path to download (required)

    Returns:
        ZIP file as attachment with folder name
    """
    subpath = request.args.get("path", "").strip()
    if not subpath:
        abort(400, description="No folder path provided")

    folder_path = safe_path(subpath)

    if not folder_path.exists():
        abort(404, description="Folder not found")

    if not folder_path.is_dir():
        abort(400, description="Path is not a folder")

    # Check if path contains hidden components when ALLOW_SHOW_HIDDEN is disabled
    if not Config.ALLOW_SHOW_HIDDEN and contains_hidden_component(folder_path):
        abort(403, description="Access to hidden folders is not allowed")

    # Check if path is in a restricted directory
    if is_path_restricted(folder_path):
        abort(403, description="Cannot download restricted folders")

    # Create a temporary ZIP file
    try:
        # Create temp file in the system temp directory
        temp_fd, temp_zip_path = tempfile.mkstemp(suffix=".zip", prefix="fileshare_")
        os.close(temp_fd)  # Close the file descriptor, we'll use the path

        # Create ZIP archive
        with zipfile.ZipFile(temp_zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            # Walk through the directory and add all files
            for root, dirs, files in os.walk(folder_path):
                # Filter out hidden files/folders if needed
                if not Config.ALLOW_SHOW_HIDDEN:
                    # Remove hidden directories from traversal
                    dirs[:] = [d for d in dirs if not d.startswith(".")]
                    # Filter out hidden files
                    files = [f for f in files if not f.startswith(".")]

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
            mimetype="application/zip",
            as_attachment=True,
            download_name=download_name,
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
            if "temp_zip_path" in locals() and os.path.exists(temp_zip_path):
                os.unlink(temp_zip_path)
        except:
            pass
        abort(500, description=f"Error creating ZIP archive: {str(e)}")


@api.route("/create-folder", methods=["POST"])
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
            "path": str(new_folder.relative_to(Config.SHARE_DIR)),
        }
    )


@api.route("/delete", methods=["POST"])
def delete_items():
    """Delete files or folders."""
    if not Config.ALLOW_DELETE:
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
            if not Config.ALLOW_SHOW_HIDDEN and contains_hidden_component(full_path):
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


@api.route("/rename", methods=["POST"])
def rename_item():
    """Rename a file or folder."""
    if not Config.ALLOW_RENAME:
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
    if not Config.ALLOW_SHOW_HIDDEN and contains_hidden_component(source):
        abort(403, description="Cannot rename hidden files (access restricted)")

    # Check if new name is hidden when ALLOW_SHOW_HIDDEN is disabled
    if not Config.ALLOW_SHOW_HIDDEN and new_name.startswith("."):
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
            "new_path": str(destination.relative_to(Config.SHARE_DIR)),
        }
    )


@api.route("/move", methods=["POST"])
def move_items():
    """Move files or folders to a different directory."""
    if not Config.ALLOW_MOVE:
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
                {
                    "old_path": item_path,
                    "new_path": str(dest.relative_to(Config.SHARE_DIR)),
                }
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


@api.route("/copy", methods=["POST"])
def copy_items():
    """Copy files or folders to a different directory.

    Creates copies with automatic duplicate handling (appends _copy1, _copy2, etc.).
    Preserves file metadata using shutil.copy2 or copytree.
    Supports copying multiple items in a single request.

    JSON Body:
        items: Array of source paths to copy (required)
        dest_path: Destination directory path (required)
        token: Authentication token if required (optional)

    Returns:
        JSON with success status and list of copied items with new paths
    """
    if not Config.ALLOW_COPY:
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
            if not Config.ALLOW_SHOW_HIDDEN and contains_hidden_component(source):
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
                {
                    "old_path": item_path,
                    "new_path": str(dest.relative_to(Config.SHARE_DIR)),
                }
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


# ============================================================================
# Gists Management
# ============================================================================

# Path to store gists data
GISTS_DIR = Config.SHARE_DIR / ".gists"
GISTS_FILE = GISTS_DIR / "gists.json"


def ensure_gists_storage():
    """Ensure gists storage directory and file exist."""
    GISTS_DIR.mkdir(exist_ok=True)
    if not GISTS_FILE.exists():
        GISTS_FILE.write_text("[]")


def load_gists():
    """Load gists from storage file."""
    ensure_gists_storage()
    try:
        with open(GISTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def save_gists(gists):
    """Save gists to storage file."""
    ensure_gists_storage()
    with open(GISTS_FILE, "w", encoding="utf-8") as f:
        json.dump(gists, f, indent=2, ensure_ascii=False)


@api.route("/gists", methods=["GET"])
def list_gists():
    """List all gists.
    
    Returns:
        JSON with list of all gists sorted by creation date (newest first)
    """
    gists = load_gists()
    # Sort by created_at descending (newest first)
    gists.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return jsonify({"success": True, "gists": gists})


@api.route("/gists", methods=["POST"])
def create_gist():
    """Create a new gist.
    
    Request JSON:
        title: Gist title (required)
        content: Gist content (required)
        token: Authentication token if required (optional)
    
    Returns:
        JSON with created gist details
    """
    require_token(request.json.get("token", ""))
    
    data = request.json
    title = data.get("title", "").strip()
    content = data.get("content", "").strip()
    
    if not title:
        abort(400, description="Title is required")
    
    if not content:
        abort(400, description="Content is required")
    
    gists = load_gists()
    
    new_gist = {
        "id": str(uuid.uuid4()),
        "title": title,
        "content": content,
        "created_at": datetime.utcnow().isoformat() + "Z",
    }
    
    gists.append(new_gist)
    save_gists(gists)
    
    return jsonify({"success": True, "gist": new_gist}), 201


@api.route("/gists/<gist_id>", methods=["DELETE"])
def delete_gist(gist_id):
    """Delete a gist by ID.
    
    URL Parameters:
        gist_id: The unique ID of the gist to delete
    
    Query Parameters:
        token: Authentication token if required (optional)
    
    Returns:
        JSON with success status
    """
    require_token(request.args.get("token", ""))
    
    gists = load_gists()
    original_count = len(gists)
    
    gists = [g for g in gists if g.get("id") != gist_id]
    
    if len(gists) == original_count:
        abort(404, description="Gist not found")
    
    save_gists(gists)
    
    return jsonify({"success": True, "message": "Gist deleted"})
