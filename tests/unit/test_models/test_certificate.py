"""
Unit tests for Certificate Pydantic model.

Tests cover:
- Model validation and field types
- Required vs optional fields
- Provider-specific validation (letsencrypt vs custom)
- Serialization/deserialization
- Edge cases and boundary conditions
"""

import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from npm_mcp.models.certificate import Certificate


class TestCertificateValidation:
    """Test Certificate model validation and field types."""

    def test_create_certificate_with_minimal_letsencrypt_fields(self):
        """Test creating a Let's Encrypt certificate with minimal fields."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="My Certificate",
            domain_names=["example.com"],
            meta={
                "letsencrypt_email": "admin@example.com",
            },
        )

        assert cert.provider == "letsencrypt"
        assert cert.nice_name == "My Certificate"
        assert cert.domain_names == ["example.com"]

    def test_create_certificate_with_minimal_custom_fields(self):
        """Test creating a custom certificate with minimal fields."""
        cert = Certificate(
            provider="custom",
            nice_name="Custom SSL Cert",
            domain_names=["*.example.com"],
        )

        assert cert.provider == "custom"
        assert cert.domain_names == ["*.example.com"]

    def test_create_certificate_with_all_fields(self):
        """Test creating a Certificate with all fields populated."""
        expires_on = datetime.now(timezone.utc)
        cert = Certificate(
            id=1,
            created_on=datetime.now(timezone.utc),
            modified_on=datetime.now(timezone.utc),
            provider="letsencrypt",
            nice_name="Production Certificate",
            domain_names=["example.com", "www.example.com", "api.example.com"],
            expires_on=expires_on,
            meta={
                "letsencrypt_email": "admin@example.com",
                "dns_challenge": True,
                "dns_provider": "cloudflare",
            },
        )

        assert cert.id == 1
        assert cert.provider == "letsencrypt"
        assert len(cert.domain_names) == 3
        assert cert.expires_on == expires_on
        assert cert.meta["dns_challenge"] is True

    def test_provider_must_be_valid(self):
        """Test that provider must be 'letsencrypt' or 'custom'."""
        with pytest.raises(ValidationError) as exc_info:
            Certificate(
                provider="invalid_provider",
                nice_name="Test Cert",
                domain_names=["example.com"],
            )

        assert "provider" in str(exc_info.value)

    def test_domain_names_must_be_list(self):
        """Test that domain_names must be a list."""
        with pytest.raises(ValidationError) as exc_info:
            Certificate(
                provider="letsencrypt",
                nice_name="Test Cert",
                domain_names="example.com",  # Should be a list
            )

        assert "domain_names" in str(exc_info.value)

    def test_domain_names_cannot_be_empty(self):
        """Test that domain_names cannot be an empty list."""
        with pytest.raises(ValidationError) as exc_info:
            Certificate(
                provider="letsencrypt",
                nice_name="Test Cert",
                domain_names=[],
            )

        assert "domain_names" in str(exc_info.value)

    def test_nice_name_is_required(self):
        """Test that nice_name is required."""
        with pytest.raises(ValidationError) as exc_info:
            Certificate(
                provider="letsencrypt",
                domain_names=["example.com"],
            )

        assert "nice_name" in str(exc_info.value)


class TestCertificateMultipleDomains:
    """Test Certificate support for multiple domains."""

    def test_single_domain(self):
        """Test certificate with single domain."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Single Domain",
            domain_names=["example.com"],
        )

        assert len(cert.domain_names) == 1

    def test_multiple_domains(self):
        """Test certificate with multiple domains."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Multi Domain",
            domain_names=[
                "example.com",
                "www.example.com",
                "api.example.com",
                "admin.example.com",
            ],
        )

        assert len(cert.domain_names) == 4

    def test_wildcard_domain(self):
        """Test certificate with wildcard domain."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Wildcard Cert",
            domain_names=["*.example.com", "example.com"],
        )

        assert "*.example.com" in cert.domain_names
        assert "example.com" in cert.domain_names

    def test_maximum_100_domains(self):
        """Test certificate with up to 100 domains (NPM limit)."""
        domains = [f"subdomain{i}.example.com" for i in range(100)]
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Max Domains",
            domain_names=domains,
        )

        assert len(cert.domain_names) == 100

    def test_exceeding_100_domains_fails(self):
        """Test that more than 100 domains is rejected."""
        domains = [f"subdomain{i}.example.com" for i in range(101)]

        with pytest.raises(ValidationError) as exc_info:
            Certificate(
                provider="letsencrypt",
                nice_name="Too Many Domains",
                domain_names=domains,
            )

        assert "domain_names" in str(exc_info.value)


class TestCertificateOptionalFields:
    """Test Certificate optional fields and defaults."""

    def test_id_defaults_to_none(self):
        """Test that id is optional and defaults to None."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Test",
            domain_names=["example.com"],
        )

        assert cert.id is None

    def test_expires_on_defaults_to_none(self):
        """Test that expires_on is optional and defaults to None."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Test",
            domain_names=["example.com"],
        )

        assert cert.expires_on is None

    def test_meta_defaults_to_empty_dict(self):
        """Test that meta defaults to empty dict."""
        cert = Certificate(
            provider="custom",
            nice_name="Test",
            domain_names=["example.com"],
        )

        assert cert.meta == {}


class TestCertificateSerialization:
    """Test Certificate serialization and deserialization."""

    def test_model_dump_includes_all_fields(self):
        """Test that model_dump() includes all fields."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Test Cert",
            domain_names=["example.com"],
        )

        data = cert.model_dump()

        assert "provider" in data
        assert "nice_name" in data
        assert "domain_names" in data

    def test_model_dump_json_serializable(self):
        """Test that model can be serialized to JSON."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Test Cert",
            domain_names=["example.com", "www.example.com"],
        )

        json_str = cert.model_dump_json()
        data = json.loads(json_str)

        assert data["provider"] == "letsencrypt"
        assert len(data["domain_names"]) == 2

    def test_model_validate_from_dict(self):
        """Test creating Certificate from dict (API response simulation)."""
        api_response = {
            "id": 1,
            "provider": "letsencrypt",
            "nice_name": "Production SSL",
            "domain_names": ["example.com", "www.example.com"],
            "expires_on": "2025-12-31T23:59:59Z",
            "meta": {
                "letsencrypt_email": "admin@example.com",
            },
        }

        cert = Certificate.model_validate(api_response)

        assert cert.id == 1
        assert cert.provider == "letsencrypt"
        assert len(cert.domain_names) == 2

    def test_model_validate_from_json_string(self):
        """Test creating Certificate from JSON string."""
        json_str = json.dumps({
            "provider": "custom",
            "nice_name": "Custom Certificate",
            "domain_names": ["secure.example.com"],
        })

        cert = Certificate.model_validate_json(json_str)

        assert cert.provider == "custom"
        assert cert.nice_name == "Custom Certificate"


class TestCertificateBusinessLogic:
    """Test Certificate business logic and use cases."""

    def test_letsencrypt_with_email_in_meta(self):
        """Test Let's Encrypt certificate stores email in meta."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="LE Cert",
            domain_names=["example.com"],
            meta={"letsencrypt_email": "admin@example.com"},
        )

        assert cert.meta["letsencrypt_email"] == "admin@example.com"

    def test_letsencrypt_with_dns_challenge(self):
        """Test Let's Encrypt certificate with DNS challenge."""
        cert = Certificate(
            provider="letsencrypt",
            nice_name="DNS Challenge Cert",
            domain_names=["*.example.com"],
            meta={
                "letsencrypt_email": "admin@example.com",
                "dns_challenge": True,
                "dns_provider": "cloudflare",
                "dns_provider_credentials": "encrypted_token",
            },
        )

        assert cert.meta["dns_challenge"] is True
        assert cert.meta["dns_provider"] == "cloudflare"

    def test_custom_certificate_metadata(self):
        """Test custom certificate can store arbitrary metadata."""
        cert = Certificate(
            provider="custom",
            nice_name="Custom Cert",
            domain_names=["example.com"],
            meta={
                "issuer": "DigiCert",
                "key_type": "RSA-2048",
                "uploaded_by": "admin",
            },
        )

        assert cert.meta["issuer"] == "DigiCert"
        assert cert.meta["key_type"] == "RSA-2048"

    def test_expires_on_in_future(self):
        """Test certificate with expiration in the future."""
        future_date = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Future Expiry",
            domain_names=["example.com"],
            expires_on=future_date,
        )

        assert cert.expires_on > datetime.now(timezone.utc)

    def test_timestamps_can_be_set(self):
        """Test that created_on and modified_on can be set."""
        now = datetime.now(timezone.utc)
        cert = Certificate(
            provider="letsencrypt",
            nice_name="Test",
            domain_names=["example.com"],
            created_on=now,
            modified_on=now,
        )

        assert cert.created_on == now
        assert cert.modified_on == now
