"""
Entry point for NPM MCP Server.

This module provides the main() function that initializes and runs the MCP server
with stdio transport (standard input/output for communication with LLM clients).

By default, only category meta-tools are loaded at startup for reduced context usage.
Use --all-tools flag to load all tools at startup (backward compatible behavior).

Usage:
    python -m npm_mcp              # Lazy loading (recommended)
    python -m npm_mcp --all-tools  # Load all tools at startup
    OR
    npm-mcp                        # Lazy loading (recommended)
    npm-mcp --all-tools            # Load all tools at startup
"""

import argparse


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments.

    Returns:
        Parsed arguments namespace.
    """
    parser = argparse.ArgumentParser(
        prog="npm-mcp",
        description="NPM MCP Server - Manage Nginx Proxy Manager via MCP protocol",
    )
    parser.add_argument(
        "--all-tools",
        action="store_true",
        help="Load all tools at startup instead of lazy loading (backward compatible)",
    )
    return parser.parse_args()


def main() -> None:
    """
    Initialize and run the MCP server with stdio transport.

    This function:
    1. Parses CLI arguments
    2. Creates the FastMCP server instance with CategoryManager
    3. Optionally enables all tool categories (if --all-tools flag is set)
    4. Runs the server with stdio transport for JSON-RPC communication
    5. Handles graceful shutdown on KeyboardInterrupt

    The server will run until interrupted (Ctrl+C) or terminated by the client.
    """
    args = parse_args()

    # Configure tool loading before creating server
    if args.all_tools:
        from npm_mcp.server import set_load_all_tools

        set_load_all_tools(True)

    try:
        # Create MCP server with CategoryManager
        # - If --all-tools: all tools registered at startup
        # - Otherwise: only category meta-tools registered (lazy loading)
        from npm_mcp.server import create_mcp_server

        server = create_mcp_server()

        # Run with stdio transport (blocking call)
        server.run(transport="stdio")
    except KeyboardInterrupt:
        # Graceful shutdown on Ctrl+C
        pass


if __name__ == "__main__":
    # Run the main function (server.run() blocks until completion)
    main()
