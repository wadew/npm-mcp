"""Client helper for NPM MCP tools.

This module provides helper functions for consistent context extraction
and client creation across all tool modules.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from npm_mcp.server import ServerContext

if TYPE_CHECKING:
    from mcp.server.fastmcp import Context


def get_server_context(ctx: Context[Any, ServerContext] | ServerContext) -> ServerContext:
    """Extract ServerContext from MCP Context or return if already ServerContext.

    This helper handles both runtime (MCP Context) and test (ServerContext) cases.

    Args:
        ctx: Either an MCP Context wrapping ServerContext, or a ServerContext directly.

    Returns:
        The ServerContext instance.
    """
    if isinstance(ctx, ServerContext):
        return ctx
    return ctx.request_context.lifespan_context
