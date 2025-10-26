"""
Entry point for the NPM MCP Server.

This module provides the main entry point for running the MCP server via:
    python -m npm_mcp
"""

import sys


def main() -> int:
    """
    Main entry point for the NPM MCP Server.

    Returns:
        int: Exit code (0 for success, non-zero for error)
    """
    print("NPM MCP Server v0.1.0-alpha")
    print("MCP server implementation coming in Phase 2...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
