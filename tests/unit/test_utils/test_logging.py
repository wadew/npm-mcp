"""
Unit tests for centralized logging configuration.

Tests cover:
- Logger initialization and configuration
- Context-aware logging (instance binding)
- Credential redaction
- Performance timing decorators
- JSON output configuration
- Log level configuration
"""

import json
import logging
from io import StringIO

import pytest
import structlog

from npm_mcp.utils.logging import (
    CredentialRedactor,
    configure_logging,
    get_logger,
    performance_timer,
    bind_context,
)


class TestLoggerInitialization:
    """Test logger initialization and configuration."""

    def test_get_logger_returns_structlog_logger(self):
        """Test that get_logger returns a structlog logger."""
        logger = get_logger("test_module")

        # Should be a BoundLogger instance
        assert hasattr(logger, "bind")
        assert hasattr(logger, "info")
        assert hasattr(logger, "error")

    def test_get_logger_with_module_name(self):
        """Test that get_logger accepts module name."""
        logger = get_logger(__name__)

        # Should return a valid logger
        assert logger is not None


class TestLoggingConfiguration:
    """Test logging configuration."""

    def test_configure_logging_with_dev_mode(self):
        """Test configure_logging in development mode."""
        configure_logging(log_level="DEBUG", json_output=False)

        # Should configure structlog
        # Verify by getting a logger and checking it works
        logger = get_logger("test")
        assert logger is not None

    def test_configure_logging_with_json_output(self):
        """Test configure_logging with JSON output."""
        configure_logging(log_level="INFO", json_output=True)

        logger = get_logger("test")
        assert logger is not None

    def test_configure_logging_with_different_log_levels(self):
        """Test configure_logging with different log levels."""
        for level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            configure_logging(log_level=level, json_output=False)
            logger = get_logger("test")
            assert logger is not None


class TestContextAwareLogging:
    """Test context-aware logging with instance binding."""

    def test_bind_context_single_key(self):
        """Test binding a single context key."""
        logger = get_logger("test")
        bound_logger = bind_context(logger, instance_name="test_instance")

        # Should return a bound logger
        assert hasattr(bound_logger, "bind")

    def test_bind_context_multiple_keys(self):
        """Test binding multiple context keys."""
        logger = get_logger("test")
        bound_logger = bind_context(
            logger,
            instance_name="test_instance",
            user_id=123,
            request_id="abc-123",
        )

        # Should return a bound logger with all context
        assert hasattr(bound_logger, "bind")


class TestCredentialRedaction:
    """Test credential redaction."""

    def test_redact_password_in_dict(self):
        """Test that passwords are redacted in dicts."""
        redactor = CredentialRedactor()

        data = {"username": "admin", "password": "secret123"}
        redacted = redactor.redact(data)

        assert redacted["username"] == "admin"
        assert redacted["password"] == "***REDACTED***"

    def test_redact_token_in_dict(self):
        """Test that tokens are redacted in dicts."""
        redactor = CredentialRedactor()

        data = {"token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"}
        redacted = redactor.redact(data)

        assert redacted["token"] == "***REDACTED***"

    def test_redact_secret_in_dict(self):
        """Test that secrets are redacted in dicts."""
        redactor = CredentialRedactor()

        data = {"secret": "my_secret_key", "api_key": "sk_1234567890"}
        redacted = redactor.redact(data)

        assert redacted["secret"] == "***REDACTED***"
        assert redacted["api_key"] == "***REDACTED***"

    def test_redact_nested_credentials(self):
        """Test that nested credentials are redacted."""
        redactor = CredentialRedactor()

        data = {
            "user": "admin",
            "auth": {
                "password": "secret",
                "token": "abc123",
            },
        }
        redacted = redactor.redact(data)

        assert redacted["user"] == "admin"
        assert redacted["auth"]["password"] == "***REDACTED***"
        assert redacted["auth"]["token"] == "***REDACTED***"

    def test_redact_preserves_non_sensitive_data(self):
        """Test that non-sensitive data is preserved."""
        redactor = CredentialRedactor()

        data = {
            "username": "admin",
            "email": "admin@example.com",
            "roles": ["admin", "user"],
        }
        redacted = redactor.redact(data)

        assert redacted["username"] == "admin"
        assert redacted["email"] == "admin@example.com"
        assert redacted["roles"] == ["admin", "user"]

    def test_redact_handles_non_dict_input(self):
        """Test that redactor handles non-dict inputs gracefully."""
        redactor = CredentialRedactor()

        # String input
        assert redactor.redact("password=secret") == "password=secret"

        # List input
        assert redactor.redact([1, 2, 3]) == [1, 2, 3]

        # None input
        assert redactor.redact(None) is None


class TestPerformanceTiming:
    """Test performance timing decorators."""

    def test_performance_timer_decorator(self):
        """Test that performance_timer decorator works."""

        @performance_timer
        def sample_function():
            return "result"

        result = sample_function()
        assert result == "result"

    def test_performance_timer_with_args(self):
        """Test performance_timer with function arguments."""

        @performance_timer
        def add_numbers(a, b):
            return a + b

        result = add_numbers(2, 3)
        assert result == 5

    def test_performance_timer_with_kwargs(self):
        """Test performance_timer with keyword arguments."""

        @performance_timer
        def greet(name, greeting="Hello"):
            return f"{greeting}, {name}"

        result = greet("Alice", greeting="Hi")
        assert result == "Hi, Alice"
