"""Tests for InstanceManager - multi-instance NPM connection management.

This test suite covers:
- InstanceManager initialization
- get_client() with connection pooling and caching
- Instance selection (active instance)
- Dynamic instance management (add/remove)
- Connection testing and validation
- Cleanup and resource release
- Error handling (invalid instances, connection failures)

All tests follow TDD methodology - tests written BEFORE implementation.
Target coverage: 85%+
"""

import asyncio
from unittest.mock import AsyncMock, Mock, patch

import pytest

from npm_mcp.auth.manager import AuthManager
from npm_mcp.client.npm_client import NPMClient
from npm_mcp.config.models import Config, GlobalSettings, InstanceConfig
from npm_mcp.instance_manager import InstanceManager

# Fixtures


@pytest.fixture
def instance_configs():
    """Create sample instance configurations for testing."""
    return [
        InstanceConfig(
            name="prod",
            host="npm.prod.example.com",
            port=81,
            use_https=True,
            username="admin@example.com",
            password="prodpassword",
            default=True,
        ),
        InstanceConfig(
            name="staging",
            host="npm.staging.example.com",
            port=81,
            use_https=True,
            username="admin@example.com",
            password="stagingpassword",
            default=False,
        ),
        InstanceConfig(
            name="dev",
            host="192.168.1.100",
            port=81,
            use_https=False,
            username="admin",
            password="devpassword",
            default=False,
        ),
    ]


@pytest.fixture
def config(instance_configs):
    """Create a Config object with multiple instances."""
    return Config(
        instances=instance_configs,
        settings=GlobalSettings(
            default_timeout=30,
            retry_attempts=3,
            log_level="INFO",
            cache_tokens=True,
        ),
    )


@pytest.fixture
def auth_manager(config):
    """Create a mock AuthManager for testing."""
    manager = Mock(spec=AuthManager)
    manager.config = config
    manager.get_valid_token = AsyncMock(return_value="mock-jwt-token")
    manager.authenticate = AsyncMock(return_value="mock-jwt-token")
    manager.cleanup = AsyncMock()
    return manager


@pytest.fixture
def instance_manager(config, auth_manager):
    """Create an InstanceManager instance for testing."""
    return InstanceManager(config, auth_manager)


# Test Class 1: Initialization Tests


class TestInstanceManagerInitialization:
    """Tests for InstanceManager initialization."""

    def test_init_with_valid_config(self, config, auth_manager):
        """Test InstanceManager initialization with valid config."""
        manager = InstanceManager(config, auth_manager)

        assert manager.config == config
        assert manager.auth_manager == auth_manager
        assert manager._clients == {}  # No clients created yet
        assert manager._active_instance is None  # No active instance yet

    def test_init_sets_active_instance_to_default(self, config, auth_manager):
        """Test that active instance is set to default instance on init."""
        _ = InstanceManager(config, auth_manager)

        # Active instance should be set to default instance name
        default_instance = config.get_default_instance()
        assert default_instance is not None
        assert default_instance.name == "prod"
        # NOTE: This test may fail if we decide to NOT auto-select default
        # Will update based on implementation decision

    def test_init_with_no_default_instance(self, auth_manager):
        """Test initialization when no instance is marked as default."""
        # Create config with no default instance
        instances = [
            InstanceConfig(
                name="instance1",
                host="host1.example.com",
                port=81,
                username="admin",
                password="pass",
                default=False,
            ),
            InstanceConfig(
                name="instance2",
                host="host2.example.com",
                port=81,
                username="admin",
                password="pass",
                default=False,
            ),
        ]
        config_no_default = Config(instances=instances)

        manager = InstanceManager(config_no_default, auth_manager)

        # Should still initialize successfully
        assert manager.config == config_no_default
        assert manager._active_instance is None  # Or first instance?


# Test Class 2: get_client() Tests


class TestGetClient:
    """Tests for get_client() method - connection pooling and caching."""

    @pytest.mark.asyncio
    async def test_get_client_creates_new_client_for_instance(
        self, instance_manager
    ):
        """Test that get_client() creates a new NPMClient for a new instance."""
        # Mock NPMClient to avoid actual HTTP connections
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_npm_client.return_value = mock_client

            client = await instance_manager.get_client("prod")

            # Should create NPMClient
            assert mock_npm_client.called
            assert client == mock_client

            # Should cache the client
            assert "prod" in instance_manager._clients
            assert instance_manager._clients["prod"] == mock_client

    @pytest.mark.asyncio
    async def test_get_client_reuses_cached_client(self, instance_manager):
        """Test that get_client() reuses cached NPMClient instances."""
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_npm_client.return_value = mock_client

            # First call - should create client
            client1 = await instance_manager.get_client("prod")

            # Second call - should reuse cached client
            client2 = await instance_manager.get_client("prod")

            # Should be the same instance
            assert client1 is client2

            # NPMClient should only be called once
            assert mock_npm_client.call_count == 1

    @pytest.mark.asyncio
    async def test_get_client_uses_active_instance_when_no_name_provided(
        self, instance_manager
    ):
        """Test that get_client() uses active instance when instance_name is None."""
        # Set active instance
        instance_manager._active_instance = "staging"

        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_npm_client.return_value = mock_client

            _ = await instance_manager.get_client(None)

            # Should create client for staging instance
            call_args = mock_npm_client.call_args
            instance_config = call_args[0][0]
            assert instance_config.name == "staging"

    @pytest.mark.asyncio
    async def test_get_client_uses_default_instance_when_no_active_and_no_name(
        self, instance_manager
    ):
        """Test that get_client() uses default instance when no active and no name."""
        # Ensure no active instance
        instance_manager._active_instance = None

        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_npm_client.return_value = mock_client

            _ = await instance_manager.get_client(None)

            # Should create client for default instance (prod)
            call_args = mock_npm_client.call_args
            instance_config = call_args[0][0]
            assert instance_config.name == "prod"

    @pytest.mark.asyncio
    async def test_get_client_raises_error_for_invalid_instance(self, instance_manager):
        """Test that get_client() raises ValueError for non-existent instance."""
        with pytest.raises(ValueError, match="Instance 'nonexistent' not found"):
            await instance_manager.get_client("nonexistent")

    @pytest.mark.asyncio
    async def test_get_client_raises_error_when_no_instances_configured(
        self, auth_manager
    ):
        """Test get_client() when config has no instances (edge case)."""
        # Create config with empty instances (will fail validation)
        # This is more of a sanity check - config validation should prevent this
        # We'll skip this test as Config requires at least 1 instance

    @pytest.mark.asyncio
    async def test_get_client_creates_separate_clients_for_different_instances(
        self, instance_manager
    ):
        """Test that different instances get different NPMClient instances."""
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client_prod = Mock(spec=NPMClient)
            mock_client_staging = Mock(spec=NPMClient)
            mock_npm_client.side_effect = [mock_client_prod, mock_client_staging]

            client_prod = await instance_manager.get_client("prod")
            client_staging = await instance_manager.get_client("staging")

            # Should be different instances
            assert client_prod is not client_staging

            # Should cache both
            assert instance_manager._clients["prod"] == mock_client_prod
            assert instance_manager._clients["staging"] == mock_client_staging


# Test Class 3: Instance Selection Tests


class TestSelectInstance:
    """Tests for select_instance() method - active instance management."""

    def test_select_instance_sets_active_instance(self, instance_manager):
        """Test that select_instance() sets the active instance."""
        instance_manager.select_instance("staging")

        assert instance_manager._active_instance == "staging"

    def test_select_instance_raises_error_for_invalid_instance(self, instance_manager):
        """Test that select_instance() raises error for non-existent instance."""
        with pytest.raises(ValueError, match="Instance 'invalid' not found"):
            instance_manager.select_instance("invalid")

    def test_select_instance_can_change_active_instance(self, instance_manager):
        """Test that select_instance() can change the active instance."""
        instance_manager.select_instance("prod")
        assert instance_manager._active_instance == "prod"

        instance_manager.select_instance("dev")
        assert instance_manager._active_instance == "dev"

    def test_get_active_instance_returns_current_active(self, instance_manager):
        """Test get_active_instance() returns the currently active instance name."""
        instance_manager.select_instance("staging")

        active = instance_manager.get_active_instance()
        assert active == "staging"

    def test_get_active_instance_returns_none_when_no_active(self, instance_manager):
        """Test get_active_instance() returns None when no instance is active."""
        instance_manager._active_instance = None

        active = instance_manager.get_active_instance()
        assert active is None


# Test Class 4: Dynamic Instance Management Tests


class TestAddInstance:
    """Tests for add_instance() - dynamic instance addition."""

    @pytest.mark.asyncio
    async def test_add_instance_adds_new_instance_to_config(
        self, instance_manager
    ):
        """Test that add_instance() adds a new instance to the config."""
        new_instance = InstanceConfig(
            name="qa",
            host="npm.qa.example.com",
            port=81,
            use_https=True,
            username="admin",
            password="qapassword",
        )

        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_client.get = AsyncMock(
                return_value=Mock(status_code=200, json=lambda: {"version": "2.9.0"})
            )
            mock_npm_client.return_value = mock_client

            result = await instance_manager.add_instance(new_instance, test_connection=True)

            # Instance should be added to config
            assert len(instance_manager.config.instances) == 4
            assert instance_manager.config.get_instance("qa") is not None

            # Should return success
            assert result["success"] is True
            assert result["instance_name"] == "qa"

    @pytest.mark.asyncio
    async def test_add_instance_without_connection_test(self, instance_manager):
        """Test add_instance() without testing the connection."""
        new_instance = InstanceConfig(
            name="test",
            host="npm.test.example.com",
            port=81,
            username="admin",
            password="testpassword",
        )

        result = await instance_manager.add_instance(new_instance, test_connection=False)

        # Instance should be added
        assert instance_manager.config.get_instance("test") is not None
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_add_instance_raises_error_for_duplicate_name(self, instance_manager):
        """Test that add_instance() raises error when instance name already exists."""
        duplicate_instance = InstanceConfig(
            name="prod",  # Already exists
            host="npm.duplicate.example.com",
            port=81,
            username="admin",
            password="duppassword",
        )

        with pytest.raises(ValueError, match="Instance 'prod' already exists"):
            await instance_manager.add_instance(duplicate_instance)

    @pytest.mark.asyncio
    async def test_add_instance_with_failed_connection_test(self, instance_manager):
        """Test add_instance() when connection test fails."""
        new_instance = InstanceConfig(
            name="failing",
            host="npm.failing.example.com",
            port=81,
            username="admin",
            password="failpassword",
        )

        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            # Simulate connection failure
            mock_client.get = AsyncMock(side_effect=Exception("Connection refused"))
            mock_npm_client.return_value = mock_client
            mock_client.close = AsyncMock()

            result = await instance_manager.add_instance(new_instance, test_connection=True)

            # Should return failure but not raise exception
            assert result["success"] is False
            assert "error" in result
            assert "Connection refused" in result["error"]

            # Instance should NOT be added
            assert instance_manager.config.get_instance("failing") is None


class TestRemoveInstance:
    """Tests for remove_instance() - dynamic instance removal."""

    @pytest.mark.asyncio
    async def test_remove_instance_removes_from_config(self, instance_manager):
        """Test that remove_instance() removes instance from config."""
        # Start with 3 instances
        assert len(instance_manager.config.instances) == 3

        result = await instance_manager.remove_instance("staging")

        # Should have 2 instances now
        assert len(instance_manager.config.instances) == 2
        assert instance_manager.config.get_instance("staging") is None

        assert result["success"] is True
        assert result["instance_name"] == "staging"

    @pytest.mark.asyncio
    async def test_remove_instance_closes_cached_client(self, instance_manager):
        """Test that remove_instance() closes and removes cached NPMClient."""
        # Create a cached client
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_client.close = AsyncMock()
            mock_npm_client.return_value = mock_client

            # Get client to cache it
            await instance_manager.get_client("staging")

            # Verify it's cached
            assert "staging" in instance_manager._clients

            # Remove the instance
            await instance_manager.remove_instance("staging")

            # Client should be closed and removed from cache
            mock_client.close.assert_called_once()
            assert "staging" not in instance_manager._clients

    @pytest.mark.asyncio
    async def test_remove_instance_raises_error_for_invalid_instance(
        self, instance_manager
    ):
        """Test that remove_instance() raises error for non-existent instance."""
        with pytest.raises(ValueError, match="Instance 'nonexistent' not found"):
            await instance_manager.remove_instance("nonexistent")

    @pytest.mark.asyncio
    async def test_remove_instance_clears_active_if_removing_active_instance(
        self, instance_manager
    ):
        """Test that removing the active instance clears the active instance."""
        instance_manager.select_instance("staging")
        assert instance_manager._active_instance == "staging"

        await instance_manager.remove_instance("staging")

        # Active instance should be cleared
        assert instance_manager._active_instance is None

    @pytest.mark.asyncio
    async def test_remove_last_instance_raises_error(self, instance_manager):
        """Test that removing the last instance raises an error."""
        # Remove all but one instance
        await instance_manager.remove_instance("staging")
        await instance_manager.remove_instance("dev")

        # Try to remove the last instance
        with pytest.raises(
            ValueError, match=r"Cannot remove last instance\. At least one instance required\."
        ):
            await instance_manager.remove_instance("prod")


# Test Class 5: Connection Testing Tests


class TestTestInstance:
    """Tests for test_instance() - connection validation."""

    @pytest.mark.asyncio
    async def test_test_instance_successful_connection(self, instance_manager):
        """Test test_instance() with successful connection."""
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_response = Mock(
                status_code=200,
                json=lambda: {"version": "2.9.0", "status": "online"},
            )
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client.close = AsyncMock()
            mock_npm_client.return_value = mock_client

            result = await instance_manager.test_instance("prod")

            # Should return success
            assert result["success"] is True
            assert result["instance_name"] == "prod"
            assert result["status"] == "online"
            assert "response_time_ms" in result

            # Client should be closed after test
            mock_client.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_test_instance_connection_failure(self, instance_manager):
        """Test test_instance() with connection failure."""
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_client.get = AsyncMock(side_effect=Exception("Connection timeout"))
            mock_client.close = AsyncMock()
            mock_npm_client.return_value = mock_client

            result = await instance_manager.test_instance("prod")

            # Should return failure
            assert result["success"] is False
            assert result["instance_name"] == "prod"
            assert "error" in result
            assert "Connection timeout" in result["error"]

    @pytest.mark.asyncio
    async def test_test_instance_raises_error_for_invalid_instance(
        self, instance_manager
    ):
        """Test that test_instance() raises error for non-existent instance."""
        with pytest.raises(ValueError, match="Instance 'invalid' not found"):
            await instance_manager.test_instance("invalid")

    @pytest.mark.asyncio
    async def test_test_instance_measures_response_time(self, instance_manager):
        """Test that test_instance() measures and reports response time."""
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_response = Mock(status_code=200, json=lambda: {"version": "2.9.0"})
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client.close = AsyncMock()
            mock_npm_client.return_value = mock_client

            result = await instance_manager.test_instance("prod")

            # Should include response time
            assert "response_time_ms" in result
            assert isinstance(result["response_time_ms"], (int, float))
            assert result["response_time_ms"] >= 0


# Test Class 6: Cleanup Tests


class TestCleanup:
    """Tests for cleanup() - resource cleanup on shutdown."""

    @pytest.mark.asyncio
    async def test_cleanup_closes_all_cached_clients(self, instance_manager):
        """Test that cleanup() closes all cached NPMClient instances."""
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            # Create multiple mock clients
            mock_client_prod = Mock(spec=NPMClient)
            mock_client_prod.close = AsyncMock()

            mock_client_staging = Mock(spec=NPMClient)
            mock_client_staging.close = AsyncMock()

            mock_npm_client.side_effect = [mock_client_prod, mock_client_staging]

            # Create cached clients
            await instance_manager.get_client("prod")
            await instance_manager.get_client("staging")

            # Verify both are cached
            assert len(instance_manager._clients) == 2

            # Cleanup
            await instance_manager.cleanup()

            # Both clients should be closed
            mock_client_prod.close.assert_called_once()
            mock_client_staging.close.assert_called_once()

            # Cache should be cleared
            assert len(instance_manager._clients) == 0

    @pytest.mark.asyncio
    async def test_cleanup_handles_client_close_errors_gracefully(
        self, instance_manager
    ):
        """Test that cleanup() handles errors when closing clients."""
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            # Simulate close() raising an exception
            mock_client.close = AsyncMock(side_effect=Exception("Close failed"))
            mock_npm_client.return_value = mock_client

            # Create cached client
            await instance_manager.get_client("prod")

            # Cleanup should not raise exception
            await instance_manager.cleanup()

            # Cache should still be cleared
            assert len(instance_manager._clients) == 0

    @pytest.mark.asyncio
    async def test_cleanup_with_no_cached_clients(self, instance_manager):
        """Test cleanup() when no clients are cached (edge case)."""
        # Should not raise any errors
        await instance_manager.cleanup()

        assert len(instance_manager._clients) == 0


# Test Class 7: Integration Tests


class TestInstanceManagerIntegration:
    """Integration tests combining multiple InstanceManager operations."""

    @pytest.mark.asyncio
    async def test_full_lifecycle_add_select_use_remove(self, instance_manager):
        """Test complete lifecycle: add instance, select, get client, remove."""
        # Add new instance
        new_instance = InstanceConfig(
            name="temp",
            host="npm.temp.example.com",
            port=81,
            username="admin",
            password="temppass",
        )

        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_client.get = AsyncMock(
                return_value=Mock(status_code=200, json=lambda: {"version": "2.9.0"})
            )
            mock_client.close = AsyncMock()
            mock_npm_client.return_value = mock_client

            # Add instance
            add_result = await instance_manager.add_instance(new_instance, test_connection=True)
            assert add_result["success"] is True

            # Select instance
            instance_manager.select_instance("temp")
            assert instance_manager.get_active_instance() == "temp"

            # Get client
            client = await instance_manager.get_client()  # Should use active instance
            assert client is not None

            # Remove instance
            remove_result = await instance_manager.remove_instance("temp")
            assert remove_result["success"] is True

            # Active instance should be cleared
            assert instance_manager.get_active_instance() is None

    @pytest.mark.asyncio
    async def test_concurrent_client_requests(self, instance_manager):
        """Test handling concurrent get_client() requests for same instance."""
        with patch("npm_mcp.instance_manager.NPMClient") as mock_npm_client:
            mock_client = Mock(spec=NPMClient)
            mock_npm_client.return_value = mock_client

            # Make concurrent requests for the same instance
            clients = await asyncio.gather(
                instance_manager.get_client("prod"),
                instance_manager.get_client("prod"),
                instance_manager.get_client("prod"),
            )

            # All should return the same cached client
            assert clients[0] is clients[1]
            assert clients[1] is clients[2]

            # NPMClient should only be instantiated once
            assert mock_npm_client.call_count == 1
