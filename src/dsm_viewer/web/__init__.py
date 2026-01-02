"""Web dashboard for DSM Planning visualizations.

This module provides an interactive web interface for browsing and viewing
DSM analysis outputs, including DSM matrices, cost visualizations, and
pricing reports.

Usage:
    dsm-web [--host HOST] [--port PORT] [--output-dir DIR]

Example:
    dsm-web --port 8000 --output-dir output
"""

from __future__ import annotations

import argparse
import logging
import socket
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import FastAPI

__all__ = ["create_app", "find_available_port", "main"]

logger = logging.getLogger(__name__)


def _is_port_available(port: int) -> bool:
    """Check if a port is available for binding."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def find_available_port(start_port: int = 8000, max_attempts: int = 100) -> int:
    """Find an available port starting from start_port.

    Args:
        start_port: Port number to start searching from.
        max_attempts: Maximum number of ports to try.

    Returns:
        An available port number.

    Raises:
        RuntimeError: If no available port is found within max_attempts.
    """
    for port in range(start_port, start_port + max_attempts):
        if _is_port_available(port):
            return port
    msg = f"No available port found in range {start_port}-{start_port + max_attempts}"
    raise RuntimeError(msg)


def create_app(output_dir: Path | None = None) -> FastAPI:
    """Create the FastAPI application.

    Args:
        output_dir: Path to the output directory containing analysis results.
                   Defaults to ./output.

    Returns:
        Configured FastAPI application instance.
    """
    from .app import create_app as _create_app

    return _create_app(output_dir)


def main() -> None:
    """CLI entry point for the DSM Planning web dashboard."""
    parser = argparse.ArgumentParser(
        prog="dsm-web",
        description="DSM Planning Web Viewer - Interactive dashboard for analysis results",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  dsm-web                           # Start server on default port 8000
  dsm-web --port 8080               # Start server on port 8080
  dsm-web --output-dir /path/to/output  # Use custom output directory
  dsm-web --host 0.0.0.0            # Listen on all interfaces
        """,
    )

    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Host to bind the server to (default: 127.0.0.1)",
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to run the server on (default: 8000)",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Path to the output directory containing analysis results (default: output)",
    )

    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development",
    )

    parser.add_argument(
        "--auto-port",
        action="store_true",
        help="Automatically find an available port if the specified port is in use",
    )

    args = parser.parse_args()

    # Find available port if requested
    port = args.port
    if args.auto_port:
        port = find_available_port(start_port=args.port)
        if port != args.port:
            sys.stderr.write(f"Port {args.port} in use, using port {port}\n")

    # Validate output directory
    output_dir = args.output_dir.resolve()
    if not output_dir.exists():
        sys.stderr.write(f"Warning: Output directory does not exist: {output_dir}\n")
        sys.stderr.write("The dashboard will show no projects until the directory is created.\n")

    # Check for uvicorn
    try:
        import uvicorn
    except ImportError:
        sys.stderr.write("Error: uvicorn is not installed.\n")
        sys.stderr.write("Install web dependencies with: pip install dsm-planning[web]\n")
        sys.exit(1)

    # Create and run the app
    sys.stderr.write(f"Starting DSM Planning Viewer at http://{args.host}:{port}\n")
    sys.stderr.write(f"Output directory: {output_dir}\n")
    sys.stderr.write("Press Ctrl+C to stop the server\n")

    app = create_app(output_dir=output_dir)

    uvicorn.run(
        app,
        host=args.host,
        port=port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()
