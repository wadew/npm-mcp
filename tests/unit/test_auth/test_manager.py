"""Comprehensive tests for AuthManager following TDD methodology.

This module tests the authentication manager for NPM MCP Server:
- JWT token parsing and validation
- Token expiration detection
- NPM authentication API calls
- Authentication error handling
- Credential validation
- Token caching (in-memory)

Coverage target: 85%+ for auth module
"""

import base64
import json
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import httpx
import pytest

from npm_mcp.auth.manager import AuthManager
from npm_mcp.config.models import Config, GlobalSettings, InstanceConfig

# ============================================================================
# Test Fixtures
# ============================================================================


@pytest.fixture
def instance_config_with_credentials() -> InstanceConfig:
    """Create instance config with username/password credentials."""
    return InstanceConfig(
        name="test-instance",
        host="npm.example.com",
        port=81,
        use_https=True,
        username="admin@example.com",
        password="secretpassword",
        default=True,
    )


@pytest.fixture
def instance_config_with_token() -> InstanceConfig:
    """Create instance config with pre-generated API token."""
    return InstanceConfig(
        name="test-instance",
        host="npm.example.com",
        port=81,
        use_https=True,
        api_token="pre-generated-jwt-token",
        default=True,
    )


@pytest.fixture
def instance_config_no_auth() -> InstanceConfig:
    """Create instance config without authentication credentials."""
    return InstanceConfig(
        name="test-instance",
        host="npm.example.com",
        port=81,
        use_https=True,
    )


@pytest.fixture
def global_settings() -> GlobalSettings:
    """Create global settings for testing."""
    return GlobalSettings(
        default_timeout=30,
        retry_attempts=3,
        log_level="INFO",
        cache_tokens=True,
    )


@pytest.fixture
def config_with_credentials(
    instance_config_with_credentials: InstanceConfig, global_settings: GlobalSettings
) -> Config:
    """Create complete config with credentials."""
    return Config(instances=[instance_config_with_credentials], settings=global_settings)


@pytest.fixture
def config_with_token(
    instance_config_with_token: InstanceConfig, global_settings: GlobalSettings
) -> Config:
    """Create complete config with pre-generated token."""
    return Config(instances=[instance_config_with_token], settings=global_settings)


@pytest.fixture
def config_no_auth(
    instance_config_no_auth: InstanceConfig, global_settings: GlobalSettings
) -> Config:
    """Create complete config without authentication."""
    return Config(instances=[instance_config_no_auth], settings=global_settings)


@pytest.fixture
def valid_jwt_token() -> str:
    """Generate a valid JWT token for testing.

    Creates a JWT token with:
    - Header: algorithm and token type
    - Payload: expiration time (1 hour from now), user info
    - Signature: base64-encoded signature (not cryptographically valid)
    """
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
        "iat": int(datetime.now(UTC).timestamp()),
        "email": "admin@example.com",
        "nickname": "Admin",
    }

    # Create JWT structure (header.payload.signature)
    header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    signature_b64 = base64.urlsafe_b64encode(b"fake-signature").decode().rstrip("=")

    return f"{header_b64}.{payload_b64}.{signature_b64}"


@pytest.fixture
def expired_jwt_token() -> str:
    """Generate an expired JWT token for testing."""
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),  # Expired
        "iat": int((datetime.now(UTC) - timedelta(hours=2)).timestamp()),
        "email": "admin@example.com",
        "nickname": "Admin",
    }

    header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    signature_b64 = base64.urlsafe_b64encode(b"fake-signature").decode().rstrip("=")

    return f"{header_b64}.{payload_b64}.{signature_b64}"


@pytest.fixture
def npm_auth_response(valid_jwt_token: str) -> dict:
    """NPM API authentication success response."""
    return {"token": valid_jwt_token, "expires": "2025-10-27T12:00:00.000Z"}


# ============================================================================
# Test AuthManager Initialization
# ============================================================================


class TestAuthManagerInitialization:
    """Test AuthManager initialization and configuration."""

    def test_init_with_valid_config(self, config_with_credentials: Config) -> None:
        """Test AuthManager initialization with valid configuration."""
        auth_manager = AuthManager(config_with_credentials)
        assert auth_manager.config == config_with_credentials
        assert auth_manager._token_cache == {}  # Empty cache on init

    def test_init_with_multiple_instances(self) -> None:
        """Test AuthManager initialization with multiple instances."""
        config = Config(
            instances=[
                InstanceConfig(
                    name="instance1",
                    host="npm1.example.com",
                    username="admin1",
                    password="pass1",
                ),
                InstanceConfig(
                    name="instance2",
                    host="npm2.example.com",
                    username="admin2",
                    password="pass2",
                ),
            ],
            settings=GlobalSettings(),
        )
        auth_manager = AuthManager(config)
        assert auth_manager.config == config
        assert len(auth_manager._token_cache) == 0

    def test_init_stores_config_reference(self, config_with_credentials: Config) -> None:
        """Test that AuthManager stores a reference to the config."""
        auth_manager = AuthManager(config_with_credentials)
        assert auth_manager.config is config_with_credentials


# ============================================================================
# Test JWT Token Parsing and Validation
# ============================================================================


class TestJWTTokenParsing:
    """Test JWT token parsing and validation."""

    def test_parse_valid_jwt_token(
        self, config_with_credentials: Config, valid_jwt_token: str
    ) -> None:
        """Test parsing a valid JWT token."""
        auth_manager = AuthManager(config_with_credentials)
        payload = auth_manager._parse_token(valid_jwt_token)

        assert "exp" in payload
        assert "iat" in payload
        assert "email" in payload
        assert payload["email"] == "admin@example.com"

    def test_parse_invalid_jwt_format(self, config_with_credentials: Config) -> None:
        """Test parsing an invalid JWT token format."""
        auth_manager = AuthManager(config_with_credentials)

        # Invalid: not three parts
        with pytest.raises(ValueError, match="Invalid JWT token format"):
            auth_manager._parse_token("invalid.token")

        # Invalid: empty token
        with pytest.raises(ValueError, match="Invalid JWT token format"):
            auth_manager._parse_token("")

    def test_parse_token_with_invalid_base64(self, config_with_credentials: Config) -> None:
        """Test parsing a token with invalid base64 encoding."""
        auth_manager = AuthManager(config_with_credentials)

        # Create token with invalid base64 in payload
        invalid_token = "header.!!!invalid-base64!!!.signature"

        with pytest.raises(ValueError, match="Invalid JWT token"):
            auth_manager._parse_token(invalid_token)

    def test_parse_token_with_invalid_json(self, config_with_credentials: Config) -> None:
        """Test parsing a token with invalid JSON in payload."""
        auth_manager = AuthManager(config_with_credentials)

        # Create token with invalid JSON
        header_b64 = base64.urlsafe_b64encode(b'{"alg":"HS256"}').decode().rstrip("=")
        payload_b64 = base64.urlsafe_b64encode(b"{invalid json}").decode().rstrip("=")
        signature_b64 = base64.urlsafe_b64encode(b"sig").decode().rstrip("=")

        invalid_token = f"{header_b64}.{payload_b64}.{signature_b64}"

        with pytest.raises(ValueError, match="Invalid JWT token"):
            auth_manager._parse_token(invalid_token)


# ============================================================================
# Test Token Expiration Detection
# ============================================================================


class TestTokenExpiration:
    """Test token expiration detection."""

    def test_is_token_expired_with_valid_token(
        self, config_with_credentials: Config, valid_jwt_token: str
    ) -> None:
        """Test that a valid (non-expired) token is not detected as expired."""
        auth_manager = AuthManager(config_with_credentials)
        assert not auth_manager.is_token_expired(valid_jwt_token)

    def test_is_token_expired_with_expired_token(
        self, config_with_credentials: Config, expired_jwt_token: str
    ) -> None:
        """Test that an expired token is correctly detected."""
        auth_manager = AuthManager(config_with_credentials)
        assert auth_manager.is_token_expired(expired_jwt_token)

    def test_is_token_expired_with_no_exp_claim(self, config_with_credentials: Config) -> None:
        """Test handling of token without expiration claim."""
        auth_manager = AuthManager(config_with_credentials)

        # Create token without 'exp' claim
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {"email": "admin@example.com"}  # No 'exp'

        header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
        payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        signature_b64 = base64.urlsafe_b64encode(b"sig").decode().rstrip("=")

        token_no_exp = f"{header_b64}.{payload_b64}.{signature_b64}"

        # Token without exp should be treated as expired or invalid
        with pytest.raises(ValueError, match="Token missing expiration claim"):
            auth_manager.is_token_expired(token_no_exp)

    def test_is_token_expiring_soon(
        self, config_with_credentials: Config
    ) -> None:
        """Test detection of tokens expiring soon (within 5 minutes)."""
        auth_manager = AuthManager(config_with_credentials)

        # Create token expiring in 2 minutes
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {
            "exp": int((datetime.now(UTC) + timedelta(minutes=2)).timestamp()),
            "email": "admin@example.com",
        }

        header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
        payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        signature_b64 = base64.urlsafe_b64encode(b"sig").decode().rstrip("=")

        expiring_soon_token = f"{header_b64}.{payload_b64}.{signature_b64}"

        # Should detect as expiring soon (within 5 minutes)
        assert auth_manager.is_token_expiring_soon(expiring_soon_token, buffer_minutes=5)


# ============================================================================
# Test NPM Authentication API Call
# ============================================================================


class TestNPMAuthentication:
    """Test NPM authentication API calls."""

    @pytest.mark.asyncio
    async def test_authenticate_with_username_password(
        self, config_with_credentials: Config, npm_auth_response: dict
    ) -> None:
        """Test authentication with username and password."""
        auth_manager = AuthManager(config_with_credentials)

        with patch("httpx.AsyncClient.post") as mock_post:
            # Create a proper mock response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None

            # Make post return the response
            mock_post.return_value = mock_response

            token = await auth_manager.authenticate("test-instance")

            assert token == npm_auth_response["token"]
            mock_post.assert_called_once()

            # Verify request body
            call_kwargs = mock_post.call_args.kwargs
            assert "json" in call_kwargs
            assert call_kwargs["json"]["identity"] == "admin@example.com"
            assert call_kwargs["json"]["secret"] == "secretpassword"

    @pytest.mark.asyncio
    async def test_authenticate_builds_correct_url(
        self, config_with_credentials: Config, npm_auth_response: dict
    ) -> None:
        """Test that authentication builds the correct API URL."""
        auth_manager = AuthManager(config_with_credentials)

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response

            await auth_manager.authenticate("test-instance")

            # Verify URL is correct
            call_args = mock_post.call_args
            expected_url = "https://npm.example.com:81/api/tokens"
            assert call_args[0][0] == expected_url or call_args.kwargs.get("url") == expected_url

    @pytest.mark.asyncio
    async def test_authenticate_with_http_not_https(
        self, npm_auth_response: dict
    ) -> None:
        """Test authentication with HTTP instead of HTTPS."""
        config = Config(
            instances=[
                InstanceConfig(
                    name="test-instance",
                    host="npm.example.com",
                    port=81,
                    use_https=False,  # HTTP
                    username="admin@example.com",
                    password="secretpassword",
                )
            ],
            settings=GlobalSettings(),
        )
        auth_manager = AuthManager(config)

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response

            await auth_manager.authenticate("test-instance")

            call_args = mock_post.call_args
            expected_url = "http://npm.example.com:81/api/tokens"
            assert call_args[0][0] == expected_url or call_args.kwargs.get("url") == expected_url

    @pytest.mark.asyncio
    async def test_authenticate_caches_token(
        self, config_with_credentials: Config, npm_auth_response: dict
    ) -> None:
        """Test that authentication caches the token in memory."""
        auth_manager = AuthManager(config_with_credentials)

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response

            token = await auth_manager.authenticate("test-instance")

            # Token should be cached
            assert "test-instance" in auth_manager._token_cache
            assert auth_manager._token_cache["test-instance"] == token

    @pytest.mark.asyncio
    async def test_authenticate_instance_not_found(
        self, config_with_credentials: Config
    ) -> None:
        """Test authentication with non-existent instance name."""
        auth_manager = AuthManager(config_with_credentials)

        with pytest.raises(ValueError, match="Instance 'nonexistent' not found"):
            await auth_manager.authenticate("nonexistent")


# ============================================================================
# Test Authentication Error Handling
# ============================================================================


class TestAuthenticationErrorHandling:
    """Test authentication error handling."""

    @pytest.mark.asyncio
    async def test_authenticate_http_401_invalid_credentials(
        self, config_with_credentials: Config
    ) -> None:
        """Test authentication failure with 401 (invalid credentials)."""
        auth_manager = AuthManager(config_with_credentials)

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 401
            mock_response.json.return_value = {"error": {"message": "Invalid credentials"}}
            # Make raise_for_status raise an HTTPStatusError
            mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
                "401 Unauthorized",
                request=MagicMock(),
                response=mock_response
            )
            mock_post.return_value = mock_response

            with pytest.raises(httpx.HTTPStatusError, match="401"):
                await auth_manager.authenticate("test-instance")

    @pytest.mark.asyncio
    async def test_authenticate_http_500_server_error(
        self, config_with_credentials: Config
    ) -> None:
        """Test authentication failure with 500 (server error)."""
        auth_manager = AuthManager(config_with_credentials)

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.text = "Internal Server Error"
            # Make raise_for_status raise an HTTPStatusError
            mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
                "500 Internal Server Error",
                request=MagicMock(),
                response=mock_response
            )
            mock_post.return_value = mock_response

            with pytest.raises(httpx.HTTPStatusError, match="500"):
                await auth_manager.authenticate("test-instance")

    @pytest.mark.asyncio
    async def test_authenticate_network_error(
        self, config_with_credentials: Config
    ) -> None:
        """Test authentication failure with network error."""
        auth_manager = AuthManager(config_with_credentials)

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_post.side_effect = httpx.ConnectError("Connection refused")

            with pytest.raises(httpx.ConnectError, match="Connection refused"):
                await auth_manager.authenticate("test-instance")

    @pytest.mark.asyncio
    async def test_authenticate_timeout_error(
        self, config_with_credentials: Config
    ) -> None:
        """Test authentication failure with timeout."""
        auth_manager = AuthManager(config_with_credentials)

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_post.side_effect = httpx.TimeoutException("Request timeout")

            with pytest.raises(httpx.TimeoutException, match="Request timeout"):
                await auth_manager.authenticate("test-instance")

    @pytest.mark.asyncio
    async def test_authenticate_invalid_response_format(
        self, config_with_credentials: Config
    ) -> None:
        """Test authentication with invalid response format."""
        auth_manager = AuthManager(config_with_credentials)

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"invalid": "response"}  # Missing 'token' key
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response

            with pytest.raises(KeyError, match="token"):
                await auth_manager.authenticate("test-instance")


# ============================================================================
# Test Credential Validation
# ============================================================================


class TestCredentialValidation:
    """Test credential validation."""

    @pytest.mark.asyncio
    async def test_authenticate_missing_credentials(
        self, config_no_auth: Config
    ) -> None:
        """Test authentication fails when credentials are missing."""
        auth_manager = AuthManager(config_no_auth)

        with pytest.raises(ValueError, match="No credentials configured"):
            await auth_manager.authenticate("test-instance")

    @pytest.mark.asyncio
    async def test_authenticate_with_api_token_skips_auth_call(
        self, config_with_token: Config
    ) -> None:
        """Test that pre-configured API token skips authentication call."""
        auth_manager = AuthManager(config_with_token)

        # Should not make HTTP request if token is pre-configured
        token = await auth_manager.get_valid_token("test-instance")
        assert token == "pre-generated-jwt-token"

    def test_has_credentials_with_username_password(
        self, instance_config_with_credentials: InstanceConfig
    ) -> None:
        """Test credential check with username/password."""
        config = Config(instances=[instance_config_with_credentials], settings=GlobalSettings())
        auth_manager = AuthManager(config)
        assert auth_manager._has_credentials(instance_config_with_credentials)

    def test_has_credentials_with_api_token(
        self, instance_config_with_token: InstanceConfig
    ) -> None:
        """Test credential check with API token."""
        config = Config(instances=[instance_config_with_token], settings=GlobalSettings())
        auth_manager = AuthManager(config)
        assert auth_manager._has_credentials(instance_config_with_token)

    def test_has_credentials_with_no_auth(
        self, instance_config_no_auth: InstanceConfig
    ) -> None:
        """Test credential check with no authentication."""
        config = Config(instances=[instance_config_no_auth], settings=GlobalSettings())
        auth_manager = AuthManager(config)
        assert not auth_manager._has_credentials(instance_config_no_auth)


# ============================================================================
# Test Token Caching and Retrieval
# ============================================================================


class TestTokenCaching:
    """Test token caching functionality."""

    @pytest.mark.asyncio
    async def test_get_valid_token_returns_cached_token(
        self, config_with_credentials: Config, valid_jwt_token: str
    ) -> None:
        """Test that get_valid_token returns cached token if valid."""
        auth_manager = AuthManager(config_with_credentials)

        # Manually cache a valid token
        auth_manager._token_cache["test-instance"] = valid_jwt_token

        # Should return cached token without making API call
        token = await auth_manager.get_valid_token("test-instance")
        assert token == valid_jwt_token

    @pytest.mark.asyncio
    async def test_get_valid_token_refreshes_expired_token(
        self, config_with_credentials: Config, expired_jwt_token: str, npm_auth_response: dict
    ) -> None:
        """Test that get_valid_token refreshes an expired cached token."""
        auth_manager = AuthManager(config_with_credentials)

        # Cache an expired token
        auth_manager._token_cache["test-instance"] = expired_jwt_token

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response

            # Should re-authenticate and get new token
            token = await auth_manager.get_valid_token("test-instance")
            assert token == npm_auth_response["token"]
            assert token != expired_jwt_token

    @pytest.mark.asyncio
    async def test_get_valid_token_authenticates_when_no_cache(
        self, config_with_credentials: Config, npm_auth_response: dict
    ) -> None:
        """Test that get_valid_token authenticates when no cached token exists."""
        auth_manager = AuthManager(config_with_credentials)

        with patch("httpx.AsyncClient.post") as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response

            # No cached token, should authenticate
            token = await auth_manager.get_valid_token("test-instance")
            assert token == npm_auth_response["token"]
            mock_post.assert_called_once()

# ============================================================================
# Disk Token Caching Tests
# ============================================================================


class TestDiskTokenCaching:
    """Test disk token caching integration with TokenCache."""

    @pytest.mark.asyncio
    async def test_auth_manager_with_token_cache_saves_to_disk(
        self, config_with_credentials: Config, tmp_path, valid_jwt_token: str
    ) -> None:
        """Test that AuthManager saves tokens to disk cache when TokenCache is provided."""
        from pathlib import Path
        from npm_mcp.auth.token_cache import TokenCache
        from npm_mcp.config.encryption import CredentialEncryptor

        # Create encryptor and token cache
        temp_encryptor = CredentialEncryptor()
        encryptor = CredentialEncryptor(key=temp_encryptor.generate_key())
        cache_dir = tmp_path / "tokens"
        token_cache = TokenCache(cache_dir=cache_dir, encryptor=encryptor)

        # Create AuthManager with token cache
        auth_manager = AuthManager(config_with_credentials, token_cache=token_cache)

        npm_auth_response = {"token": valid_jwt_token}

        with patch("httpx.AsyncClient") as MockAsyncClient:
            mock_client = MockAsyncClient.return_value.__aenter__.return_value
            mock_response = MagicMock()
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_client.post.return_value = mock_response

            # Authenticate
            token = await auth_manager.authenticate("test-instance")

            # Verify token is saved to disk
            cache_file = cache_dir / "test-instance.token"
            assert cache_file.exists()

            # Verify we can load it back
            loaded_token = token_cache.load_token("test-instance")
            assert loaded_token == token

    @pytest.mark.asyncio
    async def test_auth_manager_loads_from_disk_cache(
        self, config_with_credentials: Config, tmp_path, valid_jwt_token: str
    ) -> None:
        """Test that AuthManager loads tokens from disk cache on startup."""
        from pathlib import Path
        from npm_mcp.auth.token_cache import TokenCache
        from npm_mcp.config.encryption import CredentialEncryptor

        # Create encryptor and token cache
        temp_encryptor = CredentialEncryptor()
        encryptor = CredentialEncryptor(key=temp_encryptor.generate_key())
        cache_dir = tmp_path / "tokens"
        token_cache = TokenCache(cache_dir=cache_dir, encryptor=encryptor)

        # Pre-save a token to disk
        token_cache.save_token("test-instance", valid_jwt_token)

        # Create new AuthManager (simulating restart)
        auth_manager = AuthManager(config_with_credentials, token_cache=token_cache)

        with patch("httpx.AsyncClient") as MockAsyncClient:
            # Should NOT make API call - token loaded from disk
            token = await auth_manager.get_valid_token("test-instance")

            assert token == valid_jwt_token
            # Verify no HTTP call was made
            MockAsyncClient.assert_not_called()

    @pytest.mark.asyncio
    async def test_auth_manager_disk_cache_expired_token_refreshes(
        self, config_with_credentials: Config, tmp_path, expired_jwt_token: str, valid_jwt_token: str
    ) -> None:
        """Test that expired tokens in disk cache trigger re-authentication."""
        from pathlib import Path
        from npm_mcp.auth.token_cache import TokenCache
        from npm_mcp.config.encryption import CredentialEncryptor

        # Create encryptor and token cache
        temp_encryptor = CredentialEncryptor()
        encryptor = CredentialEncryptor(key=temp_encryptor.generate_key())
        cache_dir = tmp_path / "tokens"
        token_cache = TokenCache(cache_dir=cache_dir, encryptor=encryptor)

        # Pre-save an EXPIRED token to disk
        token_cache.save_token("test-instance", expired_jwt_token)

        # Create AuthManager
        auth_manager = AuthManager(config_with_credentials, token_cache=token_cache)

        npm_auth_response = {"token": valid_jwt_token}

        with patch("httpx.AsyncClient") as MockAsyncClient:
            mock_client = MockAsyncClient.return_value.__aenter__.return_value
            mock_response = MagicMock()
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_client.post.return_value = mock_response

            # Should authenticate because cached token is expired
            token = await auth_manager.get_valid_token("test-instance")

            assert token == valid_jwt_token
            # Verify HTTP call was made
            mock_client.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_auth_manager_without_token_cache_works(
        self, config_with_credentials: Config, valid_jwt_token: str
    ) -> None:
        """Test that AuthManager works without TokenCache (memory-only caching)."""
        # Create AuthManager WITHOUT token cache
        auth_manager = AuthManager(config_with_credentials)

        npm_auth_response = {"token": valid_jwt_token}

        with patch("httpx.AsyncClient") as MockAsyncClient:
            mock_client = MockAsyncClient.return_value.__aenter__.return_value
            mock_response = MagicMock()
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_client.post.return_value = mock_response

            # Authenticate
            token = await auth_manager.authenticate("test-instance")
            assert token == valid_jwt_token

            # Token should be in memory cache
            cached_token = await auth_manager.get_valid_token("test-instance")
            assert cached_token == valid_jwt_token

            # Only one API call should have been made
            assert mock_client.post.call_count == 1


# ============================================================================
# Proactive Token Refresh Tests
# ============================================================================


class TestProactiveTokenRefresh:
    """Test proactive token refresh logic."""

    @pytest.mark.asyncio
    async def test_refresh_token_when_expiring_soon(
        self, config_with_credentials: Config, valid_jwt_token: str
    ) -> None:
        """Test that tokens are refreshed proactively when expiring soon."""
        # Create a token that expires in 4 minutes (within 5 min buffer)
        exp_timestamp = int((datetime.now(UTC) + timedelta(minutes=4)).timestamp())
        payload = {"exp": exp_timestamp, "email": "admin@example.com"}
        payload_json = json.dumps(payload)
        payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()
        expiring_soon_token = f"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.{payload_b64}.signature"

        auth_manager = AuthManager(config_with_credentials)
        # Put expiring-soon token in cache
        auth_manager._token_cache["test-instance"] = expiring_soon_token

        npm_auth_response = {"token": valid_jwt_token}

        with patch("httpx.AsyncClient") as MockAsyncClient:
            mock_client = MockAsyncClient.return_value.__aenter__.return_value
            mock_response = MagicMock()
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_client.post.return_value = mock_response

            # Request token - should trigger refresh because it's expiring soon
            token = await auth_manager.get_valid_token_with_refresh("test-instance")

            assert token == valid_jwt_token
            # Verify new authentication was made
            mock_client.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_refresh_when_token_not_expiring_soon(
        self, config_with_credentials: Config
    ) -> None:
        """Test that tokens are NOT refreshed if not expiring soon."""
        # Create a token that expires in 2 hours (well beyond 5 min buffer)
        exp_timestamp = int((datetime.now(UTC) + timedelta(hours=2)).timestamp())
        payload = {"exp": exp_timestamp, "email": "admin@example.com"}
        payload_json = json.dumps(payload)
        payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()
        fresh_token = f"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.{payload_b64}.signature"

        auth_manager = AuthManager(config_with_credentials)
        # Put fresh token in cache
        auth_manager._token_cache["test-instance"] = fresh_token

        with patch("httpx.AsyncClient") as MockAsyncClient:
            # Request token - should NOT trigger refresh
            token = await auth_manager.get_valid_token_with_refresh("test-instance")

            assert token == fresh_token
            # Verify no HTTP call was made
            MockAsyncClient.assert_not_called()

    @pytest.mark.asyncio
    async def test_refresh_custom_buffer(
        self, config_with_credentials: Config, valid_jwt_token: str
    ) -> None:
        """Test proactive refresh with custom buffer time."""
        # Create a token that expires in 15 minutes
        exp_timestamp = int((datetime.now(UTC) + timedelta(minutes=15)).timestamp())
        payload = {"exp": exp_timestamp, "email": "admin@example.com"}
        payload_json = json.dumps(payload)
        payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()
        token_15min = f"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.{payload_b64}.signature"

        auth_manager = AuthManager(config_with_credentials)
        auth_manager._token_cache["test-instance"] = token_15min

        npm_auth_response = {"token": valid_jwt_token}

        with patch("httpx.AsyncClient") as MockAsyncClient:
            mock_client = MockAsyncClient.return_value.__aenter__.return_value
            mock_response = MagicMock()
            mock_response.json.return_value = npm_auth_response
            mock_response.raise_for_status.return_value = None
            mock_client.post.return_value = mock_response

            # With 20 minute buffer, should trigger refresh
            token = await auth_manager.get_valid_token_with_refresh(
                "test-instance", buffer_minutes=20
            )

            assert token == valid_jwt_token
            mock_client.post.assert_called_once()


# ============================================================================
# Multi-Instance Integration Tests
# ============================================================================


class TestMultiInstanceIntegration:
    """Test multi-instance token management with disk caching."""

    @pytest.mark.asyncio
    async def test_multiple_instances_with_disk_cache(
        self, tmp_path, valid_jwt_token: str
    ) -> None:
        """Test managing tokens for multiple instances with disk cache."""
        from pathlib import Path
        from npm_mcp.auth.token_cache import TokenCache
        from npm_mcp.config.encryption import CredentialEncryptor

        # Create config with multiple instances
        instances = [
            InstanceConfig(
                name="production",
                host="prod.example.com",
                port=81,
                username="admin",
                password="prod_pass",
                default=True,
            ),
            InstanceConfig(
                name="staging",
                host="staging.example.com",
                port=81,
                username="admin",
                password="staging_pass",
            ),
            InstanceConfig(
                name="development",
                host="dev.example.com",
                port=81,
                username="admin",
                password="dev_pass",
            ),
        ]
        config = Config(instances=instances, settings=GlobalSettings())

        # Create token cache
        temp_encryptor = CredentialEncryptor()
        encryptor = CredentialEncryptor(key=temp_encryptor.generate_key())
        cache_dir = tmp_path / "tokens"
        token_cache = TokenCache(cache_dir=cache_dir, encryptor=encryptor)

        # Create AuthManager
        auth_manager = AuthManager(config, token_cache=token_cache)

        # Create unique tokens for each instance
        tokens = {}
        for instance_name in ["production", "staging", "development"]:
            exp_timestamp = int((datetime.now(UTC) + timedelta(hours=1)).timestamp())
            payload = {"exp": exp_timestamp, "email": f"{instance_name}@example.com"}
            payload_json = json.dumps(payload)
            payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()
            tokens[instance_name] = (
                f"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.{payload_b64}.{instance_name}_sig"
            )

        with patch("httpx.AsyncClient") as MockAsyncClient:
            mock_client = MockAsyncClient.return_value.__aenter__.return_value

            # Authenticate each instance
            for instance_name, token in tokens.items():
                mock_response = MagicMock()
                mock_response.json.return_value = {"token": token}
                mock_response.raise_for_status.return_value = None
                mock_client.post.return_value = mock_response

                result = await auth_manager.authenticate(instance_name)
                assert result == token

        # Verify all tokens are saved to disk
        for instance_name in ["production", "staging", "development"]:
            cache_file = cache_dir / f"{instance_name}.token"
            assert cache_file.exists()

        # Verify we can load each token independently
        for instance_name, expected_token in tokens.items():
            loaded_token = token_cache.load_token(instance_name)
            assert loaded_token == expected_token

    @pytest.mark.asyncio
    async def test_concurrent_instance_authentication(
        self, tmp_path, valid_jwt_token: str
    ) -> None:
        """Test concurrent authentication for multiple instances."""
        import asyncio
        from pathlib import Path
        from npm_mcp.auth.token_cache import TokenCache
        from npm_mcp.config.encryption import CredentialEncryptor

        # Create config with multiple instances
        instances = [
            InstanceConfig(
                name=f"instance_{i}",
                host=f"host{i}.example.com",
                port=81,
                username="admin",
                password="password",
            )
            for i in range(5)
        ]
        config = Config(instances=instances, settings=GlobalSettings())

        # Create token cache
        temp_encryptor = CredentialEncryptor()
        encryptor = CredentialEncryptor(key=temp_encryptor.generate_key())
        cache_dir = tmp_path / "tokens"
        token_cache = TokenCache(cache_dir=cache_dir, encryptor=encryptor)

        # Create AuthManager
        auth_manager = AuthManager(config, token_cache=token_cache)

        with patch("httpx.AsyncClient") as MockAsyncClient:
            mock_client = MockAsyncClient.return_value.__aenter__.return_value
            mock_response = MagicMock()
            mock_response.json.return_value = {"token": valid_jwt_token}
            mock_response.raise_for_status.return_value = None
            mock_client.post.return_value = mock_response

            # Authenticate all instances concurrently
            tasks = [
                auth_manager.authenticate(f"instance_{i}")
                for i in range(5)
            ]
            results = await asyncio.gather(*tasks)

            # All should succeed
            assert len(results) == 5
            assert all(token == valid_jwt_token for token in results)

        # Verify all tokens are cached to disk
        for i in range(5):
            cache_file = cache_dir / f"instance_{i}.token"
            assert cache_file.exists()
