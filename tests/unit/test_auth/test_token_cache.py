"""Tests for token cache with encrypted disk storage.

This module tests the TokenCache class which provides:
- Encrypted token storage to disk
- Per-instance token files
- Automatic cache directory creation
- Token expiration validation on load
- Thread-safe operations
"""

import base64
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from npm_mcp.auth.token_cache import TokenCache
from npm_mcp.config.encryption import CredentialEncryptor


@pytest.fixture
def temp_cache_dir(tmp_path: Path) -> Path:
    """Create a temporary directory for token caching."""
    return tmp_path / "token_cache"


@pytest.fixture
def encryption_key() -> bytes:
    """Generate an encryption key for testing."""
    return CredentialEncryptor().generate_key()


@pytest.fixture
def encryptor(encryption_key: bytes) -> CredentialEncryptor:
    """Create a CredentialEncryptor for testing."""
    return CredentialEncryptor(key=encryption_key)


@pytest.fixture
def token_cache(temp_cache_dir: Path, encryptor: CredentialEncryptor) -> TokenCache:
    """Create a TokenCache instance for testing."""
    return TokenCache(cache_dir=temp_cache_dir, encryptor=encryptor)


@pytest.fixture
def valid_token() -> str:
    """Create a valid JWT token (expires in 1 hour)."""
    # Create token that expires in 1 hour
    exp_timestamp = int((datetime.now(UTC) + timedelta(hours=1)).timestamp())
    payload = {"exp": exp_timestamp, "email": "test@example.com"}
    payload_json = json.dumps(payload)
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()

    # Simple mock JWT (header.payload.signature)
    return f"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.{payload_b64}.signature"


@pytest.fixture
def expired_token() -> str:
    """Create an expired JWT token (expired 1 hour ago)."""
    # Create token that expired 1 hour ago
    exp_timestamp = int((datetime.now(UTC) - timedelta(hours=1)).timestamp())
    payload = {"exp": exp_timestamp, "email": "test@example.com"}
    payload_json = json.dumps(payload)
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()

    # Simple mock JWT (header.payload.signature)
    return f"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.{payload_b64}.signature"


class TestTokenCacheInitialization:
    """Test TokenCache initialization."""

    def test_init_with_cache_dir_and_encryptor(
        self, temp_cache_dir: Path, encryptor: CredentialEncryptor
    ) -> None:
        """Test initialization with cache directory and encryptor."""
        cache = TokenCache(cache_dir=temp_cache_dir, encryptor=encryptor)

        assert cache.cache_dir == temp_cache_dir
        assert cache.encryptor is encryptor

    def test_init_creates_cache_dir_if_not_exists(
        self, tmp_path: Path, encryptor: CredentialEncryptor
    ) -> None:
        """Test that cache directory is created if it doesn't exist."""
        cache_dir = tmp_path / "new_cache_dir"
        assert not cache_dir.exists()

        cache = TokenCache(cache_dir=cache_dir, encryptor=encryptor)
        cache.save_token("test_instance", "test_token")

        # Cache dir should be created when saving
        assert cache_dir.exists()

    def test_init_with_existing_cache_dir(
        self, temp_cache_dir: Path, encryptor: CredentialEncryptor
    ) -> None:
        """Test initialization with existing cache directory."""
        temp_cache_dir.mkdir(parents=True, exist_ok=True)

        cache = TokenCache(cache_dir=temp_cache_dir, encryptor=encryptor)

        assert cache.cache_dir == temp_cache_dir
        assert cache.cache_dir.exists()


class TestTokenCacheSave:
    """Test saving tokens to disk."""

    def test_save_token_creates_cache_file(
        self, token_cache: TokenCache, valid_token: str, temp_cache_dir: Path
    ) -> None:
        """Test that save_token creates a cache file."""
        instance_name = "production"

        token_cache.save_token(instance_name, valid_token)

        cache_file = temp_cache_dir / f"{instance_name}.token"
        assert cache_file.exists()

    def test_save_token_encrypts_content(
        self, token_cache: TokenCache, valid_token: str, temp_cache_dir: Path
    ) -> None:
        """Test that saved token is encrypted."""
        instance_name = "production"

        token_cache.save_token(instance_name, valid_token)

        cache_file = temp_cache_dir / f"{instance_name}.token"
        encrypted_content = cache_file.read_text()

        # Encrypted content should not match the original token
        assert encrypted_content != valid_token
        # Encrypted content should be longer due to encryption overhead
        assert len(encrypted_content) > len(valid_token)

    def test_save_token_overwrites_existing_cache(
        self, token_cache: TokenCache, valid_token: str
    ) -> None:
        """Test that saving a new token overwrites existing cache."""
        instance_name = "production"
        old_token = "old.token.value"

        # Save old token
        token_cache.save_token(instance_name, old_token)

        # Save new token
        token_cache.save_token(instance_name, valid_token)

        # Load and verify it's the new token
        loaded_token = token_cache.load_token(instance_name)
        assert loaded_token == valid_token

    def test_save_token_for_multiple_instances(
        self, token_cache: TokenCache, valid_token: str, temp_cache_dir: Path
    ) -> None:
        """Test saving tokens for multiple instances."""
        instances = ["production", "staging", "development"]

        for instance in instances:
            token_cache.save_token(instance, f"{instance}_{valid_token}")

        # Verify all cache files exist
        for instance in instances:
            cache_file = temp_cache_dir / f"{instance}.token"
            assert cache_file.exists()

    def test_save_token_with_special_characters_in_name(
        self, token_cache: TokenCache, valid_token: str, temp_cache_dir: Path
    ) -> None:
        """Test saving token with special characters in instance name."""
        # Using safe special characters (hyphens, underscores)
        instance_name = "my-prod_instance_01"

        token_cache.save_token(instance_name, valid_token)

        cache_file = temp_cache_dir / f"{instance_name}.token"
        assert cache_file.exists()


class TestTokenCacheLoad:
    """Test loading tokens from disk."""

    def test_load_token_returns_decrypted_token(
        self, token_cache: TokenCache, valid_token: str
    ) -> None:
        """Test that load_token returns the decrypted token."""
        instance_name = "production"

        # Save token
        token_cache.save_token(instance_name, valid_token)

        # Load token
        loaded_token = token_cache.load_token(instance_name)

        assert loaded_token == valid_token

    def test_load_token_returns_none_if_file_not_exists(
        self, token_cache: TokenCache
    ) -> None:
        """Test that load_token returns None if cache file doesn't exist."""
        instance_name = "nonexistent"

        loaded_token = token_cache.load_token(instance_name)

        assert loaded_token is None

    def test_load_token_validates_expiration(
        self, token_cache: TokenCache, expired_token: str
    ) -> None:
        """Test that load_token returns None for expired tokens."""
        instance_name = "production"

        # Save expired token
        token_cache.save_token(instance_name, expired_token)

        # Load token - should return None because it's expired
        loaded_token = token_cache.load_token(instance_name)

        assert loaded_token is None

    def test_load_token_returns_valid_non_expired_token(
        self, token_cache: TokenCache, valid_token: str
    ) -> None:
        """Test that load_token returns valid non-expired tokens."""
        instance_name = "production"

        # Save valid token
        token_cache.save_token(instance_name, valid_token)

        # Load token - should return the token
        loaded_token = token_cache.load_token(instance_name)

        assert loaded_token == valid_token

    def test_load_token_handles_corrupted_cache_file(
        self, token_cache: TokenCache, temp_cache_dir: Path
    ) -> None:
        """Test that load_token handles corrupted cache files gracefully."""
        instance_name = "production"
        cache_file = temp_cache_dir / f"{instance_name}.token"

        # Create cache directory and write corrupted content
        temp_cache_dir.mkdir(parents=True, exist_ok=True)
        cache_file.write_text("corrupted_invalid_encrypted_data")

        # Load token - should return None for corrupted file
        loaded_token = token_cache.load_token(instance_name)

        assert loaded_token is None

    def test_load_token_handles_invalid_jwt_format(
        self, token_cache: TokenCache
    ) -> None:
        """Test that load_token handles invalid JWT format gracefully."""
        instance_name = "production"
        invalid_token = "not.a.valid.jwt.token.format"

        # Save invalid token
        token_cache.save_token(instance_name, invalid_token)

        # Load token - should return None for invalid JWT
        loaded_token = token_cache.load_token(instance_name)

        assert loaded_token is None


class TestTokenCacheDelete:
    """Test deleting cached tokens."""

    def test_delete_token_removes_cache_file(
        self, token_cache: TokenCache, valid_token: str, temp_cache_dir: Path
    ) -> None:
        """Test that delete_token removes the cache file."""
        instance_name = "production"

        # Save token
        token_cache.save_token(instance_name, valid_token)
        cache_file = temp_cache_dir / f"{instance_name}.token"
        assert cache_file.exists()

        # Delete token
        token_cache.delete_token(instance_name)

        # Verify cache file is deleted
        assert not cache_file.exists()

    def test_delete_token_handles_nonexistent_cache(
        self, token_cache: TokenCache
    ) -> None:
        """Test that delete_token handles nonexistent cache gracefully."""
        instance_name = "nonexistent"

        # Should not raise an exception
        token_cache.delete_token(instance_name)

    def test_delete_token_only_deletes_specific_instance(
        self, token_cache: TokenCache, valid_token: str, temp_cache_dir: Path
    ) -> None:
        """Test that delete_token only deletes the specified instance."""
        instances = ["production", "staging", "development"]

        # Save tokens for all instances
        for instance in instances:
            token_cache.save_token(instance, valid_token)

        # Delete only production
        token_cache.delete_token("production")

        # Verify production is deleted
        assert not (temp_cache_dir / "production.token").exists()

        # Verify others still exist
        assert (temp_cache_dir / "staging.token").exists()
        assert (temp_cache_dir / "development.token").exists()


class TestTokenCacheClear:
    """Test clearing all cached tokens."""

    def test_clear_all_removes_all_cache_files(
        self, token_cache: TokenCache, valid_token: str, temp_cache_dir: Path
    ) -> None:
        """Test that clear_all removes all cache files."""
        instances = ["production", "staging", "development"]

        # Save tokens for all instances
        for instance in instances:
            token_cache.save_token(instance, valid_token)

        # Verify all files exist
        for instance in instances:
            assert (temp_cache_dir / f"{instance}.token").exists()

        # Clear all
        token_cache.clear_all()

        # Verify all files are deleted
        for instance in instances:
            assert not (temp_cache_dir / f"{instance}.token").exists()

    def test_clear_all_handles_empty_cache_dir(
        self, token_cache: TokenCache
    ) -> None:
        """Test that clear_all handles empty cache directory gracefully."""
        # Should not raise an exception
        token_cache.clear_all()

    def test_clear_all_only_deletes_token_files(
        self, token_cache: TokenCache, valid_token: str, temp_cache_dir: Path
    ) -> None:
        """Test that clear_all only deletes .token files."""
        # Create cache directory
        temp_cache_dir.mkdir(parents=True, exist_ok=True)

        # Save some tokens
        token_cache.save_token("production", valid_token)

        # Create a non-token file
        other_file = temp_cache_dir / "README.txt"
        other_file.write_text("This is not a token file")

        # Clear all
        token_cache.clear_all()

        # Verify token files are deleted
        assert not (temp_cache_dir / "production.token").exists()

        # Verify non-token file still exists
        assert other_file.exists()


class TestTokenCacheIntegration:
    """Integration tests for TokenCache."""

    def test_full_cache_lifecycle(
        self, token_cache: TokenCache, valid_token: str
    ) -> None:
        """Test complete cache lifecycle: save, load, delete."""
        instance_name = "production"

        # Save token
        token_cache.save_token(instance_name, valid_token)

        # Load token
        loaded_token = token_cache.load_token(instance_name)
        assert loaded_token == valid_token

        # Delete token
        token_cache.delete_token(instance_name)

        # Load should return None after deletion
        loaded_token = token_cache.load_token(instance_name)
        assert loaded_token is None

    def test_multiple_instances_isolation(
        self, token_cache: TokenCache
    ) -> None:
        """Test that tokens for different instances are isolated."""
        # Create unique valid tokens for each instance
        instances = {}
        for instance_name in ["production", "staging", "development"]:
            exp_timestamp = int((datetime.now(UTC) + timedelta(hours=1)).timestamp())
            payload = {"exp": exp_timestamp, "email": f"{instance_name}@example.com"}
            payload_json = json.dumps(payload)
            payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()
            token = f"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.{payload_b64}.{instance_name}_sig"
            instances[instance_name] = token

        # Save tokens for all instances
        for instance, token in instances.items():
            token_cache.save_token(instance, token)

        # Load and verify each instance has correct token
        for instance, expected_token in instances.items():
            loaded_token = token_cache.load_token(instance)
            assert loaded_token == expected_token

    def test_cache_persistence_across_instances(
        self, temp_cache_dir: Path, encryptor: CredentialEncryptor, valid_token: str
    ) -> None:
        """Test that cached tokens persist across TokenCache instances."""
        instance_name = "production"

        # Create first cache instance and save token
        cache1 = TokenCache(cache_dir=temp_cache_dir, encryptor=encryptor)
        cache1.save_token(instance_name, valid_token)

        # Create second cache instance and load token
        cache2 = TokenCache(cache_dir=temp_cache_dir, encryptor=encryptor)
        loaded_token = cache2.load_token(instance_name)

        assert loaded_token == valid_token
