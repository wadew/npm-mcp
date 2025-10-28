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
from npm_mcp.tools.access_list import register_access_list_tools
from npm_mcp.tools.bulk import register_bulk_tools
from npm_mcp.tools.certificate import register_certificate_tools
from npm_mcp.tools.instance import register_instance_tools
from npm_mcp.tools.proxy_host import register_proxy_host_tools
from npm_mcp.tools.redirection import register_redirection_tools
from npm_mcp.tools.stream import register_stream_tools
from npm_mcp.tools.system import register_system_tools
from npm_mcp.tools.user import register_user_tools


def main() -> None:
    """
    Initialize and run the MCP server with stdio transport.

    This function:
    1. Creates the FastMCP server instance
    2. Registers all MCP tools
    3. Runs the server with stdio transport for JSON-RPC communication
    4. Handles graceful shutdown on KeyboardInterrupt

    The server will run until interrupted (Ctrl+C) or terminated by the client.
    """
    try:
        # Create MCP server
        server = create_mcp_server()

        # Register instance management tools (7 tools)
        register_instance_tools(server)

        # Register proxy host management tools (3 tools)
        register_proxy_host_tools(server)

        # Register certificate management tools (3 tools)
        register_certificate_tools(server)

        # Register access list management tools (2 tools)
        register_access_list_tools(server)

        # Register stream management tools (2 tools)
        register_stream_tools(server)

        # Register redirection and dead host management tools (4 tools)
        register_redirection_tools(server)

        # Register user management tools (2 tools)
        register_user_tools(server)

        # Register system and reporting tools (4 tools)
        register_system_tools(server)

        # Register bulk operations tool (1 unified tool for 5 operations)
        register_bulk_tools(server)

        # Run with stdio transport (blocking call)
        server.run(transport="stdio")
    except KeyboardInterrupt:
        # Graceful shutdown on Ctrl+C
        pass


if __name__ == "__main__":
    # Run the main function (server.run() blocks until completion)
    main()
