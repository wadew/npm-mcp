"""
Unit tests for DeadHost Pydantic model.

Tests cover:
- Model validation and field types
- Domain name validation
- Certificate configuration
- Serialization/deserialization
- Edge cases and boundary conditions
"""

import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from npm_mcp.models.dead_host import DeadHost


class TestDeadHostValidation:
    """Test DeadHost model validation and field types."""

    def test_create_dead_host_with_minimal_fields(self):
        """Test creating a DeadHost with minimal required fields."""
        dead_host = DeadHost(
            domain_names=["404.example.com"],
        )

        assert dead_host.domain_names == ["404.example.com"]

    def test_create_dead_host_with_all_fields(self):
        """Test creating a DeadHost with all fields populated."""
        dead_host = DeadHost(
            id=1,
            created_on=datetime.now(timezone.utc),
            modified_on=datetime.now(timezone.utc),
            domain_names=["404.example.com", "notfound.example.com"],
            certificate_id=10,
            ssl_forced=True,
            hsts_enabled=True,
            hsts_subdomains=True,
            http2_support=True,
            advanced_config="# Custom 404 config",
            enabled=True,
            meta={"purpose": "404 handler"},
        )

        assert dead_host.id == 1
        assert len(dead_host.domain_names) == 2
        assert dead_host.certificate_id == 10
        assert dead_host.enabled is True

    def test_domain_names_must_be_list(self):
        """Test that domain_names must be a list."""
        with pytest.raises(ValidationError) as exc_info:
            DeadHost(
                domain_names="404.example.com",  # Should be list
            )

        assert "domain_names" in str(exc_info.value)

    def test_domain_names_cannot_be_empty(self):
        """Test that domain_names cannot be an empty list."""
        with pytest.raises(ValidationError) as exc_info:
            DeadHost(
                domain_names=[],
            )

        assert "domain_names" in str(exc_info.value)


class TestDeadHostOptionalFields:
    """Test DeadHost optional fields and defaults."""

    def test_id_defaults_to_none(self):
        """Test that id is optional and defaults to None."""
        dead_host = DeadHost(
            domain_names=["404.example.com"],
        )

        assert dead_host.id is None

    def test_certificate_id_defaults_to_none(self):
        """Test that certificate_id is optional and defaults to None."""
        dead_host = DeadHost(
            domain_names=["404.example.com"],
        )

        assert dead_host.certificate_id is None

    def test_ssl_forced_defaults_to_false(self):
        """Test that ssl_forced defaults to False."""
        dead_host = DeadHost(
            domain_names=["404.example.com"],
        )

        assert dead_host.ssl_forced is False

    def test_hsts_enabled_defaults_to_false(self):
        """Test that hsts_enabled defaults to False."""
        dead_host = DeadHost(
            domain_names=["404.example.com"],
        )

        assert dead_host.hsts_enabled is False

    def test_enabled_defaults_to_true(self):
        """Test that enabled defaults to True."""
        dead_host = DeadHost(
            domain_names=["404.example.com"],
        )

        assert dead_host.enabled is True

    def test_meta_defaults_to_empty_dict(self):
        """Test that meta defaults to empty dict."""
        dead_host = DeadHost(
            domain_names=["404.example.com"],
        )

        assert dead_host.meta == {}


class TestDeadHostSerialization:
    """Test DeadHost serialization and deserialization."""

    def test_model_dump_includes_all_fields(self):
        """Test that model_dump() includes all fields."""
        dead_host = DeadHost(
            domain_names=["404.example.com"],
        )

        data = dead_host.model_dump()

        assert "domain_names" in data
        assert "enabled" in data

    def test_model_dump_json_serializable(self):
        """Test that model can be serialized to JSON."""
        dead_host = DeadHost(
            domain_names=["404.example.com", "notfound.example.com"],
            certificate_id=10,
        )

        json_str = dead_host.model_dump_json()
        data = json.loads(json_str)

        assert len(data["domain_names"]) == 2
        assert data["certificate_id"] == 10

    def test_model_validate_from_dict(self):
        """Test creating DeadHost from dict (API response simulation)."""
        api_response = {
            "id": 1,
            "domain_names": ["404.example.com"],
            "certificate_id": 10,
            "ssl_forced": True,
            "enabled": True,
        }

        dead_host = DeadHost.model_validate(api_response)

        assert dead_host.id == 1
        assert dead_host.certificate_id == 10

    def test_model_validate_from_json_string(self):
        """Test creating DeadHost from JSON string."""
        json_str = json.dumps({
            "domain_names": ["404.example.com"],
        })

        dead_host = DeadHost.model_validate_json(json_str)

        assert dead_host.domain_names == ["404.example.com"]


class TestDeadHostBusinessLogic:
    """Test DeadHost business logic and use cases."""

    def test_catch_all_404_handler(self):
        """Test catch-all 404 handler for multiple domains."""
        dead_host = DeadHost(
            domain_names=["*.example.com", "example.com"],
        )

        assert len(dead_host.domain_names) == 2

    def test_dead_host_with_ssl(self):
        """Test dead host with SSL certificate."""
        dead_host = DeadHost(
            domain_names=["404.example.com"],
            certificate_id=10,
            ssl_forced=True,
            hsts_enabled=True,
        )

        assert dead_host.certificate_id == 10
        assert dead_host.ssl_forced is True
        assert dead_host.hsts_enabled is True

    def test_dead_host_with_custom_config(self):
        """Test dead host with custom Nginx configuration."""
        config = """
        # Custom 404 page
        error_page 404 /404.html;
        location = /404.html {
            root /var/www/errors;
            internal;
        }
        """
        dead_host = DeadHost(
            domain_names=["404.example.com"],
            advanced_config=config,
        )

        assert "error_page 404" in dead_host.advanced_config

    def test_multiple_domain_names(self):
        """Test dead host with multiple domain names."""
        dead_host = DeadHost(
            domain_names=[
                "old1.example.com",
                "old2.example.com",
                "old3.example.com",
            ],
        )

        assert len(dead_host.domain_names) == 3

    def test_timestamps_can_be_set(self):
        """Test that created_on and modified_on can be set."""
        now = datetime.now(timezone.utc)
        dead_host = DeadHost(
            domain_names=["404.example.com"],
            created_on=now,
            modified_on=now,
        )

        assert dead_host.created_on == now
        assert dead_host.modified_on == now
