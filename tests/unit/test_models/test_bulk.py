"""
Unit tests for bulk operation Pydantic models.

Tests cover validation, serialization, and business logic for:
- BulkOperationFilters: Filter criteria for resource selection
- BulkOperationItemResult: Individual item result
- BulkOperationResult: Complete bulk operation result
"""

import pytest
from datetime import datetime
from typing import Any, Dict

from pydantic import ValidationError

# Import will fail initially (RED phase) - that's expected for TDD
from npm_mcp.models.bulk import (
    BulkOperationFilters,
    BulkOperationItemResult,
    BulkOperationResult,
    OperationType,
    ResourceType,
    ItemStatus,
)


class TestBulkOperationFilters:
    """Test suite for BulkOperationFilters model."""

    def test_filters_minimal(self):
        """Test creating filters with no criteria (should be valid)."""
        filters = BulkOperationFilters()
        assert filters.domain_pattern is None
        assert filters.enabled_only is None
        assert filters.expiring_within_days is None
        assert filters.created_after is None
        assert filters.tags is None

    def test_filters_with_domain_pattern(self):
        """Test filters with regex domain pattern."""
        filters = BulkOperationFilters(domain_pattern=r".*\.staging\..*")
        assert filters.domain_pattern == r".*\.staging\..*"

    def test_filters_with_expiring_within_days(self):
        """Test filters with certificate expiration window."""
        filters = BulkOperationFilters(expiring_within_days=30)
        assert filters.expiring_within_days == 30

    def test_filters_with_negative_expiring_days_fails(self):
        """Test that negative expiring_within_days is rejected."""
        with pytest.raises(ValidationError, match="greater than 0"):
            BulkOperationFilters(expiring_within_days=-1)

    def test_filters_with_zero_expiring_days_fails(self):
        """Test that zero expiring_within_days is rejected."""
        with pytest.raises(ValidationError, match="greater than 0"):
            BulkOperationFilters(expiring_within_days=0)

    def test_filters_with_created_after(self):
        """Test filters with creation date."""
        date_str = "2024-01-01T00:00:00Z"
        filters = BulkOperationFilters(created_after=date_str)
        assert filters.created_after == date_str

    def test_filters_with_invalid_date_format_fails(self):
        """Test that invalid date format is rejected."""
        with pytest.raises(ValidationError):
            BulkOperationFilters(created_after="not-a-date")

    def test_filters_with_tags(self):
        """Test filters with tag list."""
        filters = BulkOperationFilters(tags=["production", "critical"])
        assert filters.tags == ["production", "critical"]

    def test_filters_with_empty_tags_list(self):
        """Test filters with empty tags list."""
        filters = BulkOperationFilters(tags=[])
        assert filters.tags == []

    def test_filters_complex_combination(self):
        """Test filters with multiple criteria."""
        filters = BulkOperationFilters(
            domain_pattern=r"^api\..*",
            enabled_only=True,
            expiring_within_days=30,
            created_after="2024-01-01T00:00:00Z",
            tags=["production"],
        )
        assert filters.domain_pattern == r"^api\..*"
        assert filters.enabled_only is True
        assert filters.expiring_within_days == 30
        assert filters.created_after == "2024-01-01T00:00:00Z"
        assert filters.tags == ["production"]


class TestBulkOperationItemResult:
    """Test suite for BulkOperationItemResult model."""

    def test_item_result_success(self):
        """Test creating a successful item result."""
        result = BulkOperationItemResult(
            resource_id=1,
            resource_type=ResourceType.PROXY_HOSTS,
            action="enable",
            status=ItemStatus.SUCCESS,
            details={"enabled": True},
        )
        assert result.resource_id == 1
        assert result.resource_type == ResourceType.PROXY_HOSTS
        assert result.action == "enable"
        assert result.status == ItemStatus.SUCCESS
        assert result.details == {"enabled": True}
        assert result.error is None

    def test_item_result_error(self):
        """Test creating an error item result."""
        result = BulkOperationItemResult(
            resource_id=2,
            resource_type=ResourceType.CERTIFICATES,
            action="renew",
            status=ItemStatus.ERROR,
            error="DNS validation failed",
        )
        assert result.resource_id == 2
        assert result.resource_type == ResourceType.CERTIFICATES
        assert result.action == "renew"
        assert result.status == ItemStatus.ERROR
        assert result.error == "DNS validation failed"
        assert result.details is None

    def test_item_result_skipped(self):
        """Test creating a skipped item result (dry-run)."""
        result = BulkOperationItemResult(
            resource_id=3,
            resource_type=ResourceType.ACCESS_LISTS,
            action="delete",
            status=ItemStatus.SKIPPED,
            details={"reason": "dry_run"},
        )
        assert result.status == ItemStatus.SKIPPED
        assert result.details == {"reason": "dry_run"}

    def test_item_result_serialization(self):
        """Test that item result can be serialized to dict."""
        result = BulkOperationItemResult(
            resource_id=1,
            resource_type=ResourceType.STREAMS,
            action="update",
            status=ItemStatus.SUCCESS,
        )
        data = result.model_dump()
        assert data["resource_id"] == 1
        assert data["resource_type"] == "streams"
        assert data["action"] == "update"
        assert data["status"] == "success"


class TestBulkOperationResult:
    """Test suite for BulkOperationResult model."""

    def test_result_empty_operation(self):
        """Test creating result with no items."""
        result = BulkOperationResult(
            operation=OperationType.RENEW_CERTIFICATES,
            status="completed",
            total_items=0,
            successful=0,
            failed=0,
            dry_run=False,
            results=[],
            duration_seconds=0.0,
        )
        assert result.operation == OperationType.RENEW_CERTIFICATES
        assert result.total_items == 0
        assert result.successful == 0
        assert result.failed == 0
        assert len(result.results) == 0

    def test_result_with_items(self):
        """Test creating result with multiple items."""
        items = [
            BulkOperationItemResult(
                resource_id=1,
                resource_type=ResourceType.CERTIFICATES,
                action="renew",
                status=ItemStatus.SUCCESS,
            ),
            BulkOperationItemResult(
                resource_id=2,
                resource_type=ResourceType.CERTIFICATES,
                action="renew",
                status=ItemStatus.ERROR,
                error="Failed",
            ),
        ]
        result = BulkOperationResult(
            operation=OperationType.RENEW_CERTIFICATES,
            status="completed",
            total_items=2,
            successful=1,
            failed=1,
            dry_run=False,
            results=items,
            duration_seconds=5.3,
        )
        assert result.total_items == 2
        assert result.successful == 1
        assert result.failed == 1
        assert len(result.results) == 2
        assert result.duration_seconds == 5.3

    def test_result_dry_run_mode(self):
        """Test result with dry_run flag set."""
        # Create skipped items for dry-run
        items = [
            BulkOperationItemResult(
                resource_id=i,
                resource_type=ResourceType.PROXY_HOSTS,
                action="enable",
                status=ItemStatus.SKIPPED,
                details={"reason": "dry_run"},
            )
            for i in range(1, 11)
        ]
        result = BulkOperationResult(
            operation=OperationType.TOGGLE_HOSTS,
            status="completed",
            total_items=10,
            successful=0,
            failed=0,
            dry_run=True,
            results=items,
            duration_seconds=0.5,
        )
        assert result.dry_run is True
        assert result.status == "completed"
        assert result.total_items == 10
        assert len(result.results) == 10

    def test_result_with_instance_name(self):
        """Test result with instance name specified."""
        # Create successful items
        items = [
            BulkOperationItemResult(
                resource_id=i,
                resource_type=ResourceType.PROXY_HOSTS,
                action="delete",
                status=ItemStatus.SUCCESS,
            )
            for i in range(1, 6)
        ]
        result = BulkOperationResult(
            operation=OperationType.DELETE_RESOURCES,
            status="completed",
            total_items=5,
            successful=5,
            failed=0,
            dry_run=False,
            results=items,
            duration_seconds=2.1,
            instance_name="production",
        )
        assert result.instance_name == "production"
        assert result.total_items == 5
        assert len(result.results) == 5

    def test_result_counts_validation_mismatch(self):
        """Test that counts must match the results list."""
        # Create 2 items but claim 3 total
        items = [
            BulkOperationItemResult(
                resource_id=1,
                resource_type=ResourceType.PROXY_HOSTS,
                action="enable",
                status=ItemStatus.SUCCESS,
            ),
            BulkOperationItemResult(
                resource_id=2,
                resource_type=ResourceType.PROXY_HOSTS,
                action="enable",
                status=ItemStatus.SUCCESS,
            ),
        ]

        # This should fail validation
        with pytest.raises(ValidationError, match="total_items.*must match"):
            BulkOperationResult(
                operation=OperationType.TOGGLE_HOSTS,
                status="completed",
                total_items=3,  # Wrong count
                successful=2,
                failed=0,
                dry_run=False,
                results=items,
                duration_seconds=1.0,
            )

    def test_result_success_count_validation(self):
        """Test that successful count must match actual successes."""
        items = [
            BulkOperationItemResult(
                resource_id=1,
                resource_type=ResourceType.CERTIFICATES,
                action="renew",
                status=ItemStatus.SUCCESS,
            ),
            BulkOperationItemResult(
                resource_id=2,
                resource_type=ResourceType.CERTIFICATES,
                action="renew",
                status=ItemStatus.ERROR,
                error="Failed",
            ),
        ]

        # This should fail - claiming 2 successful but only 1 is
        with pytest.raises(ValidationError, match="successful.*does not match"):
            BulkOperationResult(
                operation=OperationType.RENEW_CERTIFICATES,
                status="completed",
                total_items=2,
                successful=2,  # Wrong - should be 1
                failed=0,
                dry_run=False,
                results=items,
                duration_seconds=1.0,
            )

    def test_result_failed_count_validation(self):
        """Test that failed count must match actual failures."""
        items = [
            BulkOperationItemResult(
                resource_id=1,
                resource_type=ResourceType.STREAMS,
                action="update",
                status=ItemStatus.SUCCESS,
            ),
            BulkOperationItemResult(
                resource_id=2,
                resource_type=ResourceType.STREAMS,
                action="update",
                status=ItemStatus.ERROR,
                error="Failed",
            ),
        ]

        # This should fail - claiming 0 failed but 1 actually failed
        with pytest.raises(ValidationError, match="failed.*does not match"):
            BulkOperationResult(
                operation=OperationType.TOGGLE_HOSTS,
                status="completed",
                total_items=2,
                successful=1,
                failed=0,  # Wrong - should be 1
                dry_run=False,
                results=items,
                duration_seconds=1.0,
            )

    def test_result_serialization(self):
        """Test that result can be serialized to dict."""
        items = [
            BulkOperationItemResult(
                resource_id=1,
                resource_type=ResourceType.PROXY_HOSTS,
                action="enable",
                status=ItemStatus.SUCCESS,
            ),
        ]
        result = BulkOperationResult(
            operation=OperationType.TOGGLE_HOSTS,
            status="completed",
            total_items=1,
            successful=1,
            failed=0,
            dry_run=False,
            results=items,
            duration_seconds=0.5,
        )
        data = result.model_dump()
        assert data["operation"] == "toggle_hosts"
        assert data["total_items"] == 1
        assert data["successful"] == 1
        assert data["failed"] == 0
        assert len(data["results"]) == 1

    def test_result_negative_duration_fails(self):
        """Test that negative duration is rejected."""
        with pytest.raises(ValidationError, match="greater than or equal to"):
            BulkOperationResult(
                operation=OperationType.EXPORT_CONFIG,
                status="completed",
                total_items=0,
                successful=0,
                failed=0,
                dry_run=False,
                results=[],
                duration_seconds=-1.0,  # Invalid
            )


class TestOperationType:
    """Test suite for OperationType enum."""

    def test_operation_types_defined(self):
        """Test that all operation types are defined."""
        assert OperationType.RENEW_CERTIFICATES == "renew_certificates"
        assert OperationType.TOGGLE_HOSTS == "toggle_hosts"
        assert OperationType.DELETE_RESOURCES == "delete_resources"
        assert OperationType.EXPORT_CONFIG == "export_config"
        assert OperationType.IMPORT_CONFIG == "import_config"


class TestResourceType:
    """Test suite for ResourceType enum."""

    def test_resource_types_defined(self):
        """Test that all resource types are defined."""
        assert ResourceType.PROXY_HOSTS == "proxy_hosts"
        assert ResourceType.CERTIFICATES == "certificates"
        assert ResourceType.ACCESS_LISTS == "access_lists"
        assert ResourceType.STREAMS == "streams"
        assert ResourceType.REDIRECTIONS == "redirections"
        assert ResourceType.DEAD_HOSTS == "dead_hosts"
        assert ResourceType.USERS == "users"
        assert ResourceType.ALL == "all"


class TestItemStatus:
    """Test suite for ItemStatus enum."""

    def test_item_statuses_defined(self):
        """Test that all item statuses are defined."""
        assert ItemStatus.SUCCESS == "success"
        assert ItemStatus.ERROR == "error"
        assert ItemStatus.SKIPPED == "skipped"
