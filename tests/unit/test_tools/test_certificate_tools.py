"""
Comprehensive test suite for Certificate Management MCP Tools.

This module tests all certificate management tools following TDD methodology:
- npm_list_certificates
- npm_manage_certificate
- npm_validate_certificate

Test Coverage:
- Happy path scenarios
- Edge cases and boundary conditions
- Error handling
- Parameter validation
- Integration with InstanceManager and NPM client
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

# Test fixtures and data


@pytest.fixture
def mock_server_context():
    """Create a mock ServerContext for testing."""
    context = MagicMock()
    context.logger = MagicMock()
    context.instance_manager = MagicMock()
    context.config = MagicMock()
    return context


@pytest.fixture
def mock_mcp_context(mock_server_context):
    """Create a mock MCP Context for testing."""
    ctx = MagicMock()
    ctx.request_context = MagicMock()
    ctx.request_context.lifespan_context = mock_server_context
    return ctx


@pytest.fixture
def sample_certificate_data():
    """Sample certificate data for testing."""
    return {
        "id": 5,
        "provider": "letsencrypt",
        "nice_name": "Example Certificate",
        "domain_names": ["example.com", "www.example.com"],
        "expires_on": (datetime.now() + timedelta(days=60)).isoformat(),
        "created_on": datetime.now().isoformat(),
        "modified_on": datetime.now().isoformat(),
        "meta": {
            "letsencrypt_email": "admin@example.com",
            "letsencrypt_agree": True,
            "dns_challenge": False,
        },
    }


@pytest.fixture
def sample_expiring_certificate():
    """Sample certificate expiring soon."""
    return {
        "id": 10,
        "provider": "letsencrypt",
        "nice_name": "Expiring Soon",
        "domain_names": ["old.example.com"],
        "expires_on": (datetime.now() + timedelta(days=15)).isoformat(),
        "created_on": datetime.now().isoformat(),
        "meta": {},
    }


# ============================================================================
# Tests for npm_list_certificates
# ============================================================================


class TestListCertificates:
    """Test suite for npm_list_certificates tool."""

    @pytest.mark.asyncio
    async def test_list_all_certificates(
        self, mock_mcp_context, mock_server_context, sample_certificate_data
    ):
        """Test listing all certificates without filters."""
        from npm_mcp.tools.certificate import npm_list_certificates

        # Setup mock client
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_certificate_data])
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_certificates(mock_mcp_context)

        # Verify
        assert result["success"] is True
        assert len(result["certificates"]) == 1
        assert result["total"] == 1
        assert result["certificates"][0]["id"] == 5
        assert result["certificates"][0]["nice_name"] == "Example Certificate"
        mock_client.get.assert_called_once_with("/api/nginx/certificates")

    @pytest.mark.asyncio
    async def test_list_certificates_expiring_soon(
        self,
        mock_mcp_context,
        mock_server_context,
        sample_certificate_data,
        sample_expiring_certificate,
    ):
        """Test filtering certificates expiring in < 30 days."""
        from npm_mcp.tools.certificate import npm_list_certificates

        # Setup mock client
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(
            return_value=[sample_certificate_data, sample_expiring_certificate]
        )
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_certificates(
            mock_mcp_context, expiring_soon=True, days_threshold=30
        )

        # Verify
        assert result["success"] is True
        assert result["total"] == 2  # Total before filter
        assert len(result["certificates"]) == 1  # Only expiring cert
        assert result["certificates"][0]["id"] == 10
        assert "expiring_soon_count" in result
        assert result["expiring_soon_count"] == 1

    @pytest.mark.asyncio
    async def test_list_certificates_by_provider(
        self, mock_mcp_context, mock_server_context, sample_certificate_data
    ):
        """Test filtering certificates by provider."""
        from npm_mcp.tools.certificate import npm_list_certificates

        custom_cert = sample_certificate_data.copy()
        custom_cert["id"] = 6
        custom_cert["provider"] = "custom"

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(
            return_value=[sample_certificate_data, custom_cert]
        )
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_certificates(mock_mcp_context, provider="letsencrypt")

        # Verify
        assert result["success"] is True
        assert len(result["certificates"]) == 1
        assert result["certificates"][0]["provider"] == "letsencrypt"

    @pytest.mark.asyncio
    async def test_list_certificates_by_domain_filter(
        self, mock_mcp_context, mock_server_context, sample_certificate_data
    ):
        """Test filtering certificates by domain name."""
        from npm_mcp.tools.certificate import npm_list_certificates

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_certificate_data])
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_certificates(
            mock_mcp_context, domain_filter="example.com"
        )

        # Verify
        assert result["success"] is True
        assert len(result["certificates"]) == 1
        assert "example.com" in result["certificates"][0]["domain_names"]

    @pytest.mark.asyncio
    async def test_list_certificates_empty_result(
        self, mock_mcp_context, mock_server_context
    ):
        """Test listing certificates when none exist."""
        from npm_mcp.tools.certificate import npm_list_certificates

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[])
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_certificates(mock_mcp_context)

        # Verify
        assert result["success"] is True
        assert result["certificates"] == []
        assert result["total"] == 0

    @pytest.mark.asyncio
    async def test_list_certificates_with_specific_instance(
        self, mock_mcp_context, mock_server_context, sample_certificate_data
    ):
        """Test listing certificates from a specific instance."""
        from npm_mcp.tools.certificate import npm_list_certificates

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_certificate_data])
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_certificates(mock_mcp_context, instance_name="production")

        # Verify
        assert result["success"] is True
        mock_server_context.instance_manager.get_client.assert_called_once_with(
            "production"
        )

    @pytest.mark.asyncio
    async def test_list_certificates_api_error(
        self, mock_mcp_context, mock_server_context
    ):
        """Test handling API errors when listing certificates."""
        from npm_mcp.tools.certificate import npm_list_certificates

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=Exception("API connection failed"))
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_certificates(mock_mcp_context)

        # Verify
        assert result["success"] is False
        assert "error" in result
        assert "API connection failed" in result["error"]


# ============================================================================
# Tests for npm_manage_certificate
# ============================================================================


class TestManageCertificateCreate:
    """Test suite for npm_manage_certificate create operations."""

    @pytest.mark.asyncio
    async def test_create_letsencrypt_certificate_http_challenge(
        self, mock_mcp_context, mock_server_context, sample_certificate_data
    ):
        """Test creating Let's Encrypt certificate with HTTP challenge."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=sample_certificate_data)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context,
            operation="create",
            provider="letsencrypt",
            nice_name="Example Certificate",
            domain_names=["example.com", "www.example.com"],
            letsencrypt_email="admin@example.com",
            letsencrypt_agree_tos=True,
            dns_challenge=False,
        )

        # Verify
        assert result["success"] is True
        assert result["operation"] == "create"
        assert result["certificate"]["provider"] == "letsencrypt"
        assert result["certificate"]["domain_names"] == [
            "example.com",
            "www.example.com",
        ]
        mock_client.post.assert_called_once()
        call_args = mock_client.post.call_args
        assert call_args[0][0] == "/api/nginx/certificates"
        assert call_args[1]["json"]["provider"] == "letsencrypt"

    @pytest.mark.asyncio
    async def test_create_letsencrypt_certificate_dns_challenge(
        self, mock_mcp_context, mock_server_context
    ):
        """Test creating Let's Encrypt wildcard certificate with DNS challenge."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        cert_data = {
            "id": 7,
            "provider": "letsencrypt",
            "nice_name": "Wildcard Cert",
            "domain_names": ["*.example.com", "example.com"],
            "meta": {
                "dns_challenge": True,
                "dns_provider": "cloudflare",
            },
        }

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=cert_data)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context,
            operation="create",
            provider="letsencrypt",
            nice_name="Wildcard Cert",
            domain_names=["*.example.com", "example.com"],
            letsencrypt_email="admin@example.com",
            letsencrypt_agree_tos=True,
            dns_challenge=True,
            dns_provider="cloudflare",
            dns_credentials='{"api_token": "test_token"}',
            propagation_seconds=60,
        )

        # Verify
        assert result["success"] is True
        assert result["certificate"]["domain_names"][0] == "*.example.com"
        call_args = mock_client.post.call_args[1]["json"]
        assert call_args["meta"]["dns_challenge"] is True
        assert call_args["meta"]["dns_provider"] == "cloudflare"

    @pytest.mark.asyncio
    async def test_create_custom_certificate(
        self, mock_mcp_context, mock_server_context
    ):
        """Test creating a custom uploaded certificate."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        cert_data = {
            "id": 8,
            "provider": "custom",
            "nice_name": "Custom Cert",
            "domain_names": ["secure.example.com"],
        }

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=cert_data)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context,
            operation="create",
            provider="custom",
            nice_name="Custom Cert",
            domain_names=["secure.example.com"],
            custom_certificate="-----BEGIN CERTIFICATE-----\ntest\n-----END CERTIFICATE-----",
            custom_certificate_key="-----BEGIN PRIVATE KEY-----\ntest\n-----END PRIVATE KEY-----",
        )

        # Verify
        assert result["success"] is True
        assert result["certificate"]["provider"] == "custom"
        call_args = mock_client.post.call_args[1]["json"]
        assert call_args["provider"] == "custom"
        assert "certificate" in call_args
        assert "certificate_key" in call_args

    @pytest.mark.asyncio
    async def test_create_certificate_missing_required_params(
        self, mock_mcp_context, mock_server_context
    ):
        """Test creating certificate with missing required parameters."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        # Execute - missing domain_names
        result = await npm_manage_certificate(
            mock_mcp_context,
            operation="create",
            provider="letsencrypt",
            nice_name="Test Cert",
        )

        # Verify
        assert result["success"] is False
        assert "error" in result
        assert "domain_names" in result["error"].lower() or "required" in result[
            "error"
        ].lower()

    @pytest.mark.asyncio
    async def test_create_certificate_invalid_provider(
        self, mock_mcp_context, mock_server_context
    ):
        """Test creating certificate with invalid provider."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context,
            operation="create",
            provider="invalid_provider",
            nice_name="Test Cert",
            domain_names=["test.example.com"],
        )

        # Verify
        assert result["success"] is False
        assert "error" in result


class TestManageCertificateUpdate:
    """Test suite for npm_manage_certificate update operations."""

    @pytest.mark.asyncio
    async def test_update_certificate_basic(
        self, mock_mcp_context, mock_server_context, sample_certificate_data
    ):
        """Test updating a certificate's basic properties."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        updated_cert = sample_certificate_data.copy()
        updated_cert["nice_name"] = "Updated Certificate Name"

        mock_client = AsyncMock()
        mock_client.put = AsyncMock(return_value=updated_cert)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context,
            operation="update",
            cert_id=5,
            nice_name="Updated Certificate Name",
        )

        # Verify
        assert result["success"] is True
        assert result["operation"] == "update"
        assert result["certificate"]["nice_name"] == "Updated Certificate Name"
        mock_client.put.assert_called_once_with(
            "/api/nginx/certificates/5", json={"nice_name": "Updated Certificate Name"}
        )

    @pytest.mark.asyncio
    async def test_update_certificate_domain_names(
        self, mock_mcp_context, mock_server_context, sample_certificate_data
    ):
        """Test updating certificate domain names."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        updated_cert = sample_certificate_data.copy()
        updated_cert["domain_names"] = ["example.com", "www.example.com", "api.example.com"]

        mock_client = AsyncMock()
        mock_client.put = AsyncMock(return_value=updated_cert)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context,
            operation="update",
            cert_id=5,
            domain_names=["example.com", "www.example.com", "api.example.com"],
        )

        # Verify
        assert result["success"] is True
        assert len(result["certificate"]["domain_names"]) == 3

    @pytest.mark.asyncio
    async def test_update_certificate_missing_cert_id(
        self, mock_mcp_context, mock_server_context
    ):
        """Test updating certificate without providing cert_id."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context, operation="update", nice_name="Updated Name"
        )

        # Verify
        assert result["success"] is False
        assert "cert_id" in result["error"].lower() or "required" in result[
            "error"
        ].lower()


class TestManageCertificateRenew:
    """Test suite for npm_manage_certificate renew operations."""

    @pytest.mark.asyncio
    async def test_renew_certificate(
        self, mock_mcp_context, mock_server_context, sample_certificate_data
    ):
        """Test renewing a Let's Encrypt certificate."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        renewed_cert = sample_certificate_data.copy()
        renewed_cert["expires_on"] = (datetime.now() + timedelta(days=90)).isoformat()

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=renewed_cert)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context, operation="renew", cert_id=5
        )

        # Verify
        assert result["success"] is True
        assert result["operation"] == "renew"
        assert result["certificate"]["id"] == 5
        mock_client.post.assert_called_once_with("/api/nginx/certificates/5/renew")

    @pytest.mark.asyncio
    async def test_renew_certificate_missing_cert_id(
        self, mock_mcp_context, mock_server_context
    ):
        """Test renewing certificate without providing cert_id."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        # Execute
        result = await npm_manage_certificate(mock_mcp_context, operation="renew")

        # Verify
        assert result["success"] is False
        assert "cert_id" in result["error"].lower() or "required" in result[
            "error"
        ].lower()


class TestManageCertificateDelete:
    """Test suite for npm_manage_certificate delete operations."""

    @pytest.mark.asyncio
    async def test_delete_certificate(
        self, mock_mcp_context, mock_server_context
    ):
        """Test deleting a certificate."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        mock_client = AsyncMock()
        mock_client.delete = AsyncMock(return_value={"success": True})
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context, operation="delete", cert_id=5
        )

        # Verify
        assert result["success"] is True
        assert result["operation"] == "delete"
        assert result["cert_id"] == 5
        mock_client.delete.assert_called_once_with("/api/nginx/certificates/5")

    @pytest.mark.asyncio
    async def test_delete_certificate_missing_cert_id(
        self, mock_mcp_context, mock_server_context
    ):
        """Test deleting certificate without providing cert_id."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        # Execute
        result = await npm_manage_certificate(mock_mcp_context, operation="delete")

        # Verify
        assert result["success"] is False
        assert "cert_id" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_invalid_operation(self, mock_mcp_context, mock_server_context):
        """Test npm_manage_certificate with invalid operation."""
        from npm_mcp.tools.certificate import npm_manage_certificate

        # Execute
        result = await npm_manage_certificate(
            mock_mcp_context, operation="invalid_op", cert_id=5
        )

        # Verify
        assert result["success"] is False
        assert "operation" in result["error"].lower() or "invalid" in result[
            "error"
        ].lower()


# ============================================================================
# Tests for npm_validate_certificate
# ============================================================================


class TestValidateCertificate:
    """Test suite for npm_validate_certificate tool."""

    @pytest.mark.asyncio
    async def test_validate_certificate_valid_config(
        self, mock_mcp_context, mock_server_context
    ):
        """Test validating a valid certificate configuration."""
        from npm_mcp.tools.certificate import npm_validate_certificate

        validation_result = {
            "valid": True,
            "validation_results": [
                {
                    "check": "domain_syntax",
                    "status": "passed",
                    "message": "All domain names are syntactically valid",
                },
                {
                    "check": "dns_records",
                    "status": "passed",
                    "message": "DNS A records found for all domains",
                },
            ],
            "warnings": [],
            "errors": [],
        }

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=validation_result)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_validate_certificate(
            mock_mcp_context,
            provider="letsencrypt",
            domain_names=["example.com", "www.example.com"],
            letsencrypt_email="admin@example.com",
        )

        # Verify
        assert result["success"] is True
        assert result["valid"] is True
        assert len(result["validation_results"]) >= 2

    @pytest.mark.asyncio
    async def test_validate_certificate_invalid_domain(
        self, mock_mcp_context, mock_server_context
    ):
        """Test validating certificate with invalid domain."""
        from npm_mcp.tools.certificate import npm_validate_certificate

        validation_result = {
            "valid": False,
            "validation_results": [
                {
                    "check": "domain_syntax",
                    "status": "failed",
                    "message": "Invalid domain syntax",
                }
            ],
            "warnings": [],
            "errors": ["Invalid domain syntax"],
        }

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=validation_result)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_validate_certificate(
            mock_mcp_context,
            provider="letsencrypt",
            domain_names=["invalid..domain"],
            letsencrypt_email="admin@example.com",
        )

        # Verify
        assert result["success"] is True  # Tool succeeded
        assert result["valid"] is False  # But validation failed
        assert len(result["errors"]) > 0

    @pytest.mark.asyncio
    async def test_validate_certificate_wildcard_dns_challenge_warning(
        self, mock_mcp_context, mock_server_context
    ):
        """Test validation warns about wildcard requiring DNS challenge."""
        from npm_mcp.tools.certificate import npm_validate_certificate

        validation_result = {
            "valid": True,
            "validation_results": [],
            "warnings": ["Wildcard certificates require DNS challenge"],
            "errors": [],
        }

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=validation_result)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_validate_certificate(
            mock_mcp_context,
            provider="letsencrypt",
            domain_names=["*.example.com"],
            letsencrypt_email="admin@example.com",
            dns_challenge=False,  # This should trigger warning
        )

        # Verify
        assert result["success"] is True
        assert len(result["warnings"]) > 0

    @pytest.mark.asyncio
    async def test_validate_certificate_missing_required_params(
        self, mock_mcp_context, mock_server_context
    ):
        """Test validation with missing required parameters."""
        from npm_mcp.tools.certificate import npm_validate_certificate

        # Execute
        result = await npm_validate_certificate(
            mock_mcp_context, provider="letsencrypt"
        )

        # Verify
        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_validate_certificate_api_error(
        self, mock_mcp_context, mock_server_context
    ):
        """Test handling API errors during validation (graceful degradation)."""
        from npm_mcp.tools.certificate import npm_validate_certificate

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(side_effect=Exception("API error"))
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_validate_certificate(
            mock_mcp_context,
            provider="letsencrypt",
            domain_names=["example.com"],
            letsencrypt_email="admin@example.com",
        )

        # Verify - should gracefully handle validation endpoint failures
        assert result["success"] is True  # Tool succeeded
        assert result["valid"] is True  # No errors found (graceful degradation)
        assert len(result["validation_results"]) > 0  # Basic validation provided
        assert "basic_validation" in result["validation_results"][0]["check"]


# ============================================================================
# Tool Registration Tests
# ============================================================================


def test_certificate_tools_registration():
    """Test that all certificate tools can be registered with FastMCP."""
    from npm_mcp.tools.certificate import register_certificate_tools
    from unittest.mock import MagicMock

    # Create mock FastMCP server
    mock_server = MagicMock()
    mock_server.tool = MagicMock(return_value=lambda f: f)

    # Register tools
    register_certificate_tools(mock_server)

    # Verify tool decorator was called 3 times (3 tools)
    assert mock_server.tool.call_count == 3
