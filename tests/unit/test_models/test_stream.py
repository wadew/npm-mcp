"""
Unit tests for Stream Pydantic model.

Tests cover:
- Model validation and field types
- Port validation (1-65535)
- Protocol configuration (TCP/UDP)
- SSL termination support
- Serialization/deserialization
- Edge cases and boundary conditions
"""

import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from npm_mcp.models.stream import Stream


class TestStreamValidation:
    """Test Stream model validation and field types."""

    def test_create_stream_with_minimal_tcp_fields(self):
        """Test creating a TCP stream with minimal fields."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.incoming_port == 8080
        assert stream.forwarding_host == "backend.internal"
        assert stream.forwarding_port == 80
        assert stream.tcp_forwarding is True
        assert stream.udp_forwarding is False

    def test_create_stream_with_minimal_udp_fields(self):
        """Test creating a UDP stream with minimal fields."""
        stream = Stream(
            incoming_port=53,
            forwarding_host="dns.internal",
            forwarding_port=53,
            tcp_forwarding=False,
            udp_forwarding=True,
        )

        assert stream.incoming_port == 53
        assert stream.tcp_forwarding is False
        assert stream.udp_forwarding is True

    def test_create_stream_with_all_fields(self):
        """Test creating a Stream with all fields populated."""
        stream = Stream(
            id=1,
            created_on=datetime.now(UTC),
            modified_on=datetime.now(UTC),
            incoming_port=443,
            forwarding_host="secure.backend.internal",
            forwarding_port=8443,
            tcp_forwarding=True,
            udp_forwarding=False,
            certificate_id=10,
            enabled=True,
            meta={"description": "HTTPS stream"},
        )

        assert stream.id == 1
        assert stream.incoming_port == 443
        assert stream.certificate_id == 10
        assert stream.enabled is True

    def test_incoming_port_must_be_valid_range(self):
        """Test that incoming_port must be in valid range (1-65535)."""
        with pytest.raises(ValidationError) as exc_info:
            Stream(
                incoming_port=70000,  # Out of range
                forwarding_host="backend.internal",
                forwarding_port=80,
                tcp_forwarding=True,
                udp_forwarding=False,
            )

        assert "incoming_port" in str(exc_info.value)

    def test_incoming_port_cannot_be_zero(self):
        """Test that incoming_port cannot be 0."""
        with pytest.raises(ValidationError) as exc_info:
            Stream(
                incoming_port=0,
                forwarding_host="backend.internal",
                forwarding_port=80,
                tcp_forwarding=True,
                udp_forwarding=False,
            )

        assert "incoming_port" in str(exc_info.value)

    def test_forwarding_port_must_be_valid_range(self):
        """Test that forwarding_port must be in valid range (1-65535)."""
        with pytest.raises(ValidationError) as exc_info:
            Stream(
                incoming_port=8080,
                forwarding_host="backend.internal",
                forwarding_port=100000,  # Out of range
                tcp_forwarding=True,
                udp_forwarding=False,
            )

        assert "forwarding_port" in str(exc_info.value)

    def test_forwarding_port_cannot_be_zero(self):
        """Test that forwarding_port cannot be 0."""
        with pytest.raises(ValidationError) as exc_info:
            Stream(
                incoming_port=8080,
                forwarding_host="backend.internal",
                forwarding_port=0,
                tcp_forwarding=True,
                udp_forwarding=False,
            )

        assert "forwarding_port" in str(exc_info.value)

    def test_forwarding_host_is_required(self):
        """Test that forwarding_host is required."""
        with pytest.raises(ValidationError) as exc_info:
            Stream(
                incoming_port=8080,
                forwarding_port=80,
                tcp_forwarding=True,
                udp_forwarding=False,
            )

        assert "forwarding_host" in str(exc_info.value)


class TestStreamPortEdgeCases:
    """Test Stream port validation edge cases."""

    def test_incoming_port_minimum_value(self):
        """Test incoming_port with minimum valid value (1)."""
        stream = Stream(
            incoming_port=1,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.incoming_port == 1

    def test_incoming_port_maximum_value(self):
        """Test incoming_port with maximum valid value (65535)."""
        stream = Stream(
            incoming_port=65535,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.incoming_port == 65535

    def test_forwarding_port_minimum_value(self):
        """Test forwarding_port with minimum valid value (1)."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=1,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.forwarding_port == 1

    def test_forwarding_port_maximum_value(self):
        """Test forwarding_port with maximum valid value (65535)."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=65535,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.forwarding_port == 65535


class TestStreamProtocolConfiguration:
    """Test Stream protocol configuration (TCP/UDP)."""

    def test_tcp_only_forwarding(self):
        """Test stream with TCP-only forwarding."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.tcp_forwarding is True
        assert stream.udp_forwarding is False

    def test_udp_only_forwarding(self):
        """Test stream with UDP-only forwarding."""
        stream = Stream(
            incoming_port=53,
            forwarding_host="dns.internal",
            forwarding_port=53,
            tcp_forwarding=False,
            udp_forwarding=True,
        )

        assert stream.tcp_forwarding is False
        assert stream.udp_forwarding is True

    def test_tcp_and_udp_forwarding(self):
        """Test stream with both TCP and UDP forwarding."""
        stream = Stream(
            incoming_port=1234,
            forwarding_host="backend.internal",
            forwarding_port=1234,
            tcp_forwarding=True,
            udp_forwarding=True,
        )

        assert stream.tcp_forwarding is True
        assert stream.udp_forwarding is True


class TestStreamOptionalFields:
    """Test Stream optional fields and defaults."""

    def test_id_defaults_to_none(self):
        """Test that id is optional and defaults to None."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.id is None

    def test_certificate_id_defaults_to_none(self):
        """Test that certificate_id is optional and defaults to None."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.certificate_id is None

    def test_enabled_defaults_to_true(self):
        """Test that enabled defaults to True."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.enabled is True

    def test_meta_defaults_to_empty_dict(self):
        """Test that meta defaults to empty dict."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.meta == {}


class TestStreamSerialization:
    """Test Stream serialization and deserialization."""

    def test_model_dump_includes_all_fields(self):
        """Test that model_dump() includes all fields."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        data = stream.model_dump()

        assert "incoming_port" in data
        assert "forwarding_host" in data
        assert "forwarding_port" in data
        assert "tcp_forwarding" in data
        assert "udp_forwarding" in data

    def test_model_dump_json_serializable(self):
        """Test that model can be serialized to JSON."""
        stream = Stream(
            incoming_port=443,
            forwarding_host="secure.backend",
            forwarding_port=8443,
            tcp_forwarding=True,
            udp_forwarding=False,
            certificate_id=10,
        )

        json_str = stream.model_dump_json()
        data = json.loads(json_str)

        assert data["incoming_port"] == 443
        assert data["certificate_id"] == 10

    def test_model_validate_from_dict(self):
        """Test creating Stream from dict (API response simulation)."""
        api_response = {
            "id": 1,
            "incoming_port": 3306,
            "forwarding_host": "mysql.internal",
            "forwarding_port": 3306,
            "tcp_forwarding": True,
            "udp_forwarding": False,
            "enabled": True,
        }

        stream = Stream.model_validate(api_response)

        assert stream.id == 1
        assert stream.incoming_port == 3306
        assert stream.forwarding_host == "mysql.internal"

    def test_model_validate_from_json_string(self):
        """Test creating Stream from JSON string."""
        json_str = json.dumps(
            {
                "incoming_port": 5432,
                "forwarding_host": "postgres.internal",
                "forwarding_port": 5432,
                "tcp_forwarding": True,
                "udp_forwarding": False,
            }
        )

        stream = Stream.model_validate_json(json_str)

        assert stream.incoming_port == 5432
        assert stream.forwarding_host == "postgres.internal"


class TestStreamBusinessLogic:
    """Test Stream business logic and use cases."""

    def test_ssl_termination_with_certificate(self):
        """Test stream with SSL termination."""
        stream = Stream(
            incoming_port=443,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
            certificate_id=10,
        )

        assert stream.certificate_id == 10
        assert stream.incoming_port == 443

    def test_dns_forwarding_use_case(self):
        """Test typical DNS forwarding configuration."""
        stream = Stream(
            incoming_port=53,
            forwarding_host="dns-server.internal",
            forwarding_port=53,
            tcp_forwarding=True,
            udp_forwarding=True,  # DNS uses both TCP and UDP
        )

        assert stream.incoming_port == 53
        assert stream.tcp_forwarding is True
        assert stream.udp_forwarding is True

    def test_database_forwarding_use_case(self):
        """Test typical database forwarding configuration."""
        stream = Stream(
            incoming_port=3306,
            forwarding_host="mysql.backend.internal",
            forwarding_port=3306,
            tcp_forwarding=True,
            udp_forwarding=False,  # MySQL uses TCP only
        )

        assert stream.incoming_port == 3306
        assert stream.tcp_forwarding is True
        assert stream.udp_forwarding is False

    def test_custom_port_mapping(self):
        """Test stream with different incoming and forwarding ports."""
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert stream.incoming_port != stream.forwarding_port
        assert stream.incoming_port == 8080
        assert stream.forwarding_port == 80

    def test_timestamps_can_be_set(self):
        """Test that created_on and modified_on can be set."""
        now = datetime.now(UTC)
        stream = Stream(
            incoming_port=8080,
            forwarding_host="backend.internal",
            forwarding_port=80,
            tcp_forwarding=True,
            udp_forwarding=False,
            created_on=now,
            modified_on=now,
        )

        assert stream.created_on == now
        assert stream.modified_on == now
