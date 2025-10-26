"""Tests for configuration loading functionality.

This module tests the configuration loader following TDD methodology:
- YAML file loading
- Environment variable loading
- Environment variable substitution (${VAR_NAME})
- Config file validation
- Default paths and fallback behavior
"""

import os
from pathlib import Path
from typing import Any
from unittest.mock import mock_open, patch

import pytest
import yaml

from npm_mcp.config.loader import ConfigLoader, load_config
from npm_mcp.config.models import Config, GlobalSettings, InstanceConfig


class TestConfigLoader:
    """Tests for ConfigLoader class."""

    def test_load_from_yaml_file(self, tmp_path: Path) -> None:
        """Test loading configuration from a valid YAML file."""
        config_file = tmp_path / "config.yaml"
        config_data = {
            "instances": [
                {
                    "name": "production",
                    "host": "npm.example.com",
                    "port": 81,
                    "use_https": True,
                    "username": "admin",
                    "password": "secret",
                    "default": True,
                }
            ],
            "settings": {
                "default_timeout": 30,
                "retry_attempts": 3,
                "log_level": "INFO",
            },
        }
        config_file.write_text(yaml.dump(config_data))

        loader = ConfigLoader()
        config = loader.load_from_file(config_file)

        assert len(config.instances) == 1
        assert config.instances[0].name == "production"
        assert config.instances[0].host == "npm.example.com"
        assert config.instances[0].default is True
        assert config.settings.default_timeout == 30

    def test_load_from_yaml_with_multiple_instances(self, tmp_path: Path) -> None:
        """Test loading configuration with multiple instances."""
        config_file = tmp_path / "config.yaml"
        config_data = {
            "instances": [
                {"name": "prod", "host": "npm-prod.example.com", "default": True},
                {"name": "staging", "host": "npm-staging.example.com"},
                {"name": "dev", "host": "192.168.1.100"},
            ],
            "settings": {"log_level": "DEBUG"},
        }
        config_file.write_text(yaml.dump(config_data))

        loader = ConfigLoader()
        config = loader.load_from_file(config_file)

        assert len(config.instances) == 3
        assert config.instances[0].name == "prod"
        assert config.instances[0].default is True
        assert config.instances[1].name == "staging"
        assert config.instances[2].name == "dev"
        assert config.settings.log_level == "DEBUG"

    def test_load_from_nonexistent_file(self, tmp_path: Path) -> None:
        """Test that FileNotFoundError is raised for non-existent file."""
        config_file = tmp_path / "nonexistent.yaml"

        loader = ConfigLoader()
        with pytest.raises(FileNotFoundError):
            loader.load_from_file(config_file)

    def test_load_from_invalid_yaml(self, tmp_path: Path) -> None:
        """Test that appropriate error is raised for invalid YAML."""
        config_file = tmp_path / "invalid.yaml"
        config_file.write_text("invalid: yaml: syntax: [")

        loader = ConfigLoader()
        with pytest.raises(yaml.YAMLError):
            loader.load_from_file(config_file)

    def test_load_from_yaml_with_validation_error(self, tmp_path: Path) -> None:
        """Test that ValidationError is raised for invalid config structure."""
        config_file = tmp_path / "config.yaml"
        # Missing required fields
        config_data = {"instances": [{"name": "test"}]}  # Missing 'host'
        config_file.write_text(yaml.dump(config_data))

        loader = ConfigLoader()
        with pytest.raises(Exception):  # Will be ValidationError from Pydantic
            loader.load_from_file(config_file)

    def test_load_from_yaml_minimal_config(self, tmp_path: Path) -> None:
        """Test loading minimal valid configuration."""
        config_file = tmp_path / "minimal.yaml"
        config_data = {
            "instances": [
                {"name": "test", "host": "192.168.1.100"},
            ]
        }
        config_file.write_text(yaml.dump(config_data))

        loader = ConfigLoader()
        config = loader.load_from_file(config_file)

        assert len(config.instances) == 1
        assert config.instances[0].name == "test"
        assert config.instances[0].port == 81  # Default
        assert config.settings.default_timeout == 30  # Default


class TestEnvironmentVariableLoading:
    """Tests for loading configuration from environment variables."""

    def test_load_from_env_json_string(self) -> None:
        """Test loading configuration from NPM_MCP_CONFIG environment variable."""
        config_json = """
        {
            "instances": [
                {
                    "name": "prod",
                    "host": "npm.example.com",
                    "port": 81,
                    "username": "admin",
                    "password": "secret",
                    "default": true
                }
            ],
            "settings": {
                "log_level": "WARNING"
            }
        }
        """

        with patch.dict(os.environ, {"NPM_MCP_CONFIG": config_json}):
            loader = ConfigLoader()
            config = loader.load_from_env()

            assert len(config.instances) == 1
            assert config.instances[0].name == "prod"
            assert config.instances[0].host == "npm.example.com"
            assert config.settings.log_level == "WARNING"

    def test_load_from_env_not_set(self) -> None:
        """Test that appropriate error is raised when env var not set."""
        with patch.dict(os.environ, {}, clear=True):
            loader = ConfigLoader()
            with pytest.raises(ValueError, match="NPM_MCP_CONFIG.*not set"):
                loader.load_from_env()

    def test_load_from_env_invalid_json(self) -> None:
        """Test that appropriate error is raised for invalid JSON."""
        with patch.dict(os.environ, {"NPM_MCP_CONFIG": "invalid json"}):
            loader = ConfigLoader()
            with pytest.raises(Exception):  # JSONDecodeError
                loader.load_from_env()


class TestEnvironmentVariableSubstitution:
    """Tests for environment variable substitution in config values."""

    def test_substitute_env_vars_in_password(self, tmp_path: Path) -> None:
        """Test substituting environment variables in password fields."""
        config_file = tmp_path / "config.yaml"
        config_data = {
            "instances": [
                {
                    "name": "prod",
                    "host": "npm.example.com",
                    "username": "admin",
                    "password": "${NPM_PASSWORD}",
                }
            ]
        }
        config_file.write_text(yaml.dump(config_data))

        with patch.dict(os.environ, {"NPM_PASSWORD": "my-secret-password"}):
            loader = ConfigLoader()
            config = loader.load_from_file(config_file, substitute_env=True)

            assert config.instances[0].password == "my-secret-password"

    def test_substitute_env_vars_in_multiple_fields(self, tmp_path: Path) -> None:
        """Test substituting environment variables in multiple fields."""
        config_file = tmp_path / "config.yaml"
        config_data = {
            "instances": [
                {
                    "name": "prod",
                    "host": "${NPM_HOST}",
                    "username": "${NPM_USER}",
                    "password": "${NPM_PASS}",
                }
            ]
        }
        config_file.write_text(yaml.dump(config_data))

        with patch.dict(
            os.environ,
            {
                "NPM_HOST": "npm.example.com",
                "NPM_USER": "admin@example.com",
                "NPM_PASS": "secret123",
            },
        ):
            loader = ConfigLoader()
            config = loader.load_from_file(config_file, substitute_env=True)

            assert config.instances[0].host == "npm.example.com"
            assert config.instances[0].username == "admin@example.com"
            assert config.instances[0].password == "secret123"

    def test_substitute_env_vars_undefined_variable(self, tmp_path: Path) -> None:
        """Test that error is raised for undefined environment variables."""
        config_file = tmp_path / "config.yaml"
        config_data = {
            "instances": [
                {
                    "name": "prod",
                    "host": "npm.example.com",
                    "password": "${UNDEFINED_VAR}",
                }
            ]
        }
        config_file.write_text(yaml.dump(config_data))

        loader = ConfigLoader()
        with pytest.raises(ValueError, match="UNDEFINED_VAR.*not set"):
            loader.load_from_file(config_file, substitute_env=True)

    def test_no_substitution_when_disabled(self, tmp_path: Path) -> None:
        """Test that substitution doesn't occur when disabled."""
        config_file = tmp_path / "config.yaml"
        config_data = {
            "instances": [
                {
                    "name": "prod",
                    "host": "npm.example.com",
                    "password": "${NPM_PASSWORD}",  # Should remain as literal
                }
            ]
        }
        config_file.write_text(yaml.dump(config_data))

        with patch.dict(os.environ, {"NPM_PASSWORD": "real-password"}):
            loader = ConfigLoader()
            config = loader.load_from_file(config_file, substitute_env=False)

            # Should keep the literal ${NPM_PASSWORD} string
            assert config.instances[0].password == "${NPM_PASSWORD}"

    def test_substitute_with_default_value(self, tmp_path: Path) -> None:
        """Test substitution with default values ${VAR:-default}."""
        config_file = tmp_path / "config.yaml"
        config_data = {
            "instances": [
                {
                    "name": "prod",
                    "host": "npm.example.com",
                    "password": "${NPM_PASSWORD:-default_password}",
                }
            ]
        }
        config_file.write_text(yaml.dump(config_data))

        # When variable is not set, use default
        with patch.dict(os.environ, {}, clear=True):
            loader = ConfigLoader()
            config = loader.load_from_file(config_file, substitute_env=True)

            assert config.instances[0].password == "default_password"

        # When variable is set, use its value
        with patch.dict(os.environ, {"NPM_PASSWORD": "real_password"}):
            loader = ConfigLoader()
            config = loader.load_from_file(config_file, substitute_env=True)

            assert config.instances[0].password == "real_password"


class TestLoadConfigHelperFunction:
    """Tests for the load_config() helper function."""

    def test_load_config_from_default_path(self, tmp_path: Path) -> None:
        """Test loading config from default path."""
        config_data = {
            "instances": [{"name": "test", "host": "192.168.1.100"}]
        }

        # Mock the default path
        default_path = tmp_path / "instances.yaml"
        default_path.write_text(yaml.dump(config_data))

        with patch("npm_mcp.config.loader.ConfigLoader.get_default_path", return_value=default_path):
            config = load_config()

            assert len(config.instances) == 1
            assert config.instances[0].name == "test"

    def test_load_config_from_custom_path(self, tmp_path: Path) -> None:
        """Test loading config from custom path."""
        config_file = tmp_path / "custom.yaml"
        config_data = {
            "instances": [{"name": "custom", "host": "192.168.1.200"}]
        }
        config_file.write_text(yaml.dump(config_data))

        config = load_config(config_path=config_file)

        assert config.instances[0].name == "custom"

    def test_load_config_from_env_flag(self) -> None:
        """Test loading config from environment variable."""
        config_json = """
        {
            "instances": [{"name": "env-instance", "host": "192.168.1.50"}]
        }
        """

        with patch.dict(os.environ, {"NPM_MCP_CONFIG": config_json}):
            config = load_config(from_env=True)

            assert config.instances[0].name == "env-instance"

    def test_load_config_with_env_substitution(self, tmp_path: Path) -> None:
        """Test loading config with environment variable substitution."""
        config_file = tmp_path / "config.yaml"
        config_data = {
            "instances": [
                {
                    "name": "prod",
                    "host": "${NPM_HOST}",
                    "password": "${NPM_PASS}",
                }
            ]
        }
        config_file.write_text(yaml.dump(config_data))

        with patch.dict(os.environ, {"NPM_HOST": "npm.local", "NPM_PASS": "secret"}):
            config = load_config(config_path=config_file, substitute_env=True)

            assert config.instances[0].host == "npm.local"
            assert config.instances[0].password == "secret"
