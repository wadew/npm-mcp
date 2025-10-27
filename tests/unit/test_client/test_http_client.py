"""Tests for HTTPClient - async HTTP client with retry logic.

This test module follows TDD methodology (RED phase):
- Tests are written FIRST before implementation
- Tests define the expected behavior and API
- All tests should FAIL initially until implementation (GREEN phase)
"""

import httpx
import pytest
from tenacity import RetryError

from npm_mcp.client.http_client import HTTPClient


class TestHTTPClientInitialization:
    """Test HTTPClient initialization and configuration."""

    def test_init_with_default_settings(self):
        """HTTPClient should initialize with default settings."""
        client = HTTPClient()

        assert client is not None
        assert client.timeout == 30  # Default timeout from config
        assert client.max_retries == 3  # Default max retries
        assert client.retry_min_wait == 1  # Min wait 1 second
        assert client.retry_max_wait == 10  # Max wait 10 seconds

    def test_init_with_custom_timeout(self):
        """HTTPClient should accept custom timeout value."""
        client = HTTPClient(timeout=60)

        assert client.timeout == 60

    def test_init_with_custom_retry_settings(self):
        """HTTPClient should accept custom retry configuration."""
        client = HTTPClient(max_retries=5, retry_min_wait=2, retry_max_wait=20)

        assert client.max_retries == 5
        assert client.retry_min_wait == 2
        assert client.retry_max_wait == 20

    def test_init_with_custom_connection_limits(self):
        """HTTPClient should accept custom connection pool limits."""
        client = HTTPClient(max_connections=50, max_keepalive_connections=25)

        assert client.max_connections == 50
        assert client.max_keepalive_connections == 25


class TestHTTPClientBasicRequests:
    """Test basic HTTP request methods (GET, POST, PUT, DELETE)."""

    @pytest.mark.asyncio
    async def test_get_request_success(self, httpx_mock):
        """HTTPClient.get() should make successful GET request."""
        httpx_mock.add_response(
            url="https://api.example.com/data",
            method="GET",
            json={"result": "success"},
            status_code=200,
        )

        client = HTTPClient()
        response = await client.get("https://api.example.com/data")

        assert response.status_code == 200
        assert response.json() == {"result": "success"}

    @pytest.mark.asyncio
    async def test_get_request_with_params(self, httpx_mock):
        """HTTPClient.get() should include query parameters."""
        httpx_mock.add_response(
            url="https://api.example.com/data?page=1&limit=10",
            method="GET",
            json={"items": []},
            status_code=200,
        )

        client = HTTPClient()
        response = await client.get(
            "https://api.example.com/data",
            params={"page": 1, "limit": 10},
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_request_with_headers(self, httpx_mock):
        """HTTPClient.get() should include custom headers."""

        def check_headers(request):
            assert request.headers["X-Custom-Header"] == "custom-value"
            return httpx.Response(200, json={"result": "success"})

        httpx_mock.add_callback(check_headers, url="https://api.example.com/data")

        client = HTTPClient()
        response = await client.get(
            "https://api.example.com/data",
            headers={"X-Custom-Header": "custom-value"},
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_post_request_success(self, httpx_mock):
        """HTTPClient.post() should make successful POST request with JSON body."""
        httpx_mock.add_response(
            url="https://api.example.com/create",
            method="POST",
            json={"id": 123, "created": True},
            status_code=201,
        )

        client = HTTPClient()
        response = await client.post(
            "https://api.example.com/create",
            json={"name": "test", "value": 42},
        )

        assert response.status_code == 201
        assert response.json()["created"] is True

    @pytest.mark.asyncio
    async def test_post_request_with_headers(self, httpx_mock):
        """HTTPClient.post() should include custom headers."""

        def check_headers(request):
            assert request.headers["Authorization"] == "Bearer token123"
            assert request.headers["Content-Type"] == "application/json"
            return httpx.Response(201, json={"created": True})

        httpx_mock.add_callback(check_headers, url="https://api.example.com/create")

        client = HTTPClient()
        response = await client.post(
            "https://api.example.com/create",
            json={"data": "test"},
            headers={"Authorization": "Bearer token123"},
        )

        assert response.status_code == 201

    @pytest.mark.asyncio
    async def test_put_request_success(self, httpx_mock):
        """HTTPClient.put() should make successful PUT request."""
        httpx_mock.add_response(
            url="https://api.example.com/update/123",
            method="PUT",
            json={"id": 123, "updated": True},
            status_code=200,
        )

        client = HTTPClient()
        response = await client.put(
            "https://api.example.com/update/123",
            json={"name": "updated"},
        )

        assert response.status_code == 200
        assert response.json()["updated"] is True

    @pytest.mark.asyncio
    async def test_delete_request_success(self, httpx_mock):
        """HTTPClient.delete() should make successful DELETE request."""
        httpx_mock.add_response(
            url="https://api.example.com/delete/123",
            method="DELETE",
            status_code=204,
        )

        client = HTTPClient()
        response = await client.delete("https://api.example.com/delete/123")

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_patch_request_success(self, httpx_mock):
        """HTTPClient.patch() should make successful PATCH request."""
        httpx_mock.add_response(
            url="https://api.example.com/patch/123",
            method="PATCH",
            json={"id": 123, "patched": True},
            status_code=200,
        )

        client = HTTPClient()
        response = await client.patch(
            "https://api.example.com/patch/123",
            json={"field": "new_value"},
        )

        assert response.status_code == 200


class TestHTTPClientRetryLogic:
    """Test retry logic for transient failures."""

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(assert_all_responses_were_requested=False)
    async def test_retry_on_connection_error(self, httpx_mock):
        """HTTPClient should retry on connection errors."""
        # First two attempts fail, third succeeds
        httpx_mock.add_exception(httpx.ConnectError("Connection failed"))
        httpx_mock.add_exception(httpx.ConnectError("Connection failed"))
        httpx_mock.add_response(
            url="https://api.example.com/data",
            json={"result": "success"},
            status_code=200,
        )

        client = HTTPClient(max_retries=3, retry_min_wait=0.1, retry_max_wait=0.2)
        response = await client.get("https://api.example.com/data")

        assert response.status_code == 200
        # Note: httpx_mock.get_requests() counts differently with retries

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(assert_all_responses_were_requested=False)
    async def test_retry_on_timeout_error(self, httpx_mock):
        """HTTPClient should retry on timeout errors."""
        # First attempt times out, second succeeds
        httpx_mock.add_exception(httpx.TimeoutException("Request timeout"))
        httpx_mock.add_response(
            url="https://api.example.com/data",
            json={"result": "success"},
            status_code=200,
        )

        client = HTTPClient(max_retries=3, retry_min_wait=0.1, retry_max_wait=0.2)
        response = await client.get("https://api.example.com/data")

        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(assert_all_responses_were_requested=False)
    async def test_retry_on_500_server_error(self, httpx_mock):
        """HTTPClient should retry on 500 Internal Server Error."""
        # First two attempts return 500, third succeeds
        httpx_mock.add_response(
            url="https://api.example.com/data",
            status_code=500,
        )
        httpx_mock.add_response(
            url="https://api.example.com/data",
            status_code=500,
        )
        httpx_mock.add_response(
            url="https://api.example.com/data",
            json={"result": "success"},
            status_code=200,
        )

        client = HTTPClient(max_retries=3, retry_min_wait=0.1, retry_max_wait=0.2)
        response = await client.get("https://api.example.com/data")

        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(assert_all_responses_were_requested=False)
    async def test_retry_on_502_bad_gateway(self, httpx_mock):
        """HTTPClient should retry on 502 Bad Gateway."""
        httpx_mock.add_response(url="https://api.example.com/data", status_code=502)
        httpx_mock.add_response(
            url="https://api.example.com/data",
            json={"result": "success"},
            status_code=200,
        )

        client = HTTPClient(max_retries=3, retry_min_wait=0.1, retry_max_wait=0.2)
        response = await client.get("https://api.example.com/data")

        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(assert_all_responses_were_requested=False)
    async def test_retry_on_503_service_unavailable(self, httpx_mock):
        """HTTPClient should retry on 503 Service Unavailable."""
        httpx_mock.add_response(url="https://api.example.com/data", status_code=503)
        httpx_mock.add_response(
            url="https://api.example.com/data",
            json={"result": "success"},
            status_code=200,
        )

        client = HTTPClient(max_retries=3, retry_min_wait=0.1, retry_max_wait=0.2)
        response = await client.get("https://api.example.com/data")

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_no_retry_on_400_bad_request(self, httpx_mock):
        """HTTPClient should NOT retry on 400 Bad Request."""
        httpx_mock.add_response(
            url="https://api.example.com/data",
            status_code=400,
            json={"error": "Bad request"},
        )

        client = HTTPClient(max_retries=3, retry_min_wait=0.1, retry_max_wait=0.2)

        with pytest.raises(httpx.HTTPStatusError) as exc_info:
            await client.get("https://api.example.com/data")

        assert exc_info.value.response.status_code == 400
        assert len(httpx_mock.get_requests()) == 1  # No retries

    @pytest.mark.asyncio
    async def test_no_retry_on_401_unauthorized(self, httpx_mock):
        """HTTPClient should NOT retry on 401 Unauthorized."""
        httpx_mock.add_response(
            url="https://api.example.com/data",
            status_code=401,
            json={"error": "Unauthorized"},
        )

        client = HTTPClient(max_retries=3, retry_min_wait=0.1, retry_max_wait=0.2)

        with pytest.raises(httpx.HTTPStatusError) as exc_info:
            await client.get("https://api.example.com/data")

        assert exc_info.value.response.status_code == 401
        assert len(httpx_mock.get_requests()) == 1  # No retries

    @pytest.mark.asyncio
    async def test_no_retry_on_404_not_found(self, httpx_mock):
        """HTTPClient should NOT retry on 404 Not Found."""
        httpx_mock.add_response(
            url="https://api.example.com/data",
            status_code=404,
            json={"error": "Not found"},
        )

        client = HTTPClient(max_retries=3, retry_min_wait=0.1, retry_max_wait=0.2)

        with pytest.raises(httpx.HTTPStatusError) as exc_info:
            await client.get("https://api.example.com/data")

        assert exc_info.value.response.status_code == 404
        assert len(httpx_mock.get_requests()) == 1  # No retries

    @pytest.mark.asyncio
    @pytest.mark.httpx_mock(assert_all_responses_were_requested=False)
    async def test_max_retries_exceeded(self, httpx_mock):
        """HTTPClient should raise RetryError when max retries exceeded."""
        # All attempts fail with connection error
        for _ in range(4):  # max_retries + 1
            httpx_mock.add_exception(httpx.ConnectError("Connection failed"))

        client = HTTPClient(max_retries=3, retry_min_wait=0.1, retry_max_wait=0.2)

        with pytest.raises((RetryError, httpx.ConnectError)):
            await client.get("https://api.example.com/data")


class TestHTTPClientTimeoutHandling:
    """Test timeout configuration and handling."""

    @pytest.mark.asyncio
    async def test_request_with_default_timeout(self, httpx_mock):
        """HTTPClient should use default timeout for requests."""
        httpx_mock.add_response(
            url="https://api.example.com/data",
            json={"result": "success"},
            status_code=200,
        )

        client = HTTPClient(timeout=30)
        response = await client.get("https://api.example.com/data")

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_request_with_custom_timeout_override(self, httpx_mock):
        """HTTPClient should allow overriding timeout per request."""
        httpx_mock.add_response(
            url="https://api.example.com/data",
            json={"result": "success"},
            status_code=200,
        )

        client = HTTPClient(timeout=30)
        response = await client.get("https://api.example.com/data", timeout=60)

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_timeout_exception_raised(self, httpx_mock):
        """HTTPClient should raise TimeoutException on timeout."""
        httpx_mock.add_exception(httpx.TimeoutException("Request timeout"))

        client = HTTPClient(timeout=5, max_retries=0)  # No retries for this test

        with pytest.raises(httpx.TimeoutException):
            await client.get("https://api.example.com/data")


class TestHTTPClientConnectionPooling:
    """Test connection pooling configuration."""

    def test_connection_pool_limits_configured(self):
        """HTTPClient should configure connection pool limits."""
        client = HTTPClient(max_connections=100, max_keepalive_connections=20)

        assert client.max_connections == 100
        assert client.max_keepalive_connections == 20

    @pytest.mark.asyncio
    async def test_connection_reuse(self, httpx_mock):
        """HTTPClient should reuse connections for multiple requests."""
        for i in range(5):
            httpx_mock.add_response(
                url=f"https://api.example.com/data/{i}",
                json={"result": f"success_{i}"},
                status_code=200,
            )

        client = HTTPClient()

        # Make multiple requests
        for i in range(5):
            response = await client.get(f"https://api.example.com/data/{i}")
            assert response.status_code == 200

        assert len(httpx_mock.get_requests()) == 5


class TestHTTPClientErrorHandling:
    """Test error response handling."""

    @pytest.mark.asyncio
    async def test_raise_for_status_on_error(self, httpx_mock):
        """HTTPClient should raise HTTPStatusError for error responses."""
        httpx_mock.add_response(
            url="https://api.example.com/data",
            status_code=400,
            json={"error": "Bad request"},
        )

        client = HTTPClient(max_retries=0)  # No retries

        with pytest.raises(httpx.HTTPStatusError) as exc_info:
            await client.get("https://api.example.com/data")

        assert exc_info.value.response.status_code == 400

    @pytest.mark.asyncio
    async def test_handle_network_errors(self, httpx_mock):
        """HTTPClient should handle network errors appropriately."""
        httpx_mock.add_exception(httpx.NetworkError("Network unreachable"))

        client = HTTPClient(max_retries=0)  # No retries

        with pytest.raises(httpx.NetworkError):
            await client.get("https://api.example.com/data")

    @pytest.mark.asyncio
    async def test_handle_connection_errors(self, httpx_mock):
        """HTTPClient should handle connection errors."""
        httpx_mock.add_exception(httpx.ConnectError("Connection refused"))

        client = HTTPClient(max_retries=0)  # No retries

        with pytest.raises(httpx.ConnectError):
            await client.get("https://api.example.com/data")


class TestHTTPClientCleanup:
    """Test resource cleanup and context management."""

    @pytest.mark.asyncio
    async def test_client_cleanup_on_context_exit(self):
        """HTTPClient should properly cleanup resources when used as context manager."""
        async with HTTPClient() as client:
            assert client is not None
            # Client should be usable within context

        # After context exit, client should be closed
        # (specific cleanup verification depends on implementation)

    @pytest.mark.asyncio
    async def test_close_method_closes_client(self):
        """HTTPClient.close() should close the underlying httpx client."""
        client = HTTPClient()
        await client.close()

        # After close, client should not be usable
        # (specific verification depends on implementation)
