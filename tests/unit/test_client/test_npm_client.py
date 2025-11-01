"""Tests for NPMClient - NPM-specific API client with authentication.

This test module follows TDD methodology (RED phase):
- Tests are written FIRST before implementation
- Tests define the expected behavior and API
- All tests should FAIL initially until implementation (GREEN phase)
"""

from unittest.mock import AsyncMock, patch

import httpx
import pytest

from npm_mcp.client.npm_client import NPMClient
from npm_mcp.config.models import Config, GlobalSettings, InstanceConfig


class TestNPMClientInitialization:
    """Test NPMClient initialization."""

    def test_init_with_instance_config_and_auth_manager(self):
        """NPMClient should initialize with instance config and auth manager."""
        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=True,
            username="admin",
            password="pass123",
        )

        config = Config(
            instances=[instance],
            settings=GlobalSettings(),
        )

        from npm_mcp.auth.manager import AuthManager

        auth_manager = AuthManager(config)

        client = NPMClient(instance_config=instance, auth_manager=auth_manager)

        assert client is not None
        assert client.instance_config == instance
        assert client.auth_manager == auth_manager

    def test_init_builds_base_url_http(self):
        """NPMClient should build correct HTTP base URL."""
        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        config = Config(instances=[instance], settings=GlobalSettings())
        from npm_mcp.auth.manager import AuthManager

        auth_manager = AuthManager(config)

        client = NPMClient(instance_config=instance, auth_manager=auth_manager)

        assert client.base_url == "http://npm.example.com:81"

    def test_init_builds_base_url_https(self):
        """NPMClient should build correct HTTPS base URL."""
        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=443,
            use_https=True,
            username="admin",
            password="pass123",
        )

        config = Config(instances=[instance], settings=GlobalSettings())
        from npm_mcp.auth.manager import AuthManager

        auth_manager = AuthManager(config)

        client = NPMClient(instance_config=instance, auth_manager=auth_manager)

        assert client.base_url == "https://npm.example.com:443"


class TestNPMClientAuthHeaderInjection:
    """Test automatic authentication header injection."""

    @pytest.mark.asyncio
    async def test_get_injects_auth_header(self, httpx_mock):
        """NPMClient.get() should automatically inject Authorization header."""

        def check_auth_header(request):
            assert "Authorization" in request.headers
            assert request.headers["Authorization"] == "Bearer test-token-123"
            return httpx.Response(200, json={"result": "success"})

        httpx_mock.add_callback(
            check_auth_header,
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        Config(instances=[instance], settings=GlobalSettings())

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="test-token-123")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.get("/api/nginx/proxy-hosts")

            assert response.status_code == 200
            mock_auth.get_valid_token.assert_called_once_with("test")

    @pytest.mark.asyncio
    async def test_post_injects_auth_header(self, httpx_mock):
        """NPMClient.post() should automatically inject Authorization header."""

        def check_auth_header(request):
            assert "Authorization" in request.headers
            assert request.headers["Authorization"] == "Bearer test-token-456"
            return httpx.Response(201, json={"id": 1, "created": True})

        httpx_mock.add_callback(
            check_auth_header,
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        Config(instances=[instance], settings=GlobalSettings())

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="test-token-456")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.post(
                "/api/nginx/proxy-hosts",
                json={"domain_names": ["example.com"]},
            )

            assert response.status_code == 201
            mock_auth.get_valid_token.assert_called_once_with("test")

    @pytest.mark.asyncio
    async def test_preserves_custom_headers(self, httpx_mock):
        """NPMClient should preserve custom headers while adding auth header."""

        def check_headers(request):
            assert request.headers["Authorization"] == "Bearer token-789"
            assert request.headers["X-Custom-Header"] == "custom-value"
            # POST requests have Content-Type for JSON body
            assert request.headers["Content-Type"] == "application/json"
            return httpx.Response(201, json={"result": "success"})

        httpx_mock.add_callback(
            check_headers,
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            method="POST",
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token-789")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.post(
                "/api/nginx/proxy-hosts",
                json={"domain_names": ["example.com"]},
                headers={"X-Custom-Header": "custom-value"},
            )

            assert response.status_code == 201


class TestNPMClientHTTPMethods:
    """Test NPM client HTTP method wrappers."""

    @pytest.mark.asyncio
    async def test_get_request(self, httpx_mock):
        """NPMClient.get() should make GET request with base URL."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            method="GET",
            json={"data": [{"id": 1}]},
            status_code=200,
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.get("/api/nginx/proxy-hosts")

            assert response.status_code == 200
            assert response.json()["data"][0]["id"] == 1

    @pytest.mark.asyncio
    async def test_post_request_with_json(self, httpx_mock):
        """NPMClient.post() should make POST request with JSON body."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            method="POST",
            json={"id": 123, "created": True},
            status_code=201,
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.post(
                "/api/nginx/proxy-hosts",
                json={"domain_names": ["example.com"]},
            )

            assert response.status_code == 201
            assert response.json()["created"] is True

    @pytest.mark.asyncio
    async def test_put_request(self, httpx_mock):
        """NPMClient.put() should make PUT request."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/123",
            method="PUT",
            json={"id": 123, "updated": True},
            status_code=200,
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.put(
                "/api/nginx/proxy-hosts/123",
                json={"enabled": True},
            )

            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_delete_request(self, httpx_mock):
        """NPMClient.delete() should make DELETE request."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/123",
            method="DELETE",
            status_code=204,
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.delete("/api/nginx/proxy-hosts/123")

            assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_patch_request(self, httpx_mock):
        """NPMClient.patch() should make PATCH request."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/123",
            method="PATCH",
            json={"id": 123, "patched": True},
            status_code=200,
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.patch(
                "/api/nginx/proxy-hosts/123",
                json={"enabled": False},
            )

            assert response.status_code == 200


class TestNPMClientErrorHandling:
    """Test NPM client error handling."""

    @pytest.mark.asyncio
    async def test_401_triggers_reauthentication(self, httpx_mock):
        """NPMClient should re-authenticate on 401 Unauthorized."""
        # First request fails with 401, second succeeds
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            status_code=401,
            json={"error": "Unauthorized"},
        )
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            status_code=200,
            json={"data": []},
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            # First call returns old token, second call returns new token
            mock_auth.get_valid_token = AsyncMock(side_effect=["old-token", "new-token"])
            mock_auth.authenticate = AsyncMock(return_value="new-token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.get("/api/nginx/proxy-hosts")

            assert response.status_code == 200
            # Should have called authenticate to get new token
            mock_auth.authenticate.assert_called_once_with("test")

    @pytest.mark.asyncio
    async def test_404_raises_http_error(self, httpx_mock):
        """NPMClient should raise HTTPStatusError on 404."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/999",
            status_code=404,
            json={"error": "Not found"},
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)

            with pytest.raises(httpx.HTTPStatusError) as exc_info:
                await client.get("/api/nginx/proxy-hosts/999")

            assert exc_info.value.response.status_code == 404

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(assert_all_responses_were_requested=False)
    async def test_500_raises_http_error(self, httpx_mock):
        """NPMClient should raise HTTPStatusError on 500 (after retries)."""
        # All retry attempts return 500 (max_retries=3 means 3 total attempts)
        for _ in range(3):
            httpx_mock.add_response(
                url="http://npm.example.com:81/api/nginx/proxy-hosts",
                status_code=500,
                json={"error": "Internal server error"},
            )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)

            with pytest.raises(httpx.HTTPStatusError) as exc_info:
                await client.get("/api/nginx/proxy-hosts")

            assert exc_info.value.response.status_code == 500


class TestNPMClientIntegration:
    """Test NPMClient integration with AuthManager."""

    @pytest.mark.asyncio
    async def test_full_request_flow_with_auth(self, httpx_mock):
        """Test complete request flow with authentication."""
        # Mock auth endpoint
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/tokens",
            method="POST",
            json={"token": "jwt-token-123"},
            status_code=200,
        )

        # Mock API endpoint
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            method="GET",
            json={"data": [{"id": 1, "domain_names": ["example.com"]}]},
            status_code=200,
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin@example.com",
            password="password123",
        )

        config = Config(instances=[instance], settings=GlobalSettings())

        from npm_mcp.auth.manager import AuthManager

        auth_manager = AuthManager(config)

        client = NPMClient(instance_config=instance, auth_manager=auth_manager)
        response = await client.get("/api/nginx/proxy-hosts")

        assert response.status_code == 200
        assert len(response.json()["data"]) == 1


class TestNPMClientContextManager:
    """Test NPMClient as async context manager."""

    @pytest.mark.asyncio
    async def test_client_as_context_manager(self):
        """NPMClient should work as async context manager."""
        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value

            async with NPMClient(instance_config=instance, auth_manager=mock_auth) as client:
                assert client is not None
                # Client should be usable within context

            # After context exit, client resources should be cleaned up

    @pytest.mark.asyncio
    async def test_close_method(self):
        """NPMClient.close() should cleanup resources."""
        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            await client.close()

            # After close, client should not be usable


class TestNPMClientAdditionalCoverage:
    """Additional tests to achieve 80% coverage for npm_client.py."""

    @pytest.mark.asyncio
    async def test_401_retry_post(self, httpx_mock):
        """Test 401 retry for POST requests."""
        # First request fails with 401, second succeeds
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            method="POST",
            status_code=401,
            json={"error": "Unauthorized"},
        )
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            method="POST",
            status_code=201,
            json={"id": 1, "created": True},
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(side_effect=["old-token", "new-token"])
            mock_auth.authenticate = AsyncMock(return_value="new-token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.post("/api/nginx/proxy-hosts", json={"domain": "test.com"})

            assert response.status_code == 201
            mock_auth.authenticate.assert_called_once_with("test")

    @pytest.mark.asyncio
    async def test_401_retry_put(self, httpx_mock):
        """Test 401 retry for PUT requests."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/1",
            method="PUT",
            status_code=401,
            json={"error": "Unauthorized"},
        )
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/1",
            method="PUT",
            status_code=200,
            json={"id": 1, "updated": True},
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(side_effect=["old-token", "new-token"])
            mock_auth.authenticate = AsyncMock(return_value="new-token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.put("/api/nginx/proxy-hosts/1", json={"enabled": True})

            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_401_retry_delete(self, httpx_mock):
        """Test 401 retry for DELETE requests."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/1",
            method="DELETE",
            status_code=401,
            json={"error": "Unauthorized"},
        )
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/1",
            method="DELETE",
            status_code=200,
            json={"success": True},
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(side_effect=["old-token", "new-token"])
            mock_auth.authenticate = AsyncMock(return_value="new-token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.delete("/api/nginx/proxy-hosts/1")

            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_401_retry_patch(self, httpx_mock):
        """Test 401 retry for PATCH requests."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/1",
            method="PATCH",
            status_code=401,
            json={"error": "Unauthorized"},
        )
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts/1",
            method="PATCH",
            status_code=200,
            json={"id": 1, "patched": True},
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(side_effect=["old-token", "new-token"])
            mock_auth.authenticate = AsyncMock(return_value="new-token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.patch("/api/nginx/proxy-hosts/1", json={"enabled": False})

            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_with_params(self, httpx_mock):
        """Test GET request with query parameters."""
        httpx_mock.add_response(
            url="http://npm.example.com:81/api/nginx/proxy-hosts?expand=true&limit=10",
            method="GET",
            json={"data": []},
            status_code=200,
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.get(
                "/api/nginx/proxy-hosts", params={"expand": "true", "limit": "10"}
            )

            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_with_headers(self, httpx_mock):
        """Test GET request with custom headers."""

        def check_headers(request):
            assert request.headers["Authorization"] == "Bearer token"
            assert request.headers["X-Custom"] == "value"
            return httpx.Response(200, json={"data": []})

        httpx_mock.add_callback(
            check_headers,
            url="http://npm.example.com:81/api/nginx/proxy-hosts",
            method="GET",
        )

        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)
            response = await client.get("/api/nginx/proxy-hosts", headers={"X-Custom": "value"})

            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_unsupported_http_method(self):
        """Test that unsupported HTTP method raises ValueError."""
        instance = InstanceConfig(
            name="test",
            host="npm.example.com",
            port=81,
            use_https=False,
            username="admin",
            password="pass123",
        )

        with patch("npm_mcp.client.npm_client.AuthManager") as MockAuthManager:
            mock_auth = MockAuthManager.return_value
            mock_auth.get_valid_token = AsyncMock(return_value="token")

            client = NPMClient(instance_config=instance, auth_manager=mock_auth)

            with pytest.raises(ValueError, match="Unsupported HTTP method: INVALID"):
                await client._request_with_auth("INVALID", "/api/test")
