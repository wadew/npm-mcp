"""
Unit tests for __main__ entry point.

Tests for:
- main() function initializes server
- Server runs with configurable transport (stdio, sse, streamable-http)
- Proper error handling
- CLI argument parsing
- Environment variable fallbacks
"""

from unittest.mock import Mock, patch


class TestMainEntryPoint:
    """Tests for __main__ entry point"""

    def test_main_creates_server(self):
        """main() should create MCP server with default host/port"""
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

            # Assert - creates server with default host/port
            mock_create.assert_called_once_with(host="127.0.0.1", port=8000)

    def test_main_runs_with_default_stdio_transport(self):
        """main() should run server with stdio transport by default"""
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

    def test_main_runs_with_sse_transport(self):
        """main() should run server with sse transport when specified"""
        with (
            patch("sys.argv", ["npm-mcp", "--transport", "sse"]),
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
            mock_server = Mock()
            mock_server.run = Mock()
            mock_create.return_value = mock_server

            from npm_mcp.__main__ import main

            main()

            mock_server.run.assert_called_once_with(transport="sse")

    def test_main_runs_with_streamable_http_transport(self):
        """main() should run server with streamable-http transport when specified"""
        with (
            patch("sys.argv", ["npm-mcp", "--transport", "streamable-http"]),
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
            mock_server = Mock()
            mock_server.run = Mock()
            mock_create.return_value = mock_server

            from npm_mcp.__main__ import main

            main()

            mock_server.run.assert_called_once_with(transport="streamable-http")

    def test_main_passes_custom_host_port(self):
        """main() should pass custom host and port to create_mcp_server"""
        with (
            patch("sys.argv", ["npm-mcp", "--host", "0.0.0.0", "--port", "9000"]),
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
            mock_server = Mock()
            mock_server.run = Mock()
            mock_create.return_value = mock_server

            from npm_mcp.__main__ import main

            main()

            mock_create.assert_called_once_with(host="0.0.0.0", port=9000)

    def test_main_is_synchronous_function(self):
        """main() should be a synchronous function"""
        import inspect

        from npm_mcp.__main__ import main

        assert not inspect.iscoroutinefunction(main)

    def test_main_returns_zero_on_success(self):
        """main() should return 0 on successful completion"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
            mock_server = Mock()
            mock_server.run = Mock()
            mock_create.return_value = mock_server

            from npm_mcp.__main__ import main

            result = main()

            assert result == 0

    def test_main_handles_keyboard_interrupt(self):
        """main() should return 130 on KeyboardInterrupt (Unix SIGINT convention)"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch("npm_mcp.server.create_mcp_server") as mock_create,
        ):
            mock_server = Mock()
            mock_server.run.side_effect = KeyboardInterrupt()
            mock_create.return_value = mock_server

            from npm_mcp.__main__ import main

            result = main()

            # Unix convention: 128 + signal number (SIGINT=2) = 130
            assert result == 130


class TestCLIArguments:
    """Tests for CLI argument parsing"""

    def test_parse_args_defaults(self):
        """parse_args() should return default values"""
        with patch("sys.argv", ["npm-mcp"]):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.all_tools is False
            assert args.transport == "stdio"
            assert args.host == "127.0.0.1"
            assert args.port == 8000

    def test_parse_args_all_tools(self):
        """parse_args() should parse --all-tools flag"""
        with patch("sys.argv", ["npm-mcp", "--all-tools"]):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.all_tools is True

    def test_parse_args_transport_options(self):
        """parse_args() should parse all transport options"""
        for transport in ["stdio", "sse", "streamable-http"]:
            with patch("sys.argv", ["npm-mcp", "--transport", transport]):
                from npm_mcp.__main__ import parse_args

                args = parse_args()
                assert args.transport == transport

    def test_parse_args_host(self):
        """parse_args() should parse --host argument"""
        with patch("sys.argv", ["npm-mcp", "--host", "0.0.0.0"]):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.host == "0.0.0.0"

    def test_parse_args_port(self):
        """parse_args() should parse --port argument"""
        with patch("sys.argv", ["npm-mcp", "--port", "9000"]):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.port == 9000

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


class TestEnvironmentVariables:
    """Tests for environment variable fallbacks"""

    def test_env_all_tools_true(self):
        """NPM_MCP_ALL_TOOLS=true should enable all tools"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch.dict("os.environ", {"NPM_MCP_ALL_TOOLS": "true"}),
        ):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.all_tools is True

    def test_env_all_tools_1(self):
        """NPM_MCP_ALL_TOOLS=1 should enable all tools"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch.dict("os.environ", {"NPM_MCP_ALL_TOOLS": "1"}),
        ):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.all_tools is True

    def test_env_all_tools_yes(self):
        """NPM_MCP_ALL_TOOLS=yes should enable all tools"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch.dict("os.environ", {"NPM_MCP_ALL_TOOLS": "yes"}),
        ):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.all_tools is True

    def test_env_transport(self):
        """NPM_MCP_TRANSPORT should set transport"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch.dict("os.environ", {"NPM_MCP_TRANSPORT": "streamable-http"}),
        ):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.transport == "streamable-http"

    def test_env_host(self):
        """NPM_MCP_HOST should set host"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch.dict("os.environ", {"NPM_MCP_HOST": "0.0.0.0"}),
        ):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.host == "0.0.0.0"

    def test_env_port(self):
        """NPM_MCP_PORT should set port"""
        with (
            patch("sys.argv", ["npm-mcp"]),
            patch.dict("os.environ", {"NPM_MCP_PORT": "9000"}),
        ):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.port == 9000

    def test_cli_overrides_env(self):
        """CLI arguments should override environment variables"""
        with (
            patch("sys.argv", ["npm-mcp", "--transport", "stdio", "--port", "8080"]),
            patch.dict(
                "os.environ",
                {"NPM_MCP_TRANSPORT": "streamable-http", "NPM_MCP_PORT": "9000"},
            ),
        ):
            from npm_mcp.__main__ import parse_args

            args = parse_args()
            assert args.transport == "stdio"
            assert args.port == 8080
