"""
Unit tests for Settings Pydantic model.

Tests cover:
- Model validation and field types
- Email configuration validation
- Default settings
- Serialization/deserialization
- Edge cases
"""

import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from npm_mcp.models.settings import Settings


class TestSettingsValidation:
    """Test Settings model validation."""

    def test_create_settings_with_minimal_fields(self):
        """Test creating Settings with minimal fields (all optional)."""
        settings = Settings()

        # Should create with all defaults
        assert settings.id is None
        assert settings.default_letsencrypt_email is None

    def test_create_settings_with_all_fields(self):
        """Test creating Settings with all fields."""
        settings = Settings(
            id=1,
            created_on=datetime.now(timezone.utc),
            modified_on=datetime.now(timezone.utc),
            default_letsencrypt_email="admin@example.com",
            default_letsencrypt_key_size=4096,
            default_http2_support=True,
            default_hsts_enabled=True,
            default_block_exploits=True,
            disable_ipv6=False,
            meta={"custom": "setting"},
        )

        assert settings.id == 1
        assert settings.default_letsencrypt_email == "admin@example.com"
        assert settings.default_letsencrypt_key_size == 4096
        assert settings.default_http2_support is True


class TestSettingsOptionalFields:
    """Test Settings optional fields and defaults."""

    def test_id_defaults_to_none(self):
        """Test that id defaults to None."""
        settings = Settings()
        assert settings.id is None

    def test_default_letsencrypt_email_defaults_to_none(self):
        """Test that default_letsencrypt_email defaults to None."""
        settings = Settings()
        assert settings.default_letsencrypt_email is None

    def test_default_letsencrypt_key_size_defaults_to_4096(self):
        """Test that default_letsencrypt_key_size defaults to 4096."""
        settings = Settings()
        assert settings.default_letsencrypt_key_size == 4096

    def test_default_http2_support_defaults_to_true(self):
        """Test that default_http2_support defaults to True."""
        settings = Settings()
        assert settings.default_http2_support is True

    def test_default_hsts_enabled_defaults_to_false(self):
        """Test that default_hsts_enabled defaults to False."""
        settings = Settings()
        assert settings.default_hsts_enabled is False

    def test_default_block_exploits_defaults_to_true(self):
        """Test that default_block_exploits defaults to True."""
        settings = Settings()
        assert settings.default_block_exploits is True

    def test_disable_ipv6_defaults_to_false(self):
        """Test that disable_ipv6 defaults to False."""
        settings = Settings()
        assert settings.disable_ipv6 is False

    def test_meta_defaults_to_empty_dict(self):
        """Test that meta defaults to empty dict."""
        settings = Settings()
        assert settings.meta == {}


class TestSettingsValidationRules:
    """Test Settings validation rules."""

    def test_letsencrypt_key_size_validation_2048(self):
        """Test that 2048 is a valid Let's Encrypt key size."""
        settings = Settings(default_letsencrypt_key_size=2048)
        assert settings.default_letsencrypt_key_size == 2048

    def test_letsencrypt_key_size_validation_4096(self):
        """Test that 4096 is a valid Let's Encrypt key size."""
        settings = Settings(default_letsencrypt_key_size=4096)
        assert settings.default_letsencrypt_key_size == 4096

    def test_letsencrypt_key_size_validation_invalid(self):
        """Test that invalid key sizes are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            Settings(default_letsencrypt_key_size=1024)

        assert "default_letsencrypt_key_size" in str(exc_info.value)


class TestSettingsSerialization:
    """Test Settings serialization."""

    def test_model_dump_includes_all_fields(self):
        """Test that model_dump() includes all fields."""
        settings = Settings(
            default_letsencrypt_email="admin@example.com",
        )

        data = settings.model_dump()

        assert "default_letsencrypt_email" in data
        assert "default_http2_support" in data
        assert data["default_letsencrypt_email"] == "admin@example.com"

    def test_model_dump_json_serializable(self):
        """Test that model can be serialized to JSON."""
        settings = Settings(
            default_letsencrypt_email="admin@example.com",
            default_http2_support=True,
        )

        json_str = settings.model_dump_json()
        data = json.loads(json_str)

        assert data["default_letsencrypt_email"] == "admin@example.com"
        assert data["default_http2_support"] is True

    def test_model_validate_from_dict(self):
        """Test creating Settings from dict (API response)."""
        api_response = {
            "id": 1,
            "default_letsencrypt_email": "admin@example.com",
            "default_http2_support": True,
            "default_block_exploits": True,
        }

        settings = Settings.model_validate(api_response)

        assert settings.id == 1
        assert settings.default_letsencrypt_email == "admin@example.com"

    def test_model_validate_from_json_string(self):
        """Test creating Settings from JSON string."""
        json_str = json.dumps({
            "default_letsencrypt_email": "admin@example.com",
        })

        settings = Settings.model_validate_json(json_str)

        assert settings.default_letsencrypt_email == "admin@example.com"


class TestSettingsBusinessLogic:
    """Test Settings business logic."""

    def test_production_settings(self):
        """Test production-grade settings configuration."""
        settings = Settings(
            default_letsencrypt_email="admin@production.com",
            default_letsencrypt_key_size=4096,
            default_http2_support=True,
            default_hsts_enabled=True,
            default_block_exploits=True,
            disable_ipv6=False,
        )

        assert settings.default_letsencrypt_key_size == 4096
        assert settings.default_http2_support is True
        assert settings.default_hsts_enabled is True
        assert settings.default_block_exploits is True

    def test_development_settings(self):
        """Test development settings configuration."""
        settings = Settings(
            default_letsencrypt_email="dev@example.com",
            default_http2_support=False,
            default_hsts_enabled=False,
            default_block_exploits=False,
        )

        assert settings.default_http2_support is False
        assert settings.default_hsts_enabled is False
        assert settings.default_block_exploits is False

    def test_update_default_email(self):
        """Test updating default Let's Encrypt email."""
        settings = Settings()
        assert settings.default_letsencrypt_email is None

        # Simulate update
        settings.default_letsencrypt_email = "new-admin@example.com"
        assert settings.default_letsencrypt_email == "new-admin@example.com"

    def test_timestamps_can_be_set(self):
        """Test that created_on and modified_on can be set."""
        now = datetime.now(timezone.utc)
        settings = Settings(
            created_on=now,
            modified_on=now,
        )

        assert settings.created_on == now
        assert settings.modified_on == now

    def test_meta_custom_settings(self):
        """Test custom settings in meta field."""
        settings = Settings(
            meta={
                "company": "Example Corp",
                "environment": "production",
                "backup_enabled": True,
            }
        )

        assert settings.meta["company"] == "Example Corp"
        assert settings.meta["environment"] == "production"
        assert settings.meta["backup_enabled"] is True
