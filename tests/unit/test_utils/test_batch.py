"""
Unit tests for BatchProcessor utility.

Tests batch processing functionality including:
- Basic batch processing with configurable batch sizes
- Concurrent processing with asyncio.gather()
- Error resilience (continue_on_error flag)
- Dry-run simulation
- Progress tracking and result aggregation
- Edge cases and validation
"""

import asyncio
from typing import Any

import pytest
from pydantic import ValidationError

from npm_mcp.models.bulk import (
    BulkOperationItemResult,
    ItemStatus,
    OperationType,
    ResourceType,
)
from npm_mcp.utils.batch import BatchProcessor, BatchProcessorConfig


class TestBatchProcessorBasics:
    """Test basic batch processing functionality."""

    @pytest.mark.asyncio
    async def test_batch_processor_simple_success(self):
        """Test successful processing of multiple items."""

        # Define a simple async processing function
        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 6)]  # 5 items
        config = BatchProcessorConfig(batch_size=10, continue_on_error=True)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        assert results.total_items == 5
        assert results.successful == 5
        assert results.failed == 0
        assert len(results.results) == 5
        assert all(r.status == ItemStatus.SUCCESS for r in results.results)

    @pytest.mark.asyncio
    async def test_batch_processor_empty_items(self):
        """Test processing empty items list."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items: list[dict[str, Any]] = []
        config = BatchProcessorConfig(batch_size=10)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        assert results.total_items == 0
        assert results.successful == 0
        assert results.failed == 0
        assert len(results.results) == 0

    @pytest.mark.asyncio
    async def test_batch_processor_single_item(self):
        """Test processing a single item."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.CERTIFICATES,
                action="renew",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": 1}]
        config = BatchProcessorConfig(batch_size=10)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.RENEW_CERTIFICATES,
        )

        assert results.total_items == 1
        assert results.successful == 1
        assert results.failed == 0
        assert len(results.results) == 1

    @pytest.mark.asyncio
    async def test_batch_processor_configurable_batch_size(self):
        """Test that batch_size parameter controls concurrent processing."""
        processed_batches: list[list[int]] = []
        processing_lock = asyncio.Lock()

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            # Track which items are being processed concurrently
            async with processing_lock:
                if not processed_batches or len(processed_batches[-1]) >= 3:
                    processed_batches.append([])
                processed_batches[-1].append(item["id"])

            await asyncio.sleep(0.01)  # Small delay to simulate work
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 7)]  # 6 items
        config = BatchProcessorConfig(batch_size=3)  # Process 3 at a time
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        assert results.total_items == 6
        assert results.successful == 6

    @pytest.mark.asyncio
    async def test_batch_processor_max_batch_size_limit(self):
        """Test that batch_size exceeding maximum is rejected."""
        # batch_size > 50 should raise ValidationError
        with pytest.raises(ValidationError):
            BatchProcessorConfig(batch_size=100)


class TestConcurrentProcessing:
    """Test concurrent processing capabilities."""

    @pytest.mark.asyncio
    async def test_concurrent_processing_respects_batch_size(self):
        """Test that concurrent processing respects batch_size limit."""
        concurrent_count = 0
        max_concurrent = 0
        lock = asyncio.Lock()

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            nonlocal concurrent_count, max_concurrent
            async with lock:
                concurrent_count += 1
                max_concurrent = max(max_concurrent, concurrent_count)

            await asyncio.sleep(0.05)  # Simulate work

            async with lock:
                concurrent_count -= 1

            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 11)]  # 10 items
        config = BatchProcessorConfig(batch_size=5)
        processor = BatchProcessor(config=config)

        await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        # Max concurrent should not exceed batch_size
        assert max_concurrent <= 5

    @pytest.mark.asyncio
    async def test_concurrent_processing_timing(self):
        """Test that concurrent processing is faster than sequential."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            await asyncio.sleep(0.1)  # 100ms per item
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 6)]  # 5 items
        config = BatchProcessorConfig(batch_size=5)  # All concurrent
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        # With 5 items at 100ms each, concurrent should be ~100ms, sequential ~500ms
        # We'll verify it's less than 300ms (safety margin)
        assert results.duration_seconds < 0.3
        assert results.successful == 5

    @pytest.mark.asyncio
    async def test_concurrent_processing_multiple_batches(self):
        """Test processing multiple batches sequentially."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            await asyncio.sleep(0.01)
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 26)]  # 25 items
        config = BatchProcessorConfig(batch_size=10)  # 3 batches (10, 10, 5)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        assert results.total_items == 25
        assert results.successful == 25
        assert len(results.results) == 25


class TestErrorHandling:
    """Test error handling and resilience."""

    @pytest.mark.asyncio
    async def test_continue_on_error_enabled(self):
        """Test that continue_on_error=True processes all items despite errors."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            if item["id"] == 3:
                raise ValueError("Simulated error for item 3")
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 6)]  # 5 items, item 3 fails
        config = BatchProcessorConfig(batch_size=10, continue_on_error=True)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        assert results.total_items == 5
        assert results.successful == 4  # 4 succeeded
        assert results.failed == 1  # 1 failed
        assert len(results.results) == 5
        # Find the failed item
        failed_items = [r for r in results.results if r.status == ItemStatus.ERROR]
        assert len(failed_items) == 1
        assert failed_items[0].resource_id == 3
        assert "Simulated error" in failed_items[0].error

    @pytest.mark.asyncio
    async def test_continue_on_error_disabled(self):
        """Test that continue_on_error=False stops on first error."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            if item["id"] == 2:
                raise ValueError("Simulated error for item 2")
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 6)]  # 5 items, item 2 fails
        config = BatchProcessorConfig(batch_size=10, continue_on_error=False)
        processor = BatchProcessor(config=config)

        # Should raise the exception
        with pytest.raises(ValueError, match="Simulated error for item 2"):
            await processor.process_batch(
                items=items,
                process_fn=process_item,
                operation_type=OperationType.TOGGLE_HOSTS,
            )

    @pytest.mark.asyncio
    async def test_mixed_success_and_errors(self):
        """Test processing with mixed success and errors."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            if item["id"] % 2 == 0:  # Even IDs fail
                raise ValueError(f"Error for item {item['id']}")
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 11)]  # 10 items, 5 succeed, 5 fail
        config = BatchProcessorConfig(batch_size=10, continue_on_error=True)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        assert results.total_items == 10
        assert results.successful == 5  # Odd IDs (1,3,5,7,9)
        assert results.failed == 5  # Even IDs (2,4,6,8,10)

    @pytest.mark.asyncio
    async def test_all_items_fail(self):
        """Test graceful handling when all items fail."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            raise ValueError(f"Error for item {item['id']}")

        items = [{"id": i} for i in range(1, 6)]  # 5 items, all fail
        config = BatchProcessorConfig(batch_size=10, continue_on_error=True)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        assert results.total_items == 5
        assert results.successful == 0
        assert results.failed == 5
        assert all(r.status == ItemStatus.ERROR for r in results.results)

    @pytest.mark.asyncio
    async def test_error_reporting(self):
        """Test that error details are captured in results."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            if item["id"] == 2:
                raise ValueError("Specific error message for debugging")
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": 1}, {"id": 2}, {"id": 3}]
        config = BatchProcessorConfig(batch_size=10, continue_on_error=True)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        failed_item = [r for r in results.results if r.resource_id == 2][0]
        assert failed_item.status == ItemStatus.ERROR
        assert "Specific error message for debugging" in failed_item.error


class TestDryRunMode:
    """Test dry-run simulation functionality."""

    @pytest.mark.asyncio
    async def test_dry_run_mode_skips_execution(self):
        """Test that dry_run=True does not execute actual processing."""
        process_fn_called = False

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            nonlocal process_fn_called
            process_fn_called = True
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 6)]
        config = BatchProcessorConfig(batch_size=10, dry_run=True)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        # Dry run should not call process_fn
        assert not process_fn_called
        assert results.dry_run is True
        assert results.total_items == 5

    @pytest.mark.asyncio
    async def test_dry_run_mode_returns_preview(self):
        """Test that dry_run mode returns preview of changes."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="enable",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 4)]
        config = BatchProcessorConfig(batch_size=10, dry_run=True)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        assert results.dry_run is True
        assert results.total_items == 3
        # All items should be SKIPPED in dry-run mode
        assert all(r.status == ItemStatus.SKIPPED for r in results.results)

    @pytest.mark.asyncio
    async def test_dry_run_mode_validates_items(self):
        """Test that dry_run mode validates items without processing."""
        items = [{"id": i, "name": f"item-{i}"} for i in range(1, 6)]
        config = BatchProcessorConfig(batch_size=10, dry_run=True)
        processor = BatchProcessor(config=config)

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        # Dry run should validate all items
        assert results.total_items == 5
        assert results.dry_run is True
        assert len(results.results) == 5


class TestProgressTracking:
    """Test progress tracking and result aggregation."""

    @pytest.mark.asyncio
    async def test_result_aggregation(self):
        """Test that results are correctly aggregated."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.CERTIFICATES,
                action="renew",
                status=ItemStatus.SUCCESS,
                details={"domain": f"example{item['id']}.com"},
            )

        items = [{"id": i} for i in range(1, 6)]
        config = BatchProcessorConfig(batch_size=10)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.RENEW_CERTIFICATES,
        )

        assert results.operation == OperationType.RENEW_CERTIFICATES
        assert results.total_items == 5
        assert results.successful == 5
        assert results.failed == 0
        assert len(results.results) == 5
        # Verify details are preserved
        assert all(r.details is not None for r in results.results)

    @pytest.mark.asyncio
    async def test_duration_tracking(self):
        """Test that operation duration is tracked."""

        async def process_item(item: dict[str, Any]) -> BulkOperationItemResult:
            await asyncio.sleep(0.05)  # 50ms per item
            return BulkOperationItemResult(
                resource_id=item["id"],
                resource_type=ResourceType.PROXY_HOSTS,
                action="test",
                status=ItemStatus.SUCCESS,
            )

        items = [{"id": i} for i in range(1, 4)]  # 3 items
        config = BatchProcessorConfig(batch_size=10)
        processor = BatchProcessor(config=config)

        results = await processor.process_batch(
            items=items,
            process_fn=process_item,
            operation_type=OperationType.TOGGLE_HOSTS,
        )

        # Duration should be captured
        assert results.duration_seconds > 0
        # Should be roughly 50ms (concurrent) not 150ms (sequential)
        assert results.duration_seconds < 0.2  # Safety margin


class TestEdgeCases:
    """Test edge cases and validation."""

    def test_invalid_batch_size_negative(self):
        """Test that negative batch_size is rejected."""
        with pytest.raises(ValidationError):
            BatchProcessorConfig(batch_size=-1)

    def test_invalid_batch_size_zero(self):
        """Test that zero batch_size is rejected."""
        with pytest.raises(ValidationError):
            BatchProcessorConfig(batch_size=0)

    def test_batch_size_minimum_valid(self):
        """Test that batch_size=1 is valid."""
        config = BatchProcessorConfig(batch_size=1)
        assert config.batch_size == 1

    def test_batch_size_maximum_valid(self):
        """Test that batch_size=50 is valid."""
        config = BatchProcessorConfig(batch_size=50)
        assert config.batch_size == 50
