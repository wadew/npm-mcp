"""Tests for configuration Pydantic models.

This module tests the configuration models following TDD methodology:
- InstanceConfig: Single NPM instance configuration
- GlobalSettings: Global MCP server settings
- Config: Complete configuration combining instances and settings
"""

from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from npm_mcp.config.models import Config, GlobalSettings, InstanceConfig


class TestInstanceConfig:
    """Tests for InstanceConfig Pydantic model."""

    def test_minimal_valid_config(self) -> None:
        """Test creating instance config with only required fields."""
        config = InstanceConfig(
            name="test-instance",
            host="192.168.1.100",
        )

        assert config.name == "test-instance"
        assert config.host == "192.168.1.100"
        assert config.port == 81  # Default value
        assert config.use_https is False  # Default value
        assert config.username is None
        assert config.password is None
        assert config.api_token is None
        assert config.default is False  # Default value

    def test_full_valid_config_with_credentials(self) -> None:
        """Test creating instance config with all fields and username/password."""
        config = InstanceConfig(
            name="production",
            host="npm.example.com",
            port=8443,
            use_https=True,
            username="admin@example.com",
            password="secretpassword",
            default=True,
        )

        assert config.name == "production"
        assert config.host == "npm.example.com"
        assert config.port == 8443
        assert config.use_https is True
        assert config.username == "admin@example.com"
        assert config.password == "secretpassword"
        assert config.api_token is None
        assert config.default is True

    def test_full_valid_config_with_api_token(self) -> None:
        """Test creating instance config with API token instead of username/password."""
        config = InstanceConfig(
            name="staging",
            host="npm-staging.example.com",
            port=81,
            use_https=True,
            api_token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            default=False,
        )

        assert config.name == "staging"
        assert config.api_token == "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
        assert config.username is None
        assert config.password is None

    def test_missing_required_name_field(self) -> None:
        """Test that ValidationError is raised when name is missing."""
        with pytest.raises(ValidationError) as exc_info:
            InstanceConfig(host="192.168.1.100")

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("name",) for error in errors)
        # Pydantic uses "Field required" in v2
        assert any("required" in error["msg"].lower() for error in errors)

    def test_missing_required_host_field(self) -> None:
        """Test that ValidationError is raised when host is missing."""
        with pytest.raises(ValidationError) as exc_info:
            InstanceConfig(name="test")

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("host",) for error in errors)
        # Pydantic uses "Field required" in v2
        assert any("required" in error["msg"].lower() for error in errors)

    def test_invalid_port_too_low(self) -> None:
        """Test that ValidationError is raised for port < 1."""
        with pytest.raises(ValidationError) as exc_info:
            InstanceConfig(
                name="test",
                host="192.168.1.100",
                port=0,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("port",) for error in errors)

    def test_invalid_port_too_high(self) -> None:
        """Test that ValidationError is raised for port > 65535."""
        with pytest.raises(ValidationError) as exc_info:
            InstanceConfig(
                name="test",
                host="192.168.1.100",
                port=65536,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("port",) for error in errors)

    def test_valid_port_boundary_values(self) -> None:
        """Test that boundary port values (1 and 65535) are valid."""
        config_min = InstanceConfig(name="test1", host="host1", port=1)
        assert config_min.port == 1

        config_max = InstanceConfig(name="test2", host="host2", port=65535)
        assert config_max.port == 65535

    def test_invalid_field_types(self) -> None:
        """Test that ValidationError is raised for invalid field types."""
        # Invalid name type (not a string)
        with pytest.raises(ValidationError):
            InstanceConfig(name=123, host="host")  # type: ignore

        # Invalid port type (not an int)
        with pytest.raises(ValidationError):
            InstanceConfig(name="test", host="host", port="eighty-one")  # type: ignore

        # Pydantic v2 has strict type coercion for bools, but strings like "yes" may pass
        # Test with a definitely invalid type like a dict
        with pytest.raises(ValidationError):
            InstanceConfig(name="test", host="host", use_https={"invalid": "dict"})  # type: ignore

    def test_serialization_to_dict(self) -> None:
        """Test model serialization to dictionary."""
        config = InstanceConfig(
            name="test",
            host="192.168.1.100",
            port=8080,
            use_https=True,
            username="admin",
            password="secret",
            default=True,
        )

        config_dict = config.model_dump()

        assert config_dict["name"] == "test"
        assert config_dict["host"] == "192.168.1.100"
        assert config_dict["port"] == 8080
        assert config_dict["use_https"] is True
        assert config_dict["username"] == "admin"
        assert config_dict["password"] == "secret"
        assert config_dict["api_token"] is None
        assert config_dict["default"] is True

    def test_deserialization_from_dict(self) -> None:
        """Test model deserialization from dictionary."""
        config_dict = {
            "name": "homelab",
            "host": "192.168.1.50",
            "port": 443,
            "use_https": True,
            "api_token": "token123",
        }

        config = InstanceConfig(**config_dict)

        assert config.name == "homelab"
        assert config.host == "192.168.1.50"
        assert config.port == 443
        assert config.use_https is True
        assert config.api_token == "token123"

    def test_empty_string_validation(self) -> None:
        """Test that empty strings are rejected for required fields."""
        with pytest.raises(ValidationError) as exc_info:
            InstanceConfig(name="", host="192.168.1.100")

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("name",) for error in errors)

        with pytest.raises(ValidationError) as exc_info:
            InstanceConfig(name="test", host="")

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("host",) for error in errors)


class TestGlobalSettings:
    """Tests for GlobalSettings Pydantic model."""

    def test_default_settings(self) -> None:
        """Test creating GlobalSettings with all default values."""
        settings = GlobalSettings()

        assert settings.default_timeout == 30
        assert settings.retry_attempts == 3
        assert settings.log_level == "INFO"
        assert settings.cache_tokens is True
        assert settings.token_cache_dir == Path.home() / ".npm-mcp" / "tokens"

    def test_custom_settings(self) -> None:
        """Test creating GlobalSettings with custom values."""
        custom_cache_dir = Path("/custom/path/tokens")
        settings = GlobalSettings(
            default_timeout=60,
            retry_attempts=5,
            log_level="DEBUG",
            cache_tokens=False,
            token_cache_dir=custom_cache_dir,
        )

        assert settings.default_timeout == 60
        assert settings.retry_attempts == 5
        assert settings.log_level == "DEBUG"
        assert settings.cache_tokens is False
        assert settings.token_cache_dir == custom_cache_dir

    def test_invalid_timeout_negative(self) -> None:
        """Test that negative timeout is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            GlobalSettings(default_timeout=-1)

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("default_timeout",) for error in errors)

    def test_invalid_retry_attempts_negative(self) -> None:
        """Test that negative retry_attempts is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            GlobalSettings(retry_attempts=-1)

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("retry_attempts",) for error in errors)

    def test_invalid_log_level(self) -> None:
        """Test that invalid log level is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            GlobalSettings(log_level="INVALID")

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("log_level",) for error in errors)

    def test_valid_log_levels(self) -> None:
        """Test all valid log levels."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

        for level in valid_levels:
            settings = GlobalSettings(log_level=level)
            assert settings.log_level == level

    def test_serialization(self) -> None:
        """Test GlobalSettings serialization."""
        settings = GlobalSettings(
            default_timeout=45,
            retry_attempts=4,
            log_level="WARNING",
        )

        settings_dict = settings.model_dump()

        assert settings_dict["default_timeout"] == 45
        assert settings_dict["retry_attempts"] == 4
        assert settings_dict["log_level"] == "WARNING"
        assert settings_dict["cache_tokens"] is True


class TestConfig:
    """Tests for Config Pydantic model (complete configuration)."""

    def test_single_instance_config(self) -> None:
        """Test creating Config with a single instance."""
        config = Config(
            instances=[
                InstanceConfig(name="production", host="npm.example.com"),
            ],
            settings=GlobalSettings(),
        )

        assert len(config.instances) == 1
        assert config.instances[0].name == "production"
        assert config.settings.default_timeout == 30

    def test_multiple_instances_config(self) -> None:
        """Test creating Config with multiple instances."""
        config = Config(
            instances=[
                InstanceConfig(name="prod", host="npm-prod.example.com", default=True),
                InstanceConfig(name="staging", host="npm-staging.example.com"),
                InstanceConfig(name="dev", host="192.168.1.100"),
            ],
            settings=GlobalSettings(log_level="DEBUG"),
        )

        assert len(config.instances) == 3
        assert config.instances[0].name == "prod"
        assert config.instances[0].default is True
        assert config.instances[1].name == "staging"
        assert config.instances[2].name == "dev"
        assert config.settings.log_level == "DEBUG"

    def test_empty_instances_list(self) -> None:
        """Test that empty instances list is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            Config(instances=[], settings=GlobalSettings())

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("instances",) for error in errors)

    def test_duplicate_instance_names(self) -> None:
        """Test that duplicate instance names are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            Config(
                instances=[
                    InstanceConfig(name="test", host="host1"),
                    InstanceConfig(name="test", host="host2"),
                ],
                settings=GlobalSettings(),
            )

        # Pydantic wraps model_validator errors at the root level
        errors = exc_info.value.errors()
        assert len(errors) > 0
        # Check that the error message mentions uniqueness/duplicate
        error_messages = " ".join(str(e.get("msg", "")) for e in errors).lower()
        assert "unique" in error_messages or "duplicate" in error_messages

    def test_multiple_default_instances(self) -> None:
        """Test that multiple default instances are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            Config(
                instances=[
                    InstanceConfig(name="prod", host="host1", default=True),
                    InstanceConfig(name="staging", host="host2", default=True),
                ],
                settings=GlobalSettings(),
            )

        # Pydantic wraps model_validator errors at the root level
        errors = exc_info.value.errors()
        assert len(errors) > 0
        # Check that the error message mentions default
        error_messages = " ".join(str(e.get("msg", "")) for e in errors).lower()
        assert "default" in error_messages

    def test_get_default_instance(self) -> None:
        """Test retrieving the default instance."""
        config = Config(
            instances=[
                InstanceConfig(name="prod", host="host1"),
                InstanceConfig(name="staging", host="host2", default=True),
                InstanceConfig(name="dev", host="host3"),
            ],
            settings=GlobalSettings(),
        )

        default_instance = config.get_default_instance()
        assert default_instance is not None
        assert default_instance.name == "staging"

    def test_get_default_instance_none_specified(self) -> None:
        """Test that first instance is returned when no default specified."""
        config = Config(
            instances=[
                InstanceConfig(name="prod", host="host1"),
                InstanceConfig(name="staging", host="host2"),
            ],
            settings=GlobalSettings(),
        )

        default_instance = config.get_default_instance()
        assert default_instance is not None
        assert default_instance.name == "prod"  # First instance

    def test_get_instance_by_name(self) -> None:
        """Test retrieving instance by name."""
        config = Config(
            instances=[
                InstanceConfig(name="prod", host="host1"),
                InstanceConfig(name="staging", host="host2"),
            ],
            settings=GlobalSettings(),
        )

        instance = config.get_instance("staging")
        assert instance is not None
        assert instance.name == "staging"
        assert instance.host == "host2"

    def test_get_instance_by_name_not_found(self) -> None:
        """Test that None is returned for non-existent instance name."""
        config = Config(
            instances=[
                InstanceConfig(name="prod", host="host1"),
            ],
            settings=GlobalSettings(),
        )

        instance = config.get_instance("nonexistent")
        assert instance is None

    def test_serialization_complete_config(self) -> None:
        """Test complete Config serialization."""
        config = Config(
            instances=[
                InstanceConfig(
                    name="prod",
                    host="npm.example.com",
                    port=443,
                    use_https=True,
                    username="admin",
                    password="secret",
                    default=True,
                ),
            ],
            settings=GlobalSettings(log_level="WARNING", retry_attempts=5),
        )

        config_dict = config.model_dump()

        assert len(config_dict["instances"]) == 1
        assert config_dict["instances"][0]["name"] == "prod"
        assert config_dict["instances"][0]["port"] == 443
        assert config_dict["settings"]["log_level"] == "WARNING"
        assert config_dict["settings"]["retry_attempts"] == 5
