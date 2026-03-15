"""Utility functions for FileShare Backend.

Provides file information, system utilities, and directory listing.
"""

import mimetypes
import re
import subprocess
from pathlib import Path

from flask import abort

from .config import BYTES_PER_KB, DEFAULT_IP, NETWORK_INTERFACE, Config
from .security import is_path_restricted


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
    is_restricted = is_path_restricted(path) or path.name.startswith(".")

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
