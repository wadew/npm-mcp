"""
Unit tests for __main__ entry point.

Tests for:
- main() function initializes server
- Server runs with stdio transport
- Proper error handling
- CLI argument parsing
"""

from unittest.mock import Mock, patch


class TestMainEntryPoint:
    """Tests for __main__ entry point"""

    def test_main_creates_server(self):
        """main() should create MCP server"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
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
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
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
        import inspect

        from npm_mcp.__main__ import main

        assert not inspect.iscoroutinefunction(main)

    def test_main_handles_keyboard_interrupt(self):
        """main() should gracefully handle KeyboardInterrupt"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
            mock_server = Mock()
            mock_server.run.side_effect = KeyboardInterrupt()
            mock_create.return_value = mock_server

            # Import and call main - should not raise
            from npm_mcp.__main__ import main

            main()  # Should complete without raising


class TestCLIArguments:
    """Tests for CLI argument parsing"""

    def test_parse_args_default(self):
        """parse_args() should return default values"""
        with patch("sys.argv", ["npm-mcp"]):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.all_tools is False

    def test_parse_args_all_tools(self):
        """parse_args() should parse --all-tools flag"""
        with patch("sys.argv", ["npm-mcp", "--all-tools"]):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.all_tools is True

    def test_all_tools_sets_load_all_tools_flag(self):
        """--all-tools should call set_load_all_tools(True)"""
        with (
            patch("sys.argv", ["npm-mcp", "--all-tools"]),
            patch("npm_mcp.server.set_load_all_tools") as mock_set,
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
            mock_server = Mock()
            mock_server.run = Mock()
            mock_create.return_value = mock_server

            from npm_mcp.__main__ import main

            main()

            mock_set.assert_called_once_with(True)

    def test_no_all_tools_does_not_set_flag(self):
        """Without --all-tools, set_load_all_tools should not be called"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch("npm_mcp.server.set_load_all_tools") as mock_set,
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
            mock_server = Mock()
            mock_server.run = Mock()
            mock_create.return_value = mock_server

            from npm_mcp.__main__ import main

            main()

            mock_set.assert_not_called()
