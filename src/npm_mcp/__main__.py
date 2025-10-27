"""
Entry point for NPM MCP Server.

This module provides the main() function that initializes and runs the MCP server
with stdio transport (standard input/output for communication with LLM clients).

Usage:
    python -m npm_mcp
    OR
    npm-mcp  (if installed via pip)
"""

from npm_mcp.server import create_mcp_server


def main() -> None:
    """
    Initialize and run the MCP server with stdio transport.

    This function:
    1. Creates the FastMCP server instance
    2. Runs the server with stdio transport for JSON-RPC communication
    3. Handles graceful shutdown on KeyboardInterrupt

    The server will run until interrupted (Ctrl+C) or terminated by the client.
    """
    try:
        # Create MCP server
        server = create_mcp_server()

        # Run with stdio transport (blocking call)
        server.run(transport="stdio")
    except KeyboardInterrupt:
        # Graceful shutdown on Ctrl+C
        pass


if __name__ == "__main__":
    # Run the main function (server.run() blocks until completion)
    main()
