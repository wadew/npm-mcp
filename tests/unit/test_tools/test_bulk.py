"""
Unit tests for bulk operation MCP tools.

Tests for:
- renew_certificates bulk operation
- toggle_hosts bulk operation
- delete_resources bulk operation

All tests follow TDD methodology (RED-GREEN-REFACTOR).
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
from mcp.server.fastmcp import Context

from npm_mcp.models.bulk import (
    ItemStatus,
    OperationType,
    ResourceType,
)

# Import the functions we're going to test (will fail initially - RED phase)
from npm_mcp.tools.bulk import (
    delete_resources,
    export_config,
    import_config,
    renew_certificates,
    toggle_hosts,
)


@pytest.fixture
def mock_context() -> Context:
    """Create a mock MCP Context for testing."""
    ctx = MagicMock(spec=Context)

    # Create mock server context with all required attributes
    server_ctx = MagicMock()
    server_ctx.logger = MagicMock()
    server_ctx.instance_manager = MagicMock()

    # Mock get_client to return a mock NPM client
    mock_client = AsyncMock()
    server_ctx.instance_manager.get_client = AsyncMock(return_value=mock_client)

    # Attach server context to MCP context
    ctx.request_context = MagicMock()
    ctx.request_context.lifespan_context = server_ctx

    return ctx


class TestRenewCertificates:
    """Tests for renew_certificates bulk operation."""

    @pytest.mark.asyncio
    async def test_renew_multiple_certificates_success(self, mock_context: Context) -> None:
        """Test successful renewal of multiple certificates."""
        # Setup: Mock NPM API to return 3 expiring certificates
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Mock list certificates response (3 expiring certs)
        tomorrow = datetime.now(UTC) + timedelta(days=1)
        [
            {
                "id": 1,
                "nice_name": "Cert 1",
                "expires_on": tomorrow.isoformat(),
                "domain_names": ["example1.com"],
            },
            {
                "id": 2,
                "nice_name": "Cert 2",
                "expires_on": tomorrow.isoformat(),
                "domain_names": ["example2.com"],
            },
            {
                "id": 3,
                "nice_name": "Cert 3",
                "expires_on": tomorrow.isoformat(),
                "domain_names": ["example3.com"],
            },
        ]

        # Mock renew responses (successful renewals)
        mock_client.post.side_effect = [
            {"id": 1, "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat()},
            {"id": 2, "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat()},
            {"id": 3, "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat()},
        ]

        # Execute: Renew certificates with explicit IDs
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=[1, 2, 3],
        )

        # Verify: All certificates renewed successfully
        assert result["success"] is True
        assert result["operation"] == OperationType.RENEW_CERTIFICATES.value

        bulk_result = result["result"]
        assert bulk_result["total_items"] == 3
        assert bulk_result["successful"] == 3
        assert bulk_result["failed"] == 0
        assert bulk_result["dry_run"] is False

        # Verify each item result
        item_results = bulk_result["results"]
        assert len(item_results) == 3
        for i, item in enumerate(item_results, start=1):
            assert item["resource_id"] == i
            assert item["resource_type"] == ResourceType.CERTIFICATES.value
            assert item["action"] == "renew"
            assert item["status"] == ItemStatus.SUCCESS.value

    @pytest.mark.asyncio
    async def test_renew_with_expiring_filter(self, mock_context: Context) -> None:
        """Test renewal with expiring_within_days filter."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock certificates - 2 expiring soon, 1 not expiring
        tomorrow = datetime.now(UTC) + timedelta(days=1)
        far_future = datetime.now(UTC) + timedelta(days=60)

        certificates = [
            {"id": 1, "expires_on": tomorrow.isoformat()},
            {"id": 2, "expires_on": tomorrow.isoformat()},
            {"id": 3, "expires_on": far_future.isoformat()},  # Not expiring
        ]

        mock_client.get.return_value = certificates
        mock_client.post.side_effect = [
            {"id": 1, "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat()},
            {"id": 2, "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat()},
        ]

        # Execute: Renew certificates expiring within 30 days
        result = await renew_certificates(
            ctx=mock_context,
            expiring_within_days=30,
        )

        # Verify: Only 2 expiring certificates renewed
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 2
        assert bulk_result["successful"] == 2
        assert bulk_result["failed"] == 0

    @pytest.mark.asyncio
    async def test_renew_mixed_success_and_failure(self, mock_context: Context) -> None:
        """Test renewal with some successes and some failures."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock renewal responses - 2 succeed, 1 fails
        mock_client.post.side_effect = [
            {"id": 1, "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat()},
            Exception("DNS validation failed"),  # Cert 2 fails
            {"id": 3, "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat()},
        ]

        # Execute: Renew certificates (continue_on_error defaults to True)
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=[1, 2, 3],
        )

        # Verify: 2 succeeded, 1 failed
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 3
        assert bulk_result["successful"] == 2
        assert bulk_result["failed"] == 1
        assert bulk_result["status"] == "partial"  # Partial success

        # Verify error details
        error_items = [
            item for item in bulk_result["results"] if item["status"] == ItemStatus.ERROR.value
        ]
        assert len(error_items) == 1
        assert error_items[0]["resource_id"] == 2
        assert "DNS validation failed" in error_items[0]["error"]

    @pytest.mark.asyncio
    async def test_renew_dry_run_mode(self, mock_context: Context) -> None:
        """Test renewal in dry-run mode (preview only)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Execute: Renew in dry-run mode
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=[1, 2],
            dry_run=True,
        )

        # Verify: No actual renewal happened
        mock_client.post.assert_not_called()

        # Verify: Preview results returned
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["dry_run"] is True
        assert bulk_result["total_items"] == 2

        # All items should be SKIPPED in dry-run
        for item in bulk_result["results"]:
            assert item["status"] == ItemStatus.SKIPPED.value
            assert item["action"] == "preview"

    @pytest.mark.asyncio
    async def test_renew_empty_certificate_list(self, mock_context: Context) -> None:
        """Test renewal with empty certificate list."""
        # Execute: Renew with no certificates
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=[],
        )

        # Verify: Empty result
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 0
        assert bulk_result["successful"] == 0
        assert bulk_result["failed"] == 0
        assert len(bulk_result["results"]) == 0

    @pytest.mark.asyncio
    async def test_renew_single_certificate(self, mock_context: Context) -> None:
        """Test renewal of single certificate."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful renewal
        mock_client.post.return_value = {
            "id": 1,
            "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat(),
        }

        # Execute: Renew single certificate
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=[1],
        )

        # Verify: Single certificate renewed
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 1
        assert bulk_result["successful"] == 1

    @pytest.mark.asyncio
    async def test_renew_respects_batch_size(self, mock_context: Context) -> None:
        """Test that renewal respects batch_size for concurrent processing."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock 10 certificates
        mock_client.post.side_effect = [
            {"id": i, "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat()}
            for i in range(1, 11)
        ]

        # Execute: Renew with batch_size=3
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=list(range(1, 11)),
            batch_size=3,
        )

        # Verify: All 10 processed successfully
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 10
        assert bulk_result["successful"] == 10

        # Note: Actual batching behavior is tested in BatchProcessor tests
        # Here we just verify the parameter is accepted and results are correct

    @pytest.mark.asyncio
    async def test_renew_with_instance_name(self, mock_context: Context) -> None:
        """Test renewal with specific instance name."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful renewal
        mock_client.post.return_value = {
            "id": 1,
            "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat(),
        }

        # Execute: Renew on specific instance
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=[1],
            instance_name="production",
        )

        # Verify: Correct instance used
        server_ctx.instance_manager.get_client.assert_called_with("production")

        # Verify: Instance name in result
        bulk_result = result["result"]
        assert bulk_result["instance_name"] == "production"

    @pytest.mark.asyncio
    async def test_renew_certificate_not_found(self, mock_context: Context) -> None:
        """Test renewal when certificate doesn't exist."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock 404 error
        mock_client.post.side_effect = Exception("Certificate not found")

        # Execute: Attempt to renew non-existent certificate
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=[999],
        )

        # Verify: Error captured in result
        assert result["success"] is True  # Tool succeeded, but operation failed
        bulk_result = result["result"]
        assert bulk_result["successful"] == 0
        assert bulk_result["failed"] == 1

        error_item = bulk_result["results"][0]
        assert error_item["status"] == ItemStatus.ERROR.value
        assert "not found" in error_item["error"].lower()

    @pytest.mark.asyncio
    async def test_renew_requires_cert_ids_or_filter(self, mock_context: Context) -> None:
        """Test that renewal requires either cert_ids or a filter."""
        # Execute: Renew with neither cert_ids nor filter
        result = await renew_certificates(
            ctx=mock_context,
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "cert_ids or expiring_within_days" in result["error"]

    @pytest.mark.asyncio
    async def test_renew_duration_tracking(self, mock_context: Context) -> None:
        """Test that renewal tracks duration correctly."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful renewal
        mock_client.post.return_value = {
            "id": 1,
            "expires_on": (datetime.now(UTC) + timedelta(days=90)).isoformat(),
        }

        # Execute: Renew certificate
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=[1],
        )

        # Verify: Duration is tracked and non-negative
        bulk_result = result["result"]
        assert "duration_seconds" in bulk_result
        assert bulk_result["duration_seconds"] >= 0.0
        assert isinstance(bulk_result["duration_seconds"], float)

    @pytest.mark.asyncio
    async def test_renew_unexpected_exception(self, mock_context: Context) -> None:
        """Test renew_certificates handles unexpected exceptions gracefully."""
        from npm_mcp.tools.bulk import renew_certificates

        server_ctx = mock_context.request_context.lifespan_context

        # Setup: Mock get_client to raise an unexpected exception
        server_ctx.instance_manager.get_client.side_effect = RuntimeError("Unexpected API error")

        # Execute: Attempt to renew with cert_ids
        result = await renew_certificates(
            ctx=mock_context,
            cert_ids=[1, 2],
        )

        # Verify: Error is caught and returned
        assert result["success"] is False
        assert "Unexpected API error" in result["error"]


class TestToggleHosts:
    """Tests for toggle_hosts bulk operation."""

    @pytest.mark.asyncio
    async def test_bulk_enable_multiple_hosts(self, mock_context: Context) -> None:
        """Test enabling multiple proxy hosts."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful enable operations
        mock_client.put.side_effect = [
            {"id": 1, "enabled": True},
            {"id": 2, "enabled": True},
            {"id": 3, "enabled": True},
        ]

        # Execute: Enable 3 hosts
        result = await toggle_hosts(
            ctx=mock_context,
            host_ids=[1, 2, 3],
            action="enable",
        )

        # Verify: All hosts enabled
        assert result["success"] is True
        assert result["operation"] == OperationType.TOGGLE_HOSTS.value

        bulk_result = result["result"]
        assert bulk_result["total_items"] == 3
        assert bulk_result["successful"] == 3
        assert bulk_result["failed"] == 0

        # Verify each item result
        for i, item in enumerate(bulk_result["results"], start=1):
            assert item["resource_id"] == i
            assert item["resource_type"] == ResourceType.PROXY_HOSTS.value
            assert item["action"] == "enable"
            assert item["status"] == ItemStatus.SUCCESS.value

    @pytest.mark.asyncio
    async def test_bulk_disable_multiple_hosts(self, mock_context: Context) -> None:
        """Test disabling multiple proxy hosts."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful disable operations
        mock_client.put.side_effect = [
            {"id": 1, "enabled": False},
            {"id": 2, "enabled": False},
        ]

        # Execute: Disable 2 hosts
        result = await toggle_hosts(
            ctx=mock_context,
            host_ids=[1, 2],
            action="disable",
        )

        # Verify: All hosts disabled
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 2
        assert bulk_result["successful"] == 2

        for item in bulk_result["results"]:
            assert item["action"] == "disable"
            assert item["status"] == ItemStatus.SUCCESS.value

    @pytest.mark.asyncio
    async def test_toggle_with_domain_filter(self, mock_context: Context) -> None:
        """Test toggle with domain pattern filter."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock list of hosts (2 match filter, 1 doesn't)
        hosts = [
            {"id": 1, "domain_names": ["staging.example.com"], "enabled": False},
            {"id": 2, "domain_names": ["staging.api.com"], "enabled": False},
            {"id": 3, "domain_names": ["production.com"], "enabled": False},  # No match
        ]

        mock_client.get.return_value = hosts
        mock_client.put.side_effect = [
            {"id": 1, "enabled": True},
            {"id": 2, "enabled": True},
        ]

        # Execute: Enable hosts matching "staging"
        result = await toggle_hosts(
            ctx=mock_context,
            domain_pattern="staging",
            action="enable",
        )

        # Verify: Only 2 staging hosts toggled
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 2
        assert bulk_result["successful"] == 2

    @pytest.mark.asyncio
    async def test_toggle_with_enabled_only_filter(self, mock_context: Context) -> None:
        """Test toggle with enabled_only filter."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock hosts (2 enabled, 1 disabled)
        hosts = [
            {"id": 1, "enabled": True},
            {"id": 2, "enabled": True},
            {"id": 3, "enabled": False},  # Filtered out
        ]

        mock_client.get.return_value = hosts
        mock_client.put.side_effect = [
            {"id": 1, "enabled": False},
            {"id": 2, "enabled": False},
        ]

        # Execute: Disable only enabled hosts
        result = await toggle_hosts(
            ctx=mock_context,
            enabled_only=True,
            action="disable",
        )

        # Verify: Only 2 enabled hosts toggled
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 2

    @pytest.mark.asyncio
    async def test_toggle_mixed_success_and_failure(self, mock_context: Context) -> None:
        """Test toggle with some successes and some failures."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock responses - 2 succeed, 1 fails
        mock_client.put.side_effect = [
            {"id": 1, "enabled": True},
            Exception("Database error"),  # Host 2 fails
            {"id": 3, "enabled": True},
        ]

        # Execute: Enable hosts
        result = await toggle_hosts(
            ctx=mock_context,
            host_ids=[1, 2, 3],
            action="enable",
        )

        # Verify: 2 succeeded, 1 failed
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 3
        assert bulk_result["successful"] == 2
        assert bulk_result["failed"] == 1
        assert bulk_result["status"] == "partial"

        # Verify error details
        error_items = [
            item for item in bulk_result["results"] if item["status"] == ItemStatus.ERROR.value
        ]
        assert len(error_items) == 1
        assert error_items[0]["resource_id"] == 2
        assert "Database error" in error_items[0]["error"]

    @pytest.mark.asyncio
    async def test_toggle_dry_run_mode(self, mock_context: Context) -> None:
        """Test toggle in dry-run mode (preview only)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Execute: Toggle in dry-run mode
        result = await toggle_hosts(
            ctx=mock_context,
            host_ids=[1, 2],
            action="enable",
            dry_run=True,
        )

        # Verify: No actual toggle happened
        mock_client.put.assert_not_called()

        # Verify: Preview results returned
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["dry_run"] is True
        assert bulk_result["total_items"] == 2

        # All items should be SKIPPED in dry-run
        for item in bulk_result["results"]:
            assert item["status"] == ItemStatus.SKIPPED.value

    @pytest.mark.asyncio
    async def test_toggle_empty_host_list(self, mock_context: Context) -> None:
        """Test toggle with empty host list."""
        # Execute: Toggle with no hosts
        result = await toggle_hosts(
            ctx=mock_context,
            host_ids=[],
            action="enable",
        )

        # Verify: Empty result
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 0
        assert bulk_result["successful"] == 0
        assert bulk_result["failed"] == 0

    @pytest.mark.asyncio
    async def test_toggle_single_host(self, mock_context: Context) -> None:
        """Test toggle of single host."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful toggle
        mock_client.put.return_value = {"id": 1, "enabled": True}

        # Execute: Enable single host
        result = await toggle_hosts(
            ctx=mock_context,
            host_ids=[1],
            action="enable",
        )

        # Verify: Single host toggled
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 1
        assert bulk_result["successful"] == 1

    @pytest.mark.asyncio
    async def test_toggle_requires_host_ids_or_filter(self, mock_context: Context) -> None:
        """Test that toggle requires either host_ids or a filter."""
        # Execute: Toggle with neither host_ids nor filter
        result = await toggle_hosts(
            ctx=mock_context,
            action="enable",
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "host_ids or filter" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_toggle_invalid_action(self, mock_context: Context) -> None:
        """Test toggle with invalid action (not enable/disable)."""
        # Execute: Toggle with invalid action
        result = await toggle_hosts(
            ctx=mock_context,
            host_ids=[1],
            action="delete",  # Invalid action
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "enable or disable" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_toggle_with_instance_name(self, mock_context: Context) -> None:
        """Test toggle with specific instance name."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful toggle
        mock_client.put.return_value = {"id": 1, "enabled": True}

        # Execute: Toggle on specific instance
        result = await toggle_hosts(
            ctx=mock_context,
            host_ids=[1],
            action="enable",
            instance_name="production",
        )

        # Verify: Correct instance used
        server_ctx.instance_manager.get_client.assert_called_with("production")

        # Verify: Instance name in result
        bulk_result = result["result"]
        assert bulk_result["instance_name"] == "production"

    @pytest.mark.asyncio
    async def test_toggle_with_enabled_only_false(self, mock_context: Context) -> None:
        """Test toggle with enabled_only=False (only toggle disabled hosts)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Return mix of enabled and disabled hosts
        enabled_host = {"id": 1, "enabled": True, "domain_names": ["enabled.example.com"]}
        disabled_host = {"id": 2, "enabled": False, "domain_names": ["disabled.example.com"]}
        mock_client.get.return_value = [enabled_host, disabled_host]
        mock_client.put.return_value = {"id": 2, "enabled": True}

        # Execute: Enable with enabled_only=False (should only affect disabled hosts)
        result = await toggle_hosts(
            ctx=mock_context,
            action="enable",
            enabled_only=False,  # Only toggle disabled hosts
        )

        # Verify: Only disabled host was toggled
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 1
        assert bulk_result["successful"] == 1

    @pytest.mark.asyncio
    async def test_toggle_unexpected_exception(self, mock_context: Context) -> None:
        """Test toggle_hosts handles unexpected exceptions gracefully."""
        from npm_mcp.tools.bulk import toggle_hosts

        server_ctx = mock_context.request_context.lifespan_context

        # Setup: Mock get_client to raise an unexpected exception
        server_ctx.instance_manager.get_client.side_effect = RuntimeError("Unexpected API error")

        # Execute: Attempt to toggle
        result = await toggle_hosts(
            ctx=mock_context,
            host_ids=[1, 2],
            action="enable",
        )

        # Verify: Error is caught and returned
        assert result["success"] is False
        assert "Unexpected API error" in result["error"]


class TestDeleteResources:
    """Tests for delete_resources bulk operation."""

    @pytest.mark.asyncio
    async def test_delete_multiple_proxy_hosts(self, mock_context: Context) -> None:
        """Test deleting multiple proxy hosts."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful deletions (DELETE returns no content)
        mock_client.delete.side_effect = [None, None, None]

        # Execute: Delete 3 hosts
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
            resource_ids=[1, 2, 3],
        )

        # Verify: All hosts deleted
        assert result["success"] is True
        assert result["operation"] == OperationType.DELETE_RESOURCES.value

        bulk_result = result["result"]
        assert bulk_result["total_items"] == 3
        assert bulk_result["successful"] == 3
        assert bulk_result["failed"] == 0

        # Verify each item result
        for i, item in enumerate(bulk_result["results"], start=1):
            assert item["resource_id"] == i
            assert item["resource_type"] == ResourceType.PROXY_HOSTS.value
            assert item["action"] == "delete"
            assert item["status"] == ItemStatus.SUCCESS.value

    @pytest.mark.asyncio
    async def test_delete_multiple_certificates(self, mock_context: Context) -> None:
        """Test deleting multiple certificates."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful deletions
        mock_client.delete.side_effect = [None, None]

        # Execute: Delete 2 certificates
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.CERTIFICATES,
            resource_ids=[1, 2],
        )

        # Verify: All certificates deleted
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 2
        assert bulk_result["successful"] == 2

        for item in bulk_result["results"]:
            assert item["resource_type"] == ResourceType.CERTIFICATES.value
            assert item["status"] == ItemStatus.SUCCESS.value

    @pytest.mark.asyncio
    async def test_delete_with_domain_filter(self, mock_context: Context) -> None:
        """Test delete with domain pattern filter."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock list of hosts (2 match filter, 1 doesn't)
        hosts = [
            {"id": 1, "domain_names": ["test.example.com"]},
            {"id": 2, "domain_names": ["test.api.com"]},
            {"id": 3, "domain_names": ["production.com"]},  # No match
        ]

        mock_client.get.return_value = hosts
        mock_client.delete.side_effect = [None, None]

        # Execute: Delete hosts matching "test"
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
            domain_pattern="test",
        )

        # Verify: Only 2 test hosts deleted
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 2
        assert bulk_result["successful"] == 2

    @pytest.mark.asyncio
    async def test_delete_mixed_success_and_failure(self, mock_context: Context) -> None:
        """Test delete with some successes and some failures."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock responses - 2 succeed, 1 fails
        mock_client.delete.side_effect = [
            None,  # Success
            Exception("Resource in use"),  # Failure
            None,  # Success
        ]

        # Execute: Delete resources
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
            resource_ids=[1, 2, 3],
        )

        # Verify: 2 succeeded, 1 failed
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 3
        assert bulk_result["successful"] == 2
        assert bulk_result["failed"] == 1
        assert bulk_result["status"] == "partial"

        # Verify error details
        error_items = [
            item for item in bulk_result["results"] if item["status"] == ItemStatus.ERROR.value
        ]
        assert len(error_items) == 1
        assert error_items[0]["resource_id"] == 2
        assert "Resource in use" in error_items[0]["error"]

    @pytest.mark.asyncio
    async def test_delete_dry_run_mode(self, mock_context: Context) -> None:
        """Test delete in dry-run mode (preview only)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Execute: Delete in dry-run mode
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
            resource_ids=[1, 2],
            dry_run=True,
        )

        # Verify: No actual deletion happened
        mock_client.delete.assert_not_called()

        # Verify: Preview results returned
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["dry_run"] is True
        assert bulk_result["total_items"] == 2

        # All items should be SKIPPED in dry-run
        for item in bulk_result["results"]:
            assert item["status"] == ItemStatus.SKIPPED.value

    @pytest.mark.asyncio
    async def test_delete_empty_resource_list(self, mock_context: Context) -> None:
        """Test delete with empty resource list."""
        # Execute: Delete with no resources
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
            resource_ids=[],
        )

        # Verify: Empty result
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 0
        assert bulk_result["successful"] == 0
        assert bulk_result["failed"] == 0

    @pytest.mark.asyncio
    async def test_delete_single_resource(self, mock_context: Context) -> None:
        """Test delete of single resource."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful deletion
        mock_client.delete.return_value = None

        # Execute: Delete single host
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
            resource_ids=[1],
        )

        # Verify: Single resource deleted
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 1
        assert bulk_result["successful"] == 1

    @pytest.mark.asyncio
    async def test_delete_requires_resource_ids_or_filter(self, mock_context: Context) -> None:
        """Test that delete requires either resource_ids or a filter."""
        # Execute: Delete with neither resource_ids nor filter
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "resource_ids or filter" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_delete_with_instance_name(self, mock_context: Context) -> None:
        """Test delete with specific instance name."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock successful deletion
        mock_client.delete.return_value = None

        # Execute: Delete on specific instance
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
            resource_ids=[1],
            instance_name="production",
        )

        # Verify: Correct instance used
        server_ctx.instance_manager.get_client.assert_called_with("production")

        # Verify: Instance name in result
        bulk_result = result["result"]
        assert bulk_result["instance_name"] == "production"

    @pytest.mark.asyncio
    async def test_delete_resource_not_found(self, mock_context: Context) -> None:
        """Test delete when resource doesn't exist."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock 404 error
        mock_client.delete.side_effect = Exception("Resource not found")

        # Execute: Attempt to delete non-existent resource
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
            resource_ids=[999],
        )

        # Verify: Error captured in result
        assert result["success"] is True  # Tool succeeded, but operation failed
        bulk_result = result["result"]
        assert bulk_result["successful"] == 0
        assert bulk_result["failed"] == 1

        error_item = bulk_result["results"][0]
        assert error_item["status"] == ItemStatus.ERROR.value
        assert "not found" in error_item["error"].lower()

    @pytest.mark.asyncio
    async def test_delete_unexpected_exception(self, mock_context: Context) -> None:
        """Test delete_resources handles unexpected exceptions gracefully."""
        from npm_mcp.tools.bulk import ResourceType, delete_resources

        server_ctx = mock_context.request_context.lifespan_context

        # Setup: Mock get_client to raise an unexpected exception
        server_ctx.instance_manager.get_client.side_effect = RuntimeError("Unexpected API error")

        # Execute: Attempt to delete
        result = await delete_resources(
            ctx=mock_context,
            resource_type=ResourceType.PROXY_HOSTS,
            resource_ids=[1, 2],
        )

        # Verify: Error is caught and returned
        assert result["success"] is False
        assert "Unexpected API error" in result["error"]


class TestExportConfig:
    """Tests for export_config bulk operation."""

    @pytest.mark.asyncio
    async def test_export_all_resources_success(self, mock_context: Context) -> None:
        """Test successful export of all resource types."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock NPM API responses for all resource types
        mock_client.get.side_effect = [
            # Proxy hosts
            [
                {"id": 1, "domain_names": ["app.example.com"], "enabled": True},
                {"id": 2, "domain_names": ["api.example.com"], "enabled": True},
            ],
            # Certificates
            [
                {"id": 1, "nice_name": "Example Cert", "domain_names": ["*.example.com"]},
            ],
            # Access lists
            [
                {"id": 1, "name": "Office Whitelist"},
            ],
            # Streams
            [
                {"id": 1, "incoming_port": 9000},
            ],
            # Redirections
            [
                {"id": 1, "domain_names": ["old.example.com"]},
            ],
            # Dead hosts
            [
                {"id": 1, "domain_names": ["dead.example.com"]},
            ],
            # Users
            [
                {"id": 1, "email": "admin@example.com"},
            ],
        ]

        # Execute: Export all resources
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.ALL],
            format="json",
        )

        # Verify: All resources exported successfully
        assert result["success"] is True
        assert result["operation"] == OperationType.EXPORT_CONFIG.value

        bulk_result = result["result"]
        assert bulk_result["total_items"] == 7  # All resource types
        assert bulk_result["successful"] == 7
        assert bulk_result["failed"] == 0

        # Verify export data contains all resource types
        export_data = result["export_data"]
        assert "proxy_hosts" in export_data
        assert "certificates" in export_data
        assert "access_lists" in export_data
        assert "streams" in export_data
        assert "redirections" in export_data
        assert "dead_hosts" in export_data
        assert "users" in export_data

        # Verify counts
        assert len(export_data["proxy_hosts"]) == 2
        assert len(export_data["certificates"]) == 1
        assert len(export_data["access_lists"]) == 1

    @pytest.mark.asyncio
    async def test_export_specific_resource_type(self, mock_context: Context) -> None:
        """Test export of specific resource type only."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock proxy hosts only
        mock_client.get.return_value = [
            {"id": 1, "domain_names": ["app.example.com"], "enabled": True},
            {"id": 2, "domain_names": ["api.example.com"], "enabled": True},
        ]

        # Execute: Export proxy hosts only
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="json",
        )

        # Verify: Only proxy hosts exported
        assert result["success"] is True
        export_data = result["export_data"]
        assert "proxy_hosts" in export_data
        assert len(export_data["proxy_hosts"]) == 2
        assert "certificates" not in export_data

    @pytest.mark.asyncio
    async def test_export_multiple_resource_types(self, mock_context: Context) -> None:
        """Test export of multiple specific resource types."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock proxy hosts and certificates
        mock_client.get.side_effect = [
            # Proxy hosts
            [{"id": 1, "domain_names": ["app.example.com"]}],
            # Certificates
            [{"id": 1, "nice_name": "Example Cert"}],
        ]

        # Execute: Export proxy hosts and certificates
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS, ResourceType.CERTIFICATES],
            format="json",
        )

        # Verify: Both resource types exported
        assert result["success"] is True
        export_data = result["export_data"]
        assert "proxy_hosts" in export_data
        assert "certificates" in export_data
        assert len(export_data["proxy_hosts"]) == 1
        assert len(export_data["certificates"]) == 1

    @pytest.mark.asyncio
    async def test_export_json_format(self, mock_context: Context) -> None:
        """Test export in JSON format."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock proxy hosts
        mock_client.get.return_value = [
            {"id": 1, "domain_names": ["app.example.com"]},
        ]

        # Execute: Export as JSON
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="json",
        )

        # Verify: JSON format returned
        assert result["success"] is True
        assert result["format"] == "json"
        assert "export_data" in result
        assert isinstance(result["export_data"], dict)

    @pytest.mark.asyncio
    async def test_export_yaml_format(self, mock_context: Context) -> None:
        """Test export in YAML format."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock proxy hosts
        mock_client.get.return_value = [
            {"id": 1, "domain_names": ["app.example.com"]},
        ]

        # Execute: Export as YAML
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="yaml",
        )

        # Verify: YAML format returned
        assert result["success"] is True
        assert result["format"] == "yaml"
        assert "export_data_yaml" in result
        assert isinstance(result["export_data_yaml"], str)

    @pytest.mark.asyncio
    async def test_export_with_resource_ids_filter(self, mock_context: Context) -> None:
        """Test export with specific resource IDs."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock proxy host fetch by ID
        mock_client.get.side_effect = [
            {"id": 1, "domain_names": ["app.example.com"]},
            {"id": 3, "domain_names": ["db.example.com"]},
        ]

        # Execute: Export specific IDs only
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            resource_ids=[1, 3],
            format="json",
        )

        # Verify: Only specified IDs exported
        assert result["success"] is True
        export_data = result["export_data"]
        assert len(export_data["proxy_hosts"]) == 2

    @pytest.mark.asyncio
    async def test_export_mixed_success_and_failure(self, mock_context: Context) -> None:
        """Test export with some resources succeeding and some failing."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock responses - proxy hosts succeed, certificates fail
        mock_client.get.side_effect = [
            [{"id": 1, "domain_names": ["app.example.com"]}],  # Proxy hosts succeed
            Exception("API error"),  # Certificates fail
        ]

        # Execute: Export with continue_on_error
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS, ResourceType.CERTIFICATES],
            format="json",
            continue_on_error=True,
        )

        # Verify: Partial success
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["successful"] == 1
        assert bulk_result["failed"] == 1
        assert bulk_result["status"] == "partial"

        # Verify export data contains successful exports only
        export_data = result["export_data"]
        assert "proxy_hosts" in export_data
        assert "certificates" not in export_data  # Failed to export

    @pytest.mark.asyncio
    async def test_export_dry_run_mode(self, mock_context: Context) -> None:
        """Test export in dry-run mode (preview only)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Execute: Export in dry-run mode
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="json",
            dry_run=True,
        )

        # Verify: No actual data fetched
        mock_client.get.assert_not_called()

        # Verify: Preview results returned
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["dry_run"] is True

        # All items should be SKIPPED in dry-run
        for item in bulk_result["results"]:
            assert item["status"] == ItemStatus.SKIPPED.value

    @pytest.mark.asyncio
    async def test_export_empty_resources(self, mock_context: Context) -> None:
        """Test export when no resources exist."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock empty proxy hosts list
        mock_client.get.return_value = []

        # Execute: Export proxy hosts
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="json",
        )

        # Verify: Empty export data
        assert result["success"] is True
        export_data = result["export_data"]
        assert "proxy_hosts" in export_data
        assert len(export_data["proxy_hosts"]) == 0

    @pytest.mark.asyncio
    async def test_export_with_instance_name(self, mock_context: Context) -> None:
        """Test export with specific instance name."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock proxy hosts
        mock_client.get.return_value = [
            {"id": 1, "domain_names": ["app.example.com"]},
        ]

        # Execute: Export from specific instance
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="json",
            instance_name="production",
        )

        # Verify: Correct instance used
        server_ctx.instance_manager.get_client.assert_called_with("production")

        # Verify: Instance name in result
        bulk_result = result["result"]
        assert bulk_result["instance_name"] == "production"

    @pytest.mark.asyncio
    async def test_export_includes_metadata(self, mock_context: Context) -> None:
        """Test that export includes metadata (timestamp, version, etc.)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock proxy hosts
        mock_client.get.return_value = [
            {"id": 1, "domain_names": ["app.example.com"]},
        ]

        # Execute: Export proxy hosts
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="json",
        )

        # Verify: Metadata included
        assert result["success"] is True
        metadata = result.get("metadata", {})
        assert "exported_at" in metadata
        assert "resource_types" in metadata
        assert "format" in metadata

    @pytest.mark.asyncio
    async def test_export_duration_tracking(self, mock_context: Context) -> None:
        """Test that export tracks duration correctly."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock proxy hosts
        mock_client.get.return_value = [
            {"id": 1, "domain_names": ["app.example.com"]},
        ]

        # Execute: Export proxy hosts
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="json",
        )

        # Verify: Duration is tracked and non-negative
        bulk_result = result["result"]
        assert "duration_seconds" in bulk_result
        assert bulk_result["duration_seconds"] >= 0.0
        assert isinstance(bulk_result["duration_seconds"], float)

    @pytest.mark.asyncio
    async def test_export_invalid_format(self, mock_context: Context) -> None:
        """Test export with invalid format parameter."""
        # Execute: Export with invalid format
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="xml",  # Invalid format
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "format" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_export_requires_resource_types(self, mock_context: Context) -> None:
        """Test that export requires resource_types parameter."""
        # Execute: Export with no resource_types
        result = await export_config(
            ctx=mock_context,
            format="json",
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "resource_types" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_export_api_error(self, mock_context: Context) -> None:
        """Test export handles API errors gracefully."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock API error
        mock_client.get.side_effect = Exception("Connection timeout")

        # Execute: Attempt export
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="json",
            continue_on_error=False,
        )

        # Verify: Error captured
        assert result["success"] is True  # Tool succeeded
        bulk_result = result["result"]
        assert bulk_result["failed"] == 1

        error_item = bulk_result["results"][0]
        assert error_item["status"] == ItemStatus.ERROR.value
        assert "timeout" in error_item["error"].lower()

    @pytest.mark.asyncio
    async def test_export_large_dataset(self, mock_context: Context) -> None:
        """Test export of large dataset (many resources)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock 100 proxy hosts
        mock_client.get.return_value = [
            {"id": i, "domain_names": [f"app{i}.example.com"]} for i in range(1, 101)
        ]

        # Execute: Export large dataset
        result = await export_config(
            ctx=mock_context,
            resource_types=[ResourceType.PROXY_HOSTS],
            format="json",
        )

        # Verify: All 100 hosts exported
        assert result["success"] is True
        export_data = result["export_data"]
        assert len(export_data["proxy_hosts"]) == 100


class TestImportConfig:
    """Tests for import_config bulk operation."""

    @pytest.mark.asyncio
    async def test_import_proxy_hosts_merge_strategy(self, mock_context: Context) -> None:
        """Test importing proxy hosts with merge strategy."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock import data
        import_data = {
            "proxy_hosts": [
                {"domain_names": ["new1.example.com"], "forward_host": "localhost"},
                {"domain_names": ["new2.example.com"], "forward_host": "localhost"},
            ]
        }

        # Mock successful creates
        mock_client.post.side_effect = [
            {"id": 1, "domain_names": ["new1.example.com"]},
            {"id": 2, "domain_names": ["new2.example.com"]},
        ]

        # Execute: Import with merge strategy
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="merge",
        )

        # Verify: All hosts imported successfully
        assert result["success"] is True
        assert result["operation"] == OperationType.IMPORT_CONFIG.value

        bulk_result = result["result"]
        assert bulk_result["total_items"] == 2
        assert bulk_result["successful"] == 2
        assert bulk_result["failed"] == 0

    @pytest.mark.asyncio
    async def test_import_replace_strategy(self, mock_context: Context) -> None:
        """Test importing with replace strategy (deletes then creates)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Mock existing resources and import data
        mock_client.get.return_value = [
            {"id": 10, "domain_names": ["old.example.com"]},
        ]

        import_data = {
            "proxy_hosts": [
                {"domain_names": ["new.example.com"], "forward_host": "localhost"},
            ]
        }

        # Mock delete and create
        mock_client.delete.return_value = None
        mock_client.post.return_value = {"id": 1, "domain_names": ["new.example.com"]}

        # Execute: Import with replace strategy
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="replace",
        )

        # Verify: Old deleted, new created
        assert result["success"] is True
        mock_client.delete.assert_called_once()
        mock_client.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_import_multiple_resource_types(self, mock_context: Context) -> None:
        """Test importing multiple resource types at once."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Import data with multiple types
        import_data = {
            "proxy_hosts": [
                {"domain_names": ["app.example.com"], "forward_host": "localhost"},
            ],
            "certificates": [
                {"nice_name": "Example Cert", "provider": "letsencrypt"},
            ],
        }

        # Mock creates
        mock_client.post.side_effect = [
            {"id": 1, "domain_names": ["app.example.com"]},
            {"id": 1, "nice_name": "Example Cert"},
        ]

        # Execute: Import both types
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="merge",
        )

        # Verify: Both types imported
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 2
        assert bulk_result["successful"] == 2

    @pytest.mark.asyncio
    async def test_import_from_json_string(self, mock_context: Context) -> None:
        """Test importing from JSON string."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: JSON string
        import_json = (
            '{"proxy_hosts": [{"domain_names": ["app.example.com"], "forward_host": "localhost"}]}'
        )

        # Mock create
        mock_client.post.return_value = {"id": 1, "domain_names": ["app.example.com"]}

        # Execute: Import from JSON string
        result = await import_config(
            ctx=mock_context,
            import_data_json=import_json,
            strategy="merge",
        )

        # Verify: Import successful
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["successful"] == 1

    @pytest.mark.asyncio
    async def test_import_from_yaml_string(self, mock_context: Context) -> None:
        """Test importing from YAML string."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: YAML string
        import_yaml = """
proxy_hosts:
  - domain_names:
      - app.example.com
    forward_host: localhost
"""

        # Mock create
        mock_client.post.return_value = {"id": 1, "domain_names": ["app.example.com"]}

        # Execute: Import from YAML string
        result = await import_config(
            ctx=mock_context,
            import_data_yaml=import_yaml,
            strategy="merge",
        )

        # Verify: Import successful
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["successful"] == 1

    @pytest.mark.asyncio
    async def test_import_mixed_success_and_failure(self, mock_context: Context) -> None:
        """Test import with some successes and some failures."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Import data
        import_data = {
            "proxy_hosts": [
                {"domain_names": ["good.example.com"], "forward_host": "localhost"},
                {"domain_names": ["bad.example.com"], "forward_host": "localhost"},
            ]
        }

        # Mock responses - 1 succeeds, 1 fails
        mock_client.post.side_effect = [
            {"id": 1, "domain_names": ["good.example.com"]},
            Exception("Validation error"),
        ]

        # Execute: Import with continue_on_error
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="merge",
            continue_on_error=True,
        )

        # Verify: Partial success
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["successful"] == 1
        assert bulk_result["failed"] == 1
        assert bulk_result["status"] == "partial"

    @pytest.mark.asyncio
    async def test_import_dry_run_mode(self, mock_context: Context) -> None:
        """Test import in dry-run mode (preview only)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Import data
        import_data = {
            "proxy_hosts": [
                {"domain_names": ["app.example.com"], "forward_host": "localhost"},
            ]
        }

        # Execute: Import in dry-run mode
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="merge",
            dry_run=True,
        )

        # Verify: No actual creation happened
        mock_client.post.assert_not_called()

        # Verify: Preview results returned
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["dry_run"] is True

        # All items should be SKIPPED in dry-run
        for item in bulk_result["results"]:
            assert item["status"] == ItemStatus.SKIPPED.value

    @pytest.mark.asyncio
    async def test_import_empty_data(self, mock_context: Context) -> None:
        """Test import with empty data."""
        # Execute: Import empty data
        result = await import_config(
            ctx=mock_context,
            import_data={},
            strategy="merge",
        )

        # Verify: Empty result
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 0
        assert bulk_result["successful"] == 0

    @pytest.mark.asyncio
    async def test_import_with_instance_name(self, mock_context: Context) -> None:
        """Test import with specific instance name."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Import data
        import_data = {
            "proxy_hosts": [
                {"domain_names": ["app.example.com"], "forward_host": "localhost"},
            ]
        }

        # Mock create
        mock_client.post.return_value = {"id": 1, "domain_names": ["app.example.com"]}

        # Execute: Import to specific instance
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="merge",
            instance_name="production",
        )

        # Verify: Correct instance used
        server_ctx.instance_manager.get_client.assert_called_with("production")

        # Verify: Instance name in result
        bulk_result = result["result"]
        assert bulk_result["instance_name"] == "production"

    @pytest.mark.asyncio
    async def test_import_invalid_json(self, mock_context: Context) -> None:
        """Test import with invalid JSON string."""
        # Execute: Import with invalid JSON
        result = await import_config(
            ctx=mock_context,
            import_data_json="not valid json{",
            strategy="merge",
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "json" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_import_invalid_yaml(self, mock_context: Context) -> None:
        """Test import with invalid YAML string."""
        # Execute: Import with invalid YAML
        result = await import_config(
            ctx=mock_context,
            import_data_yaml="invalid: yaml: structure: [[[",
            strategy="merge",
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "yaml" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_import_requires_data_param(self, mock_context: Context) -> None:
        """Test that import requires at least one data parameter."""
        # Execute: Import with no data parameters
        result = await import_config(
            ctx=mock_context,
            strategy="merge",
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "import_data" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_import_invalid_strategy(self, mock_context: Context) -> None:
        """Test import with invalid strategy parameter."""
        # Execute: Import with invalid strategy
        result = await import_config(
            ctx=mock_context,
            import_data={"proxy_hosts": []},
            strategy="invalid",
        )

        # Verify: Error returned
        assert result["success"] is False
        assert "strategy" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_import_duration_tracking(self, mock_context: Context) -> None:
        """Test that import tracks duration correctly."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Import data
        import_data = {
            "proxy_hosts": [
                {"domain_names": ["app.example.com"], "forward_host": "localhost"},
            ]
        }

        # Mock create
        mock_client.post.return_value = {"id": 1, "domain_names": ["app.example.com"]}

        # Execute: Import
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="merge",
        )

        # Verify: Duration is tracked and non-negative
        bulk_result = result["result"]
        assert "duration_seconds" in bulk_result
        assert bulk_result["duration_seconds"] >= 0.0
        assert isinstance(bulk_result["duration_seconds"], float)

    @pytest.mark.asyncio
    async def test_import_api_error(self, mock_context: Context) -> None:
        """Test import handles API errors gracefully."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Import data
        import_data = {
            "proxy_hosts": [
                {"domain_names": ["app.example.com"], "forward_host": "localhost"},
            ]
        }

        # Mock API error
        mock_client.post.side_effect = Exception("Connection timeout")

        # Execute: Attempt import
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="merge",
            continue_on_error=False,
        )

        # Verify: Error captured
        assert result["success"] is True  # Tool succeeded
        bulk_result = result["result"]
        assert bulk_result["failed"] == 1

        error_item = bulk_result["results"][0]
        assert error_item["status"] == ItemStatus.ERROR.value
        assert "timeout" in error_item["error"].lower()

    @pytest.mark.asyncio
    async def test_import_large_dataset(self, mock_context: Context) -> None:
        """Test import of large dataset (many resources)."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Import 100 proxy hosts
        import_data = {
            "proxy_hosts": [
                {"domain_names": [f"app{i}.example.com"], "forward_host": "localhost"}
                for i in range(1, 101)
            ]
        }

        # Mock creates
        mock_client.post.side_effect = [
            {"id": i, "domain_names": [f"app{i}.example.com"]} for i in range(1, 101)
        ]

        # Execute: Import large dataset
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="merge",
        )

        # Verify: All 100 hosts imported
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 100
        assert bulk_result["successful"] == 100

    @pytest.mark.asyncio
    async def test_import_with_batch_size(self, mock_context: Context) -> None:
        """Test that import respects batch_size for concurrent processing."""
        server_ctx = mock_context.request_context.lifespan_context
        mock_client = await server_ctx.instance_manager.get_client()

        # Setup: Import 10 proxy hosts
        import_data = {
            "proxy_hosts": [
                {"domain_names": [f"app{i}.example.com"], "forward_host": "localhost"}
                for i in range(1, 11)
            ]
        }

        # Mock creates
        mock_client.post.side_effect = [
            {"id": i, "domain_names": [f"app{i}.example.com"]} for i in range(1, 11)
        ]

        # Execute: Import with batch_size=3
        result = await import_config(
            ctx=mock_context,
            import_data=import_data,
            strategy="merge",
            batch_size=3,
        )

        # Verify: All 10 processed successfully
        assert result["success"] is True
        bulk_result = result["result"]
        assert bulk_result["total_items"] == 10
        assert bulk_result["successful"] == 10


class TestBulkToolsRegistration:
    """Test MCP server registration for bulk tools."""

    def test_register_bulk_tools(self):
        """Test that bulk tools can be registered with MCP server."""
        from unittest.mock import MagicMock

        from npm_mcp.tools.bulk import register_bulk_tools

        # Create a mock MCP server
        mock_server = MagicMock()
        mock_server.tool = MagicMock(return_value=lambda f: f)

        # Register the bulk tools
        register_bulk_tools(mock_server)

        # Verify tool decorator was called
        assert mock_server.tool.called
