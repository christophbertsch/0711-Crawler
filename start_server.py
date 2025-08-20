#!/usr/bin/env python3
"""
Startup script for the Workspace Orchestrator system.
Handles environment setup and starts the FastAPI server.
"""

import os
import sys
import pathlib
import uvicorn
from pathlib import Path

def setup_environment():
    """Set up default environment variables"""
    defaults = {
        "WORKSPACES_ROOT": "/tmp/workspaces",
        "BUS_DIR": "/tmp/bus",
        "TAVILY_API_KEY": "demo-key",
        "GIT_REMOTE_URL": "https://github.com/demo/workspace-repo.git"
    }
    
    for key, value in defaults.items():
        if key not in os.environ:
            os.environ[key] = value
            print(f"Set {key}={value}")
    
    # Create directories
    Path(os.environ["WORKSPACES_ROOT"]).mkdir(parents=True, exist_ok=True)
    Path(os.environ["BUS_DIR"]).mkdir(parents=True, exist_ok=True)

def main():
    """Main startup function"""
    print("🚀 Starting Workspace Orchestrator")
    print("=" * 40)
    
    # Setup environment
    setup_environment()
    
    # Add current directory to Python path
    current_dir = pathlib.Path(__file__).parent
    sys.path.insert(0, str(current_dir))
    
    print(f"📁 Workspaces root: {os.environ['WORKSPACES_ROOT']}")
    print(f"🚌 Event bus dir: {os.environ['BUS_DIR']}")
    print(f"🔑 Tavily API key: {'*' * 20 if os.environ.get('TAVILY_API_KEY') != 'demo-key' else 'demo-key'}")
    
    # Determine host and port
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", "8080"))
    
    print(f"🌐 Starting server on http://{host}:{port}")
    print("📖 API docs available at http://localhost:8080/docs")
    print("🔍 Health check at http://localhost:8080/health")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 40)
    
    # Start the server
    try:
        uvicorn.run(
            "orchestrator.app:app",
            host=host,
            port=port,
            reload=True,
            reload_dirs=[str(current_dir)],
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped")

if __name__ == "__main__":
    main()