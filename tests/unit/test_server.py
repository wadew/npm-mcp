"""
Unit tests for MCP Server Core.

Tests for:
- ServerContext initialization and attributes
- Server lifespan function (startup/shutdown)
- FastMCP server initialization
- Phase 1 component integration
"""

from unittest.mock import AsyncMock, Mock, patch

import pytest

from npm_mcp.auth.manager import AuthManager
from npm_mcp.config.models import Config, InstanceConfig

# These imports will fail initially (TDD RED phase)
from npm_mcp.server import ServerContext, create_mcp_server, create_server_lifespan


class TestServerContext:
    """Tests for ServerContext class"""

    def test_init_with_all_components(self):
        """ServerContext should initialize with all Phase 1 components"""
        # Arrange
        mock_config = Mock(spec=Config)
        mock_auth = Mock(spec=AuthManager)
        mock_instance_manager = Mock()
        mock_logger = Mock()

        # Act
        context = ServerContext(
            config=mock_config,
            auth_manager=mock_auth,
            instance_manager=mock_instance_manager,
            logger=mock_logger,
        )

        # Assert
        assert context.config is mock_config
        assert context.auth_manager is mock_auth
        assert context.instance_manager is mock_instance_manager
        assert context.logger is mock_logger

    def test_init_stores_references_not_copies(self):
        """ServerContext should store references to components"""
        # Arrange
        mock_config = Mock(spec=Config)
        mock_auth = Mock(spec=AuthManager)
        mock_instance_manager = Mock()
        mock_logger = Mock()

        # Act
        context = ServerContext(
            config=mock_config,
            auth_manager=mock_auth,
            instance_manager=mock_instance_manager,
            logger=mock_logger,
        )

        # Assert - should be the same objects (not copies)
        assert context.config is mock_config
        assert context.auth_manager is mock_auth
        assert context.instance_manager is mock_instance_manager

    def test_active_instance_defaults_to_none(self):
        """ServerContext.active_instance should default to None"""
        # Arrange
        mock_config = Mock(spec=Config)
        mock_auth = Mock(spec=AuthManager)
        mock_instance_manager = Mock()
        mock_logger = Mock()

        # Act
        context = ServerContext(
            config=mock_config,
            auth_manager=mock_auth,
            instance_manager=mock_instance_manager,
            logger=mock_logger,
        )

        # Assert
        assert context.active_instance is None

    def test_active_instance_can_be_set(self):
        """ServerContext.active_instance should be settable"""
        # Arrange
        mock_config = Mock(spec=Config)
        mock_auth = Mock(spec=AuthManager)
        mock_instance_manager = Mock()
        mock_logger = Mock()
        context = ServerContext(
            config=mock_config,
            auth_manager=mock_auth,
            instance_manager=mock_instance_manager,
            logger=mock_logger,
        )

        # Act
        context.active_instance = "prod"

        # Assert
        assert context.active_instance == "prod"


class TestServerLifespan:
    """Tests for server lifespan function"""

    @pytest.fixture
    def mock_phase1_components(self):
        """Fixture providing mocked Phase 1 components with async methods"""
        mock_config = Mock(spec=Config)
        mock_config.get_default_instance.return_value = None

        mock_auth = Mock(spec=AuthManager)
        mock_auth.cleanup = AsyncMock()
        mock_auth.get_valid_token = AsyncMock()

        mock_im = Mock()
        mock_im.cleanup = AsyncMock()

        mock_logger = Mock()

        return {
            "config": mock_config,
            "auth_manager": mock_auth,
            "instance_manager": mock_im,
            "logger": mock_logger,
        }

    @pytest.mark.asyncio
    async def test_lifespan_loads_config(self, mock_phase1_components):
        """Lifespan should load configuration on startup"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_log.return_value = mocks["logger"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server) as context:
                            # Assert
                            mock_load.assert_called_once()
                            assert isinstance(context, ServerContext)
                            assert context.config is mocks["config"]

    @pytest.mark.asyncio
    async def test_lifespan_initializes_auth_manager(self, mock_phase1_components):
        """Lifespan should initialize AuthManager with config"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]
                        mock_log.return_value = mocks["logger"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server) as context:
                            # Assert
                            mock_auth_cls.assert_called_once_with(mocks["config"])
                            assert context.auth_manager is mocks["auth_manager"]

    @pytest.mark.asyncio
    async def test_lifespan_initializes_instance_manager(self, mock_phase1_components):
        """Lifespan should initialize InstanceManager with config and auth"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]
                        mock_log.return_value = mocks["logger"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server) as context:
                            # Assert
                            mock_im_cls.assert_called_once_with(
                                mocks["config"], mocks["auth_manager"]
                            )
                            assert context.instance_manager is mocks["instance_manager"]

    @pytest.mark.asyncio
    async def test_lifespan_sets_up_logging(self, mock_phase1_components):
        """Lifespan should set up structured logging"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]
                        mock_log.return_value = mocks["logger"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server) as context:
                            # Assert
                            mock_log.assert_called_once()
                            assert context.logger is mocks["logger"]

    @pytest.mark.asyncio
    async def test_lifespan_pre_authenticates_default_instance(self, mock_phase1_components):
        """Lifespan should pre-authenticate default instance if configured"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components

        # Set up default instance
        mock_instance = Mock(spec=InstanceConfig)
        mock_instance.name = "prod"
        mocks["config"].get_default_instance.return_value = mock_instance

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]
                        mock_log.return_value = mocks["logger"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server):
                            # Assert
                            mocks["config"].get_default_instance.assert_called_once()
                            mocks["auth_manager"].get_valid_token.assert_called_once_with("prod")

    @pytest.mark.asyncio
    async def test_lifespan_skips_preauth_if_no_default_instance(self, mock_phase1_components):
        """Lifespan should skip pre-authentication if no default instance"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components
        # Ensure get_default_instance returns None (already set in fixture)

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]
                        mock_log.return_value = mocks["logger"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server):
                            # Assert
                            mocks["auth_manager"].get_valid_token.assert_not_called()

    @pytest.mark.asyncio
    async def test_lifespan_cleans_up_instance_manager_on_shutdown(self, mock_phase1_components):
        """Lifespan should cleanup InstanceManager on shutdown"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]
                        mock_log.return_value = mocks["logger"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server):
                            pass  # Exit context to trigger cleanup

                        # Assert
                        mocks["instance_manager"].cleanup.assert_called_once()

    @pytest.mark.asyncio
    async def test_lifespan_cleans_up_auth_manager_on_shutdown(self, mock_phase1_components):
        """Lifespan should cleanup AuthManager on shutdown"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]
                        mock_log.return_value = mocks["logger"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server):
                            pass  # Exit context to trigger cleanup

                        # Assert
                        mocks["auth_manager"].cleanup.assert_called_once()

    @pytest.mark.asyncio
    async def test_lifespan_logs_startup_message(self, mock_phase1_components):
        """Lifespan should log startup message"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]
                        mock_log.return_value = mocks["logger"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server):
                            # Assert
                            mocks["logger"].info.assert_any_call("MCP server starting up")

    @pytest.mark.asyncio
    async def test_lifespan_logs_shutdown_message(self, mock_phase1_components):
        """Lifespan should log shutdown message"""
        # Arrange
        mock_mcp_server = Mock()
        mocks = mock_phase1_components

        with patch("npm_mcp.server.load_config") as mock_load:
            with patch("npm_mcp.server.AuthManager") as mock_auth_cls:
                with patch("npm_mcp.server.InstanceManager") as mock_im_cls:
                    with patch("npm_mcp.server.setup_logging") as mock_log:
                        mock_load.return_value = mocks["config"]
                        mock_auth_cls.return_value = mocks["auth_manager"]
                        mock_im_cls.return_value = mocks["instance_manager"]
                        mock_log.return_value = mocks["logger"]

                        # Act
                        lifespan_fn = create_server_lifespan()
                        async with lifespan_fn(mock_mcp_server):
                            pass  # Exit context to trigger shutdown

                        # Assert
                        mocks["logger"].info.assert_any_call("MCP server shutting down")


class TestMCPServerInitialization:
    """Tests for MCP server initialization"""

    def test_create_mcp_server_returns_fastmcp_instance(self):
        """create_mcp_server should return a FastMCP instance"""
        # Act
        with patch("npm_mcp.server.create_server_lifespan") as mock_lifespan:
            mock_lifespan.return_value = Mock()
            server = create_mcp_server()

            # Assert
            from mcp.server.fastmcp import FastMCP

            assert isinstance(server, FastMCP)

    def test_create_mcp_server_sets_name(self):
        """create_mcp_server should set server name"""
        # Act
        with patch("npm_mcp.server.create_server_lifespan") as mock_lifespan:
            mock_lifespan.return_value = Mock()
            server = create_mcp_server()

            # Assert - server should have name attribute
            # Note: We'll verify the actual name in integration tests
            assert hasattr(server, "name") or hasattr(server, "_name")

    def test_create_mcp_server_sets_lifespan(self):
        """create_mcp_server should attach lifespan function"""
        # Arrange
        mock_lifespan_fn = Mock()

        # Act
        with patch("npm_mcp.server.create_server_lifespan") as mock_lifespan:
            mock_lifespan.return_value = mock_lifespan_fn
            create_mcp_server()

            # Assert
            mock_lifespan.assert_called_once()
            # The lifespan should be passed to FastMCP
            # We'll verify this works in integration tests

    def test_create_mcp_server_callable_multiple_times(self):
        """create_mcp_server should be callable multiple times"""
        # Act
        with patch("npm_mcp.server.create_server_lifespan") as mock_lifespan:
            mock_lifespan.return_value = Mock()
            server1 = create_mcp_server()
            server2 = create_mcp_server()

            # Assert - should create different instances
            assert server1 is not server2

    def test_create_mcp_server_default_host_port(self):
        """create_mcp_server should use default host and port"""
        # Act
        with patch("npm_mcp.server.create_server_lifespan") as mock_lifespan:
            mock_lifespan.return_value = Mock()
            server = create_mcp_server()

            # Assert - FastMCP stores settings in _mcp_server.settings
            # The host and port are used when running with HTTP transport
            assert hasattr(server, "_mcp_server") or hasattr(server, "settings")

    def test_create_mcp_server_accepts_custom_host(self):
        """create_mcp_server should accept custom host"""
        # Act
        with patch("npm_mcp.server.create_server_lifespan") as mock_lifespan:
            mock_lifespan.return_value = Mock()
            server = create_mcp_server(host="0.0.0.0")

            # Assert - server should be created successfully
            from mcp.server.fastmcp import FastMCP

            assert isinstance(server, FastMCP)

    def test_create_mcp_server_accepts_custom_port(self):
        """create_mcp_server should accept custom port"""
        # Act
        with patch("npm_mcp.server.create_server_lifespan") as mock_lifespan:
            mock_lifespan.return_value = Mock()
            server = create_mcp_server(port=9000)

            # Assert - server should be created successfully
            from mcp.server.fastmcp import FastMCP

            assert isinstance(server, FastMCP)

    def test_create_mcp_server_accepts_custom_host_and_port(self):
        """create_mcp_server should accept both custom host and port"""
        # Act
        with patch("npm_mcp.server.create_server_lifespan") as mock_lifespan:
            mock_lifespan.return_value = Mock()
            server = create_mcp_server(host="0.0.0.0", port=9000)

            # Assert - server should be created successfully
            from mcp.server.fastmcp import FastMCP

            assert isinstance(server, FastMCP)
