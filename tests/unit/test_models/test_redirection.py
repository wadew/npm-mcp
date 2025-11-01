"""
Unit tests for Redirection Pydantic model.

Tests cover:
- Model validation and field types
- Domain name validation
- HTTP status code validation (301, 302, 307, 308)
- Forward scheme and domain configuration
- Serialization/deserialization
- Edge cases and boundary conditions
"""

import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from npm_mcp.models.redirection import Redirection


class TestRedirectionValidation:
    """Test Redirection model validation and field types."""

    def test_create_redirection_with_minimal_fields(self):
        """Test creating a Redirection with minimal required fields."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
        )

        assert redirection.domain_names == ["old.example.com"]
        assert redirection.forward_scheme == "https"
        assert redirection.forward_domain_name == "new.example.com"

    def test_create_redirection_with_all_fields(self):
        """Test creating a Redirection with all fields populated."""
        redirection = Redirection(
            id=1,
            created_on=datetime.now(UTC),
            modified_on=datetime.now(UTC),
            domain_names=["old.example.com", "www.old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
            forward_http_code=301,
            preserve_path=True,
            certificate_id=10,
            ssl_forced=True,
            hsts_enabled=True,
            hsts_subdomains=True,
            http2_support=True,
            block_exploits=True,
            advanced_config="# Custom config",
            enabled=True,
            meta={"reason": "migration"},
        )

        assert redirection.id == 1
        assert len(redirection.domain_names) == 2
        assert redirection.forward_http_code == 301
        assert redirection.preserve_path is True

    def test_domain_names_must_be_list(self):
        """Test that domain_names must be a list."""
        with pytest.raises(ValidationError) as exc_info:
            Redirection(
                domain_names="old.example.com",  # Should be list
                forward_scheme="https",
                forward_domain_name="new.example.com",
            )

        assert "domain_names" in str(exc_info.value)

    def test_domain_names_cannot_be_empty(self):
        """Test that domain_names cannot be an empty list."""
        with pytest.raises(ValidationError) as exc_info:
            Redirection(
                domain_names=[],
                forward_scheme="https",
                forward_domain_name="new.example.com",
            )

        assert "domain_names" in str(exc_info.value)

    def test_forward_scheme_must_be_valid(self):
        """Test that forward_scheme must be 'http', 'https', or '$scheme'."""
        with pytest.raises(ValidationError) as exc_info:
            Redirection(
                domain_names=["old.example.com"],
                forward_scheme="ftp",  # Invalid
                forward_domain_name="new.example.com",
            )

        assert "forward_scheme" in str(exc_info.value)

    def test_forward_http_code_must_be_valid(self):
        """Test that forward_http_code must be a valid redirect code."""
        with pytest.raises(ValidationError) as exc_info:
            Redirection(
                domain_names=["old.example.com"],
                forward_scheme="https",
                forward_domain_name="new.example.com",
                forward_http_code=200,  # Not a redirect code
            )

        assert "forward_http_code" in str(exc_info.value)


class TestRedirectionHTTPStatusCodes:
    """Test Redirection HTTP status code validation."""

    def test_301_moved_permanently(self):
        """Test 301 Moved Permanently redirect."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
            forward_http_code=301,
        )

        assert redirection.forward_http_code == 301

    def test_302_found_temporary(self):
        """Test 302 Found (temporary) redirect."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
            forward_http_code=302,
        )

        assert redirection.forward_http_code == 302

    def test_307_temporary_redirect(self):
        """Test 307 Temporary Redirect."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
            forward_http_code=307,
        )

        assert redirection.forward_http_code == 307

    def test_308_permanent_redirect(self):
        """Test 308 Permanent Redirect."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
            forward_http_code=308,
        )

        assert redirection.forward_http_code == 308

    def test_default_http_code_is_301(self):
        """Test that default HTTP code is 301."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
        )

        assert redirection.forward_http_code == 301


class TestRedirectionSchemeOptions:
    """Test Redirection forward scheme options."""

    def test_scheme_http(self):
        """Test redirect to http."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="http",
            forward_domain_name="new.example.com",
        )

        assert redirection.forward_scheme == "http"

    def test_scheme_https(self):
        """Test redirect to https."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
        )

        assert redirection.forward_scheme == "https"

    def test_scheme_preserve_with_dollar_scheme(self):
        """Test preserve original scheme with $scheme."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="$scheme",
            forward_domain_name="new.example.com",
        )

        assert redirection.forward_scheme == "$scheme"


class TestRedirectionOptionalFields:
    """Test Redirection optional fields and defaults."""

    def test_id_defaults_to_none(self):
        """Test that id is optional and defaults to None."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
        )

        assert redirection.id is None

    def test_preserve_path_defaults_to_true(self):
        """Test that preserve_path defaults to True."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
        )

        assert redirection.preserve_path is True

    def test_enabled_defaults_to_true(self):
        """Test that enabled defaults to True."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
        )

        assert redirection.enabled is True

    def test_ssl_forced_defaults_to_false(self):
        """Test that ssl_forced defaults to False."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
        )

        assert redirection.ssl_forced is False

    def test_meta_defaults_to_empty_dict(self):
        """Test that meta defaults to empty dict."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
        )

        assert redirection.meta == {}


class TestRedirectionSerialization:
    """Test Redirection serialization and deserialization."""

    def test_model_dump_includes_all_fields(self):
        """Test that model_dump() includes all fields."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
            forward_http_code=301,
        )

        data = redirection.model_dump()

        assert "domain_names" in data
        assert "forward_scheme" in data
        assert "forward_domain_name" in data
        assert "forward_http_code" in data

    def test_model_dump_json_serializable(self):
        """Test that model can be serialized to JSON."""
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
        )

        json_str = redirection.model_dump_json()
        data = json.loads(json_str)

        assert data["forward_domain_name"] == "new.example.com"
        assert data["forward_http_code"] == 301

    def test_model_validate_from_dict(self):
        """Test creating Redirection from dict (API response simulation)."""
        api_response = {
            "id": 1,
            "domain_names": ["old.example.com"],
            "forward_scheme": "https",
            "forward_domain_name": "new.example.com",
            "forward_http_code": 301,
            "preserve_path": True,
            "enabled": True,
        }

        redirection = Redirection.model_validate(api_response)

        assert redirection.id == 1
        assert redirection.forward_http_code == 301

    def test_model_validate_from_json_string(self):
        """Test creating Redirection from JSON string."""
        json_str = json.dumps(
            {
                "domain_names": ["old.example.com"],
                "forward_scheme": "https",
                "forward_domain_name": "new.example.com",
            }
        )

        redirection = Redirection.model_validate_json(json_str)

        assert redirection.domain_names == ["old.example.com"]


class TestRedirectionBusinessLogic:
    """Test Redirection business logic and use cases."""

    def test_domain_migration_use_case(self):
        """Test typical domain migration redirect."""
        redirection = Redirection(
            domain_names=["oldsite.com", "www.oldsite.com"],
            forward_scheme="https",
            forward_domain_name="newsite.com",
            forward_http_code=301,  # Permanent redirect
            preserve_path=True,
        )

        assert len(redirection.domain_names) == 2
        assert redirection.forward_http_code == 301
        assert redirection.preserve_path is True

    def test_temporary_redirect_use_case(self):
        """Test temporary redirect (maintenance mode)."""
        redirection = Redirection(
            domain_names=["app.example.com"],
            forward_scheme="https",
            forward_domain_name="maintenance.example.com",
            forward_http_code=302,  # Temporary redirect
            preserve_path=False,
        )

        assert redirection.forward_http_code == 302
        assert redirection.preserve_path is False

    def test_www_to_non_www_redirect(self):
        """Test www to non-www redirect."""
        redirection = Redirection(
            domain_names=["www.example.com"],
            forward_scheme="$scheme",  # Preserve HTTP/HTTPS
            forward_domain_name="example.com",
            forward_http_code=301,
            preserve_path=True,
        )

        assert redirection.forward_scheme == "$scheme"
        assert redirection.forward_domain_name == "example.com"

    def test_http_to_https_upgrade(self):
        """Test HTTP to HTTPS redirect."""
        redirection = Redirection(
            domain_names=["example.com"],
            forward_scheme="https",
            forward_domain_name="example.com",
            forward_http_code=301,
            ssl_forced=True,
        )

        assert redirection.forward_scheme == "https"
        assert redirection.ssl_forced is True

    def test_multiple_domain_redirect(self):
        """Test redirect from multiple old domains to single new domain."""
        redirection = Redirection(
            domain_names=["old1.com", "old2.com", "old3.com"],
            forward_scheme="https",
            forward_domain_name="consolidated.com",
            forward_http_code=301,
        )

        assert len(redirection.domain_names) == 3

    def test_timestamps_can_be_set(self):
        """Test that created_on and modified_on can be set."""
        now = datetime.now(UTC)
        redirection = Redirection(
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
            created_on=now,
            modified_on=now,
        )

        assert redirection.created_on == now
        assert redirection.modified_on == now
