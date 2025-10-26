"""
Pytest configuration and shared fixtures for NPM MCP Server tests.

This module provides common fixtures and configuration for all test modules.
"""

from typing import Any

import pytest

# pytest-httpx provides httpx_mock fixture automatically when installed
# No need to define it manually - it's provided by the plugin


@pytest.fixture
def sample_instance_config() -> dict[str, Any]:
    """
    Fixture providing a sample NPM instance configuration.

    Returns:
        Dict containing a valid instance configuration
    """
    return {
        "name": "test-instance",
        "host": "npm.example.com",
        "port": 81,
        "use_https": True,
        "username": "admin@example.com",
        "password": "test-password-123",
        "default": True,
    }


@pytest.fixture
def sample_global_settings() -> dict[str, Any]:
    """
    Fixture providing sample global settings.

    Returns:
        Dict containing valid global settings
    """
    return {
        "default_timeout": 30,
        "retry_attempts": 3,
        "log_level": "INFO",
        "cache_tokens": True,
        "token_cache_dir": "/tmp/.npm-mcp/tokens",
    }


@pytest.fixture
def sample_complete_config(
    sample_instance_config: dict[str, Any],
    sample_global_settings: dict[str, Any],
) -> dict[str, Any]:
    """
    Fixture providing a complete configuration with instances and settings.

    Args:
        sample_instance_config: Instance configuration fixture
        sample_global_settings: Global settings fixture

    Returns:
        Dict containing complete configuration
    """
    return {
        "instances": [sample_instance_config],
        "settings": sample_global_settings,
    }


@pytest.fixture
def sample_jwt_token() -> str:
    """
    Fixture providing a sample JWT token for testing.

    Returns:
        Sample JWT token string
    """
    # This is a sample/fake JWT token for testing purposes only
    return (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJ1c2VyX2lkIjoxLCJleHAiOjE3MzAwMDAwMDB9."
        "fake-signature-for-testing"
    )
