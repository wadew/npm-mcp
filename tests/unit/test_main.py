"""
Unit tests for __main__ entry point.

Tests for:
- main() function initializes server
- Server runs with stdio transport
- Proper error handling
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch


class TestMainEntryPoint:
    """Tests for __main__ entry point"""

    def test_main_creates_server(self):
        """main() should create MCP server"""
        with patch('npm_mcp.__main__.create_mcp_server') as mock_create:
            mock_server = Mock()
            mock_server.run = Mock()
            mock_create.return_value = mock_server

            # Import and call main
            from npm_mcp.__main__ import main
            main()

            # Assert
            mock_create.assert_called_once()

    def test_main_runs_with_stdio_transport(self):
        """main() should run server with stdio transport"""
        with patch('npm_mcp.__main__.create_mcp_server') as mock_create:
            mock_server = Mock()
            mock_server.run = Mock()
            mock_create.return_value = mock_server

            # Import and call main
            from npm_mcp.__main__ import main
            main()

            # Assert
            mock_server.run.assert_called_once_with(transport="stdio")

    def test_main_is_synchronous_function(self):
        """main() should be a synchronous function"""
        from npm_mcp.__main__ import main
        import inspect

        assert not inspect.iscoroutinefunction(main)

    def test_main_handles_keyboard_interrupt(self):
        """main() should gracefully handle KeyboardInterrupt"""
        with patch('npm_mcp.__main__.create_mcp_server') as mock_create:
            mock_server = Mock()
            mock_server.run.side_effect = KeyboardInterrupt()
            mock_create.return_value = mock_server

            # Import and call main - should not raise
            from npm_mcp.__main__ import main
            main()  # Should complete without raising
