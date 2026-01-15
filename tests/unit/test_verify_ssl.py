"""Tests for verify_ssl option across the stack.

This module tests the verify_ssl feature following TDD methodology:
- InstanceConfig model with verify_ssl field
- HTTPClient with verify parameter
- NPMClient passing verify_ssl to HTTPClient
- Instance tools accepting verify_ssl parameter
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from npm_mcp.client.http_client import HTTPClient
from npm_mcp.client.npm_client import NPMClient
from npm_mcp.config.models import InstanceConfig


class TestInstanceConfigVerifySSL:
    """Tests for verify_ssl field in InstanceConfig."""

    def test_verify_ssl_defaults_to_true(self) -> None:
        """Test that verify_ssl defaults to True for security."""
        config = InstanceConfig(
            name="test-instance",
            host="192.168.1.100",
        )

        assert config.verify_ssl is True

    def test_verify_ssl_can_be_set_to_false(self) -> None:
        """Test that verify_ssl can be explicitly set to False."""
        config = InstanceConfig(
            name="test-instance",
            host="192.168.1.100",
            verify_ssl=False,
        )

        assert config.verify_ssl is False

    def test_verify_ssl_can_be_set_to_true(self) -> None:
        """Test that verify_ssl can be explicitly set to True."""
        config = InstanceConfig(
            name="test-instance",
            host="192.168.1.100",
            verify_ssl=True,
        )

        assert config.verify_ssl is True

    def test_verify_ssl_in_serialization(self) -> None:
        """Test that verify_ssl is included in model serialization."""
        config = InstanceConfig(
            name="test",
            host="192.168.1.100",
            verify_ssl=False,
        )

        config_dict = config.model_dump()
        assert "verify_ssl" in config_dict
        assert config_dict["verify_ssl"] is False

    def test_verify_ssl_deserialization(self) -> None:
        """Test that verify_ssl can be deserialized from dict."""
        config_dict = {
            "name": "homelab",
            "host": "192.168.1.50",
            "verify_ssl": False,
        }

        config = InstanceConfig(**config_dict)
        assert config.verify_ssl is False


class TestHTTPClientVerify:
    """Tests for verify parameter in HTTPClient."""

    def test_http_client_verify_defaults_to_true(self) -> None:
        """Test that HTTPClient verify defaults to True."""
        client = HTTPClient()
        # The underlying httpx client should have verify=True by default
        assert client._verify is True

    def test_http_client_verify_false_disables_ssl_verification(self) -> None:
        """Test that HTTPClient with verify=False disables SSL verification."""
        client = HTTPClient(verify=False)
        # When verify=False, the httpx client should be configured accordingly
        assert hasattr(client, "_verify")
        assert client._verify is False

    def test_http_client_verify_true_enables_ssl_verification(self) -> None:
        """Test that HTTPClient with verify=True enables SSL verification."""
        client = HTTPClient(verify=True)
        assert hasattr(client, "_verify")
        assert client._verify is True


class TestNPMClientVerifySSL:
    """Tests for verify_ssl in NPMClient."""

    def test_npm_client_passes_verify_ssl_to_http_client(self) -> None:
        """Test that NPMClient passes verify_ssl from config to HTTPClient."""
        instance_config = InstanceConfig(
            name="test",
            host="192.168.1.100",
            verify_ssl=False,
        )
        auth_manager = MagicMock()

        with patch("npm_mcp.client.npm_client.HTTPClient") as mock_http_client:
            NPMClient(instance_config, auth_manager)
            # Verify HTTPClient was called with verify=False
            mock_http_client.assert_called_once()
            call_kwargs = mock_http_client.call_args[1]
            assert "verify" in call_kwargs
            assert call_kwargs["verify"] is False

    def test_npm_client_passes_verify_ssl_true(self) -> None:
        """Test that NPMClient passes verify_ssl=True from config."""
        instance_config = InstanceConfig(
            name="test",
            host="192.168.1.100",
            verify_ssl=True,
        )
        auth_manager = MagicMock()

        with patch("npm_mcp.client.npm_client.HTTPClient") as mock_http_client:
            NPMClient(instance_config, auth_manager)
            call_kwargs = mock_http_client.call_args[1]
            assert call_kwargs["verify"] is True

    def test_npm_client_default_verify_ssl(self) -> None:
        """Test that NPMClient uses default verify_ssl=True."""
        instance_config = InstanceConfig(
            name="test",
            host="192.168.1.100",
            # verify_ssl not specified, should default to True
        )
        auth_manager = MagicMock()

        with patch("npm_mcp.client.npm_client.HTTPClient") as mock_http_client:
            NPMClient(instance_config, auth_manager)
            call_kwargs = mock_http_client.call_args[1]
            assert call_kwargs["verify"] is True


class TestAuthManagerVerifySSL:
    """Tests for verify_ssl in AuthManager."""

    @pytest.mark.asyncio
    async def test_auth_manager_uses_verify_ssl(self) -> None:
        """Test that AuthManager passes verify_ssl to httpx client."""
        from npm_mcp.auth.manager import AuthManager
        from npm_mcp.config.models import Config, GlobalSettings

        instance_config = InstanceConfig(
            name="test",
            host="192.168.1.100",
            port=81,
            use_https=True,
            verify_ssl=False,
            username="admin@test.com",
            password="secret",
        )

        config = Config(
            instances=[instance_config],
            settings=GlobalSettings(),
        )

        auth_manager = AuthManager(config)

        with patch("npm_mcp.auth.manager.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=None)
            mock_response = MagicMock()
            mock_response.json.return_value = {"token": "test-token"}
            mock_response.raise_for_status = MagicMock()
            mock_client.post = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client

            await auth_manager.authenticate("test")

            # Verify AsyncClient was called with verify=False
            mock_client_class.assert_called_once()
            call_kwargs = mock_client_class.call_args[1]
            assert "verify" in call_kwargs
            assert call_kwargs["verify"] is False


class TestInstanceToolsVerifySSL:
    """Tests for verify_ssl in instance management tools."""

    def test_instance_to_dict_includes_verify_ssl(self) -> None:
        """Test that instance_to_dict includes verify_ssl field."""
        from npm_mcp.tools.instance import instance_to_dict

        instance = InstanceConfig(
            name="test",
            host="192.168.1.100",
            verify_ssl=False,
        )

        result = instance_to_dict(instance)
        assert "verify_ssl" in result
        assert result["verify_ssl"] is False

    def test_instance_to_dict_verify_ssl_true(self) -> None:
        """Test that instance_to_dict shows verify_ssl=True."""
        from npm_mcp.tools.instance import instance_to_dict

        instance = InstanceConfig(
            name="test",
            host="192.168.1.100",
            verify_ssl=True,
        )

        result = instance_to_dict(instance)
        assert result["verify_ssl"] is True

    @pytest.mark.asyncio
    async def test_manage_instance_create_with_verify_ssl(self) -> None:
        """Test npm_manage_instance create operation accepts verify_ssl."""
        from npm_mcp.tools.instance import npm_manage_instance

        # Create a mock context
        mock_ctx = MagicMock()
        mock_server_ctx = MagicMock()
        mock_server_ctx.instance_manager.add_instance = AsyncMock(return_value={"success": True})
        mock_ctx.request_context.lifespan_context = mock_server_ctx

        result = await npm_manage_instance(
            operation="create",
            instance_name="test-instance",
            ctx=mock_ctx,
            host="192.168.1.100",
            username="admin",
            password="secret",
            verify_ssl=False,
        )

        assert result["success"] is True
        # Verify the instance was created with verify_ssl=False
        call_args = mock_server_ctx.instance_manager.add_instance.call_args
        created_instance = call_args[0][0]
        assert created_instance.verify_ssl is False

    @pytest.mark.asyncio
    async def test_manage_instance_update_with_verify_ssl(self) -> None:
        """Test npm_manage_instance update operation accepts verify_ssl."""
        from npm_mcp.tools.instance import npm_manage_instance

        # Create existing instance
        existing_instance = InstanceConfig(
            name="test-instance",
            host="192.168.1.100",
            verify_ssl=True,
        )

        # Create a mock context
        mock_ctx = MagicMock()
        mock_server_ctx = MagicMock()
        mock_server_ctx.config.get_instance.return_value = existing_instance
        mock_server_ctx.config.instances = [existing_instance]
        mock_ctx.request_context.lifespan_context = mock_server_ctx

        result = await npm_manage_instance(
            operation="update",
            instance_name="test-instance",
            ctx=mock_ctx,
            verify_ssl=False,
        )

        assert result["success"] is True
        # Verify the instance was updated with verify_ssl=False
        assert existing_instance.verify_ssl is False
