"""FileShare Backend API.

A Flask-based RESTful API for file management operations.

This is the main application entry point that assembles all components:
- Configuration from config.py
- Security functions from security.py
- Utility functions from utils.py
- API routes from routes.py

Environment Variables:
    SHARE_DIR: Directory to share (default: "shared")
    MAX_UPLOAD_MB: Maximum upload size in MB (default: 1000)
    ALLOW_DELETE: Allow delete operations (default: "1")
    ALLOW_RENAME: Allow rename operations (default: "0")
    ALLOW_MOVE: Allow move operations (default: "0")
    ALLOW_COPY: Allow copy operations (default: "0")
    ALLOW_SHOW_HIDDEN: Allow showing hidden files (default: "0")
    FILESHARE_TOKEN: Authentication token (default: "")
    PORT: Server port (default: 5001)
    CORS_ORIGINS: CORS allowed origins (default: "*")
    RESTRICTED_DIRS: Semicolon-separated restricted directories (default: "")
"""

from flask import Flask, jsonify
from flask_cors import CORS

from .config import Config
from .routes import api


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)

    # Configure CORS - Allow cross-origin requests from specified origins
    # Use "*" for development, specific origins for production
    if Config.CORS_ORIGINS == "*":
        CORS(app, origins="*")  # Allow all origins (development)
    else:
        # Parse comma-separated origins
        origins_list = [origin.strip() for origin in Config.CORS_ORIGINS.split(",")]
        CORS(app, origins=origins_list)  # Allow specific origins (production)

    # Set maximum file upload size
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH

    # Initialize configuration (create directories, etc.)
    Config.init_app()

    # Register blueprints
    app.register_blueprint(api)

    # Register error handlers
    register_error_handlers(app)

    return app


def register_error_handlers(app):
    """Register error handlers for the application."""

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
                "error": (
                    error.description if hasattr(error, "description") else str(error)
                ),
                "code": error.code if hasattr(error, "code") else 500,
            }
        ), (error.code if hasattr(error, "code") else 500)


# Create the application instance
app = create_app()


if __name__ == "__main__":
    from .utils import get_system_ip

    print("🚀 FileShare Backend API")
    print(f"📁 Shared directory: {Config.SHARE_DIR}")
    print(f"📊 Max upload size: {Config.MAX_UPLOAD_MB} MB")
    print(f"🔒 Token auth: {'Enabled' if Config.TOKEN else 'Disabled'}")
    print(f"🗑️  Delete allowed: {'Yes' if Config.ALLOW_DELETE else 'No'}")
    print()
    print(f"Starting server on http://0.0.0.0:{Config.PORT}")
    print("Press Ctrl+C to stop")
    print()

    app.run(host="0.0.0.0", port=Config.PORT, debug=False)
    print(f"📁 Shared directory: {SHARE_DIR}")
    print(f"📊 Max upload size: {MAX_UPLOAD_MB} MB")
    print(f"🔒 Token auth: {'Enabled' if TOKEN else 'Disabled'}")
    print(f"🗑️  Delete allowed: {'Yes' if ALLOW_DELETE else 'No'}")
    print()
    print(f"Starting server on http://0.0.0.0:{PORT}")
    print("Press Ctrl+C to stop")
    print()

    app.run(host="0.0.0.0", port=PORT, debug=False)
