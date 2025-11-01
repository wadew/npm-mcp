"""
Unit tests for ProxyHost Pydantic model.

Tests cover:
- Model validation and field types
- Required vs optional fields
- Serialization/deserialization
- Business logic validators
- Edge cases and boundary conditions
"""

import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from npm_mcp.models.proxy_host import ProxyHost


class TestProxyHostValidation:
    """Test ProxyHost model validation and field types."""

    def test_create_proxy_host_with_minimal_required_fields(self):
        """Test creating a ProxyHost with only required fields."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
        )

        assert proxy_host.domain_names == ["example.com"]
        assert proxy_host.forward_scheme == "http"
        assert proxy_host.forward_host == "192.168.1.100"
        assert proxy_host.forward_port == 8080

    def test_create_proxy_host_with_all_fields(self):
        """Test creating a ProxyHost with all fields populated."""
        proxy_host = ProxyHost(
            id=1,
            created_on=datetime.now(UTC),
            modified_on=datetime.now(UTC),
            owner_user_id=1,
            domain_names=["example.com", "www.example.com"],
            forward_scheme="https",
            forward_host="backend.internal",
            forward_port=443,
            certificate_id=10,
            ssl_forced=True,
            hsts_enabled=True,
            hsts_subdomains=True,
            http2_support=True,
            allow_websocket_upgrade=True,
            caching_enabled=False,
            block_exploits=True,
            access_list_id=5,
            advanced_config="# Custom Nginx config",
            enabled=True,
            meta={"key": "value"},
            locations=[],
        )

        assert proxy_host.id == 1
        assert proxy_host.owner_user_id == 1
        assert len(proxy_host.domain_names) == 2
        assert proxy_host.certificate_id == 10
        assert proxy_host.ssl_forced is True
        assert proxy_host.enabled is True

    def test_domain_names_must_be_list(self):
        """Test that domain_names must be a list."""
        with pytest.raises(ValidationError) as exc_info:
            ProxyHost(
                domain_names="example.com",  # Should be a list
                forward_scheme="http",
                forward_host="192.168.1.100",
                forward_port=8080,
            )

        assert "domain_names" in str(exc_info.value)

    def test_domain_names_cannot_be_empty(self):
        """Test that domain_names cannot be an empty list."""
        with pytest.raises(ValidationError) as exc_info:
            ProxyHost(
                domain_names=[],
                forward_scheme="http",
                forward_host="192.168.1.100",
                forward_port=8080,
            )

        assert "domain_names" in str(exc_info.value)

    def test_forward_scheme_must_be_valid(self):
        """Test that forward_scheme must be 'http' or 'https'."""
        with pytest.raises(ValidationError) as exc_info:
            ProxyHost(
                domain_names=["example.com"],
                forward_scheme="ftp",  # Invalid scheme
                forward_host="192.168.1.100",
                forward_port=8080,
            )

        assert "forward_scheme" in str(exc_info.value)

    def test_forward_port_must_be_valid_range(self):
        """Test that forward_port must be in valid range (1-65535)."""
        with pytest.raises(ValidationError) as exc_info:
            ProxyHost(
                domain_names=["example.com"],
                forward_scheme="http",
                forward_host="192.168.1.100",
                forward_port=70000,  # Out of range
            )

        assert "forward_port" in str(exc_info.value)

    def test_forward_port_cannot_be_zero(self):
        """Test that forward_port cannot be 0."""
        with pytest.raises(ValidationError) as exc_info:
            ProxyHost(
                domain_names=["example.com"],
                forward_scheme="http",
                forward_host="192.168.1.100",
                forward_port=0,
            )

        assert "forward_port" in str(exc_info.value)

    def test_forward_port_edge_case_minimum(self):
        """Test forward_port with minimum valid value (1)."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=1,
        )

        assert proxy_host.forward_port == 1

    def test_forward_port_edge_case_maximum(self):
        """Test forward_port with maximum valid value (65535)."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=65535,
        )

        assert proxy_host.forward_port == 65535


class TestProxyHostOptionalFields:
    """Test ProxyHost optional fields and defaults."""

    def test_id_defaults_to_none(self):
        """Test that id is optional and defaults to None."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
        )

        assert proxy_host.id is None

    def test_certificate_id_defaults_to_none(self):
        """Test that certificate_id is optional and defaults to None."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
        )

        assert proxy_host.certificate_id is None

    def test_ssl_forced_defaults_to_false(self):
        """Test that ssl_forced defaults to False."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
        )

        assert proxy_host.ssl_forced is False

    def test_enabled_defaults_to_true(self):
        """Test that enabled defaults to True."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
        )

        assert proxy_host.enabled is True

    def test_meta_defaults_to_empty_dict(self):
        """Test that meta defaults to empty dict."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
        )

        assert proxy_host.meta == {}


class TestProxyHostSerialization:
    """Test ProxyHost serialization and deserialization."""

    def test_model_dump_includes_all_fields(self):
        """Test that model_dump() includes all fields."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
            enabled=True,
        )

        data = proxy_host.model_dump()

        assert "domain_names" in data
        assert "forward_scheme" in data
        assert "forward_host" in data
        assert "forward_port" in data
        assert "enabled" in data

    def test_model_dump_json_serializable(self):
        """Test that model can be serialized to JSON."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
        )

        json_str = proxy_host.model_dump_json()
        data = json.loads(json_str)

        assert data["domain_names"] == ["example.com"]
        assert data["forward_port"] == 8080

    def test_model_validate_from_dict(self):
        """Test creating ProxyHost from dict (API response simulation)."""
        api_response = {
            "id": 1,
            "domain_names": ["api.example.com"],
            "forward_scheme": "https",
            "forward_host": "backend.internal",
            "forward_port": 443,
            "ssl_forced": True,
            "enabled": True,
        }

        proxy_host = ProxyHost.model_validate(api_response)

        assert proxy_host.id == 1
        assert proxy_host.domain_names == ["api.example.com"]
        assert proxy_host.ssl_forced is True

    def test_model_validate_from_json_string(self):
        """Test creating ProxyHost from JSON string."""
        json_str = json.dumps(
            {
                "domain_names": ["example.com"],
                "forward_scheme": "http",
                "forward_host": "192.168.1.100",
                "forward_port": 8080,
            }
        )

        proxy_host = ProxyHost.model_validate_json(json_str)

        assert proxy_host.domain_names == ["example.com"]
        assert proxy_host.forward_port == 8080


class TestProxyHostBusinessLogic:
    """Test ProxyHost business logic and validators."""

    def test_multiple_domain_names_allowed(self):
        """Test that multiple domain names are supported."""
        proxy_host = ProxyHost(
            domain_names=["example.com", "www.example.com", "api.example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
        )

        assert len(proxy_host.domain_names) == 3

    def test_timestamps_can_be_set(self):
        """Test that created_on and modified_on can be set."""
        now = datetime.now(UTC)
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
            created_on=now,
            modified_on=now,
        )

        assert proxy_host.created_on == now
        assert proxy_host.modified_on == now

    def test_locations_can_be_empty_list(self):
        """Test that locations can be an empty list."""
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
            locations=[],
        )

        assert proxy_host.locations == []

    def test_advanced_config_can_be_multiline(self):
        """Test that advanced_config supports multiline strings."""
        config = """
        # Custom Nginx configuration
        proxy_set_header X-Custom-Header "value";
        proxy_buffer_size 128k;
        """
        proxy_host = ProxyHost(
            domain_names=["example.com"],
            forward_scheme="http",
            forward_host="192.168.1.100",
            forward_port=8080,
            advanced_config=config,
        )

        assert "proxy_set_header" in proxy_host.advanced_config
