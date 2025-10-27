"""
Instance Manager for multi-instance NPM management.

This module will be fully implemented in Session 12 (Phase 2, Day 3-4).
For now, this is a minimal stub to support server.py implementation.

Full implementation will include:
- NPM client connection pooling and reuse
- Instance selection (active instance context)
- Dynamic instance management (add/remove)
- Connection testing and validation
- Thread-safe client access
"""

from npm_mcp.auth.manager import AuthManager
from npm_mcp.client.npm_client import NPMClient
from npm_mcp.config.models import Config


class InstanceManager:
    """
    Manages NPM instances and their connections.

    This is a stub implementation. Full implementation in Session 12.

    Attributes:
        config: Application configuration
        auth_manager: Authentication manager for token handling
        _clients: Cache of NPM clients by instance name
        _active_instance: Name of currently selected instance
    """

    def __init__(self, config: Config, auth_manager: AuthManager) -> None:
        """
        Initialize Instance Manager.

        Args:
            config: Application configuration with instance definitions
            auth_manager: Authentication manager for JWT tokens
        """
        self.config = config
        self.auth_manager = auth_manager
        self._clients: dict[str, NPMClient] = {}
        self._active_instance: str | None = None

    async def get_client(self, instance_name: str | None = None) -> NPMClient:
        """
        Get NPM client for specified instance or active instance.

        Stub implementation. Full version will:
        - Create client if not cached
        - Reuse existing clients
        - Handle instance selection logic

        Args:
            instance_name: Target instance name (optional, uses active instance)

        Returns:
            NPM client for the specified instance

        Raises:
            ValueError: If instance not found
            NotImplementedError: Stub implementation
        """
        # Stub - will be fully implemented in Session 12
        msg = "InstanceManager.get_client - implement in Session 12"
        raise NotImplementedError(msg)

    async def cleanup(self) -> None:
        """
        Cleanup all HTTP connections.

        Closes all NPM client connections and clears the cache.
        Called during server shutdown.
        """
        # Stub - will be fully implemented in Session 12
        # Close all clients when implemented
        self._clients.clear()
