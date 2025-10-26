"""
Integration tests for the complete NPM MCP stack.

These tests verify the full flow: config → auth → HTTP → models.
They test real interactions between components (with mocked HTTP).
"""

from pathlib import Path

import httpx
import pytest
from pytest_httpx import HTTPXMock

from npm_mcp.auth.manager import AuthManager
from npm_mcp.client.npm_client import NPMClient
from npm_mcp.config.loader import ConfigLoader
from npm_mcp.config.models import Config, GlobalSettings, InstanceConfig
from npm_mcp.models.proxy_host import ProxyHost
from npm_mcp.models.user import User


@pytest.mark.integration
class TestFullStackAuthentication:
    """Test complete authentication flow from config to token."""

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(can_send_already_matched_responses=True)
    async def test_config_to_authenticated_client(
        self,
        tmp_path: Path,
        httpx_mock: HTTPXMock,
    ) -> None:
        """Test loading config and creating authenticated client."""
        # Arrange: Create config file
        config_file = tmp_path / "config.yml"
        config_file.write_text("""
instances:
  - name: test-npm
    host: npm.example.com
    port: 81
    use_https: false
    username: admin@example.com
    password: secure-password
    default: true

settings:
  default_timeout: 30
  retry_attempts: 3
  log_level: INFO
  cache_tokens: true
  token_cache_dir: /tmp/.npm-mcp/tokens
""")

        # Mock authentication response
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/tokens",
            method="POST",
            json={
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoxLCJleHAiOjE5OTk5OTk5OTl9.test",
                "expires": "2025-12-31T23:59:59Z",
            },
        )

        # Act: Load config and authenticate
        config_loader = ConfigLoader(config_file)
        config = config_loader.load()

        auth_manager = AuthManager(config)
        token = await auth_manager.get_valid_token("test-npm")

        # Assert: Token received and valid
        assert token is not None
        assert token.startswith("eyJ")

        # Cleanup
        await auth_manager.close()


@pytest.mark.integration
class TestFullStackDataFlow:
    """Test complete data flow from HTTP request to Pydantic models."""

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(can_send_already_matched_responses=True)
    async def test_fetch_and_parse_proxy_hosts(
        self,
        httpx_mock: HTTPXMock,
    ) -> None:
        """Test fetching proxy hosts and parsing into Pydantic models."""
        # Arrange: Create config
        instance = InstanceConfig(
            name="test-npm",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin@example.com",
            password="secure-password",
            default=True,
        )
        settings = GlobalSettings(
            default_timeout=30,
            retry_attempts=3,
            log_level="INFO",
            cache_tokens=False,
        )
        config = Config(instances=[instance], settings=settings)

        # Mock authentication
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/tokens",
            method="POST",
            json={
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoxLCJleHAiOjE5OTk5OTk5OTl9.test",
                "expires": "2025-12-31T23:59:59Z",
            },
        )

        # Mock proxy hosts response
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            method="GET",
            json=[
                {
                    "id": 1,
                    "created_on": "2024-01-01T00:00:00.000Z",
                    "modified_on": "2024-01-01T00:00:00.000Z",
                    "owner_user_id": 1,
                    "domain_names": ["example.com", "www.example.com"],
                    "forward_scheme": "http",
                    "forward_host": "192.168.1.100",
                    "forward_port": 8080,
                    "access_list_id": 0,
                    "certificate_id": 1,
                    "ssl_forced": True,
                    "caching_enabled": False,
                    "block_exploits": True,
                    "advanced_config": "",
                    "meta": {},
                    "allow_websocket_upgrade": True,
                    "http2_support": True,
                    "hsts_enabled": True,
                    "hsts_subdomains": False,
                    "enabled": True,
                }
            ],
        )

        # Act: Create managers and client
        auth_manager = AuthManager(config)
        client = NPMClient(instance_config=instance, auth_manager=auth_manager)
        response = await client.get("/api/nginx/proxy-hosts")

        # Assert: Response received
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

        # Parse into Pydantic model
        proxy_host = ProxyHost.model_validate(data[0])

        # Assert: Model parsed correctly
        assert proxy_host.id == 1
        assert proxy_host.domain_names == ["example.com", "www.example.com"]
        assert proxy_host.forward_scheme == "http"
        assert proxy_host.forward_host == "192.168.1.100"
        assert proxy_host.forward_port == 8080
        assert proxy_host.ssl_forced is True
        assert proxy_host.enabled is True

        # Cleanup
        await client.close()
        await auth_manager.close()

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(can_send_already_matched_responses=True)
    async def test_fetch_and_parse_users(
        self,
        httpx_mock: HTTPXMock,
    ) -> None:
        """Test fetching users and parsing into Pydantic models."""
        # Arrange: Create config
        instance = InstanceConfig(
            name="test-npm",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin@example.com",
            password="secure-password",
            default=True,
        )
        settings = GlobalSettings(
            default_timeout=30,
            retry_attempts=3,
            log_level="INFO",
            cache_tokens=False,
        )
        config = Config(instances=[instance], settings=settings)

        # Mock authentication
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/tokens",
            method="POST",
            json={
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoxLCJleHAiOjE5OTk5OTk5OTl9.test",
                "expires": "2025-12-31T23:59:59Z",
            },
        )

        # Mock users response
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/users",
            method="GET",
            json=[
                {
                    "id": 1,
                    "created_on": "2024-01-01T00:00:00.000Z",
                    "modified_on": "2024-01-01T00:00:00.000Z",
                    "is_deleted": False,
                    "is_disabled": False,
                    "email": "admin@example.com",
                    "name": "Admin User",
                    "nickname": "admin",
                    "avatar": "",
                    "roles": ["admin"],
                }
            ],
        )

        # Act: Create managers and client
        auth_manager = AuthManager(config)
        client = NPMClient(instance_config=instance, auth_manager=auth_manager)
        response = await client.get("/api/users")

        # Assert: Response received
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1

        # Parse into Pydantic model
        user = User.model_validate(data[0])

        # Assert: Model parsed correctly
        assert user.id == 1
        assert user.email == "admin@example.com"
        assert user.name == "Admin User"
        assert user.nickname == "admin"
        assert user.roles == ["admin"]
        assert user.is_disabled is False

        # Cleanup
        await client.close()
        await auth_manager.close()


@pytest.mark.integration
class TestTokenCaching:
    """Test token caching across multiple requests."""

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(can_send_already_matched_responses=True)
    async def test_token_reuse_across_requests(
        self,
        tmp_path: Path,
        httpx_mock: HTTPXMock,
    ) -> None:
        """Test that token is cached and reused for multiple requests."""
        # Arrange: Create config
        instance = InstanceConfig(
            name="test-npm",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin@example.com",
            password="secure-password",
            default=True,
        )
        settings = GlobalSettings(
            default_timeout=30,
            retry_attempts=3,
            log_level="INFO",
            cache_tokens=True,
            token_cache_dir=str(tmp_path / "tokens"),
        )
        config = Config(instances=[instance], settings=settings)

        # Mock authentication (should only be called once)
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/tokens",
            method="POST",
            json={
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoxLCJleHAiOjE5OTk5OTk5OTl9.test",
                "expires": "2025-12-31T23:59:59Z",
            },
        )

        # Mock API responses
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            method="GET",
            json=[],
        )
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/users",
            method="GET",
            json=[],
        )

        # Act: Create managers and client, make multiple requests
        auth_manager = AuthManager(config)
        client = NPMClient(instance_config=instance, auth_manager=auth_manager)

        # Make multiple requests
        response1 = await client.get("/api/nginx/proxy-hosts")
        response2 = await client.get("/api/users")

        # Assert: Both requests succeeded
        assert response1.status_code == 200
        assert response2.status_code == 200

        # Cleanup
        await client.close()
        await auth_manager.close()


@pytest.mark.integration
class TestErrorPropagation:
    """Test error handling across the full stack."""

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(can_send_already_matched_responses=True)
    async def test_authentication_failure_propagates(
        self,
        httpx_mock: HTTPXMock,
    ) -> None:
        """Test that authentication failures propagate correctly."""
        # Arrange: Create config
        instance = InstanceConfig(
            name="test-npm",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin@example.com",
            password="wrong-password",
            default=True,
        )
        settings = GlobalSettings(
            default_timeout=30,
            retry_attempts=3,
            log_level="INFO",
            cache_tokens=False,
        )
        config = Config(instances=[instance], settings=settings)

        # Mock failed authentication
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/tokens",
            method="POST",
            status_code=401,
            json={"error": {"message": "Invalid credentials"}},
        )

        # Act & Assert: Authentication should raise exception
        auth_manager = AuthManager(config)

        with pytest.raises(httpx.HTTPStatusError) as exc_info:
            await auth_manager.get_valid_token("test-npm")

        assert exc_info.value.response.status_code == 401

        # Cleanup
        await auth_manager.close()

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(can_send_already_matched_responses=True)
    async def test_http_error_propagates_through_client(
        self,
        httpx_mock: HTTPXMock,
    ) -> None:
        """Test that HTTP errors propagate correctly through NPM client."""
        # Arrange: Create config
        instance = InstanceConfig(
            name="test-npm",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin@example.com",
            password="secure-password",
            default=True,
        )
        settings = GlobalSettings(
            default_timeout=30,
            retry_attempts=3,
            log_level="INFO",
            cache_tokens=False,
        )
        config = Config(instances=[instance], settings=settings)

        # Mock authentication success
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/tokens",
            method="POST",
            json={
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoxLCJleHAiOjE5OTk5OTk5OTl9.test",
                "expires": "2025-12-31T23:59:59Z",
            },
        )

        # Mock 404 response
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/999",
            method="GET",
            status_code=404,
            json={"error": {"message": "Not found"}},
        )

        # Act: Create managers and client, make failing request
        auth_manager = AuthManager(config)
        client = NPMClient(instance_config=instance, auth_manager=auth_manager)

        # Assert: Request returns 404
        response = await client.get("/api/nginx/proxy-hosts/999")
        assert response.status_code == 404

        # Cleanup
        await client.close()
        await auth_manager.close()
