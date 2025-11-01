"""
Comprehensive test suite for Stream Management MCP Tools.

This module tests all stream management tools following TDD methodology:
- npm_list_streams
- npm_manage_stream

Test Coverage:
- Happy path scenarios
- Edge cases and boundary conditions
- Error handling
- Parameter validation
- Integration with InstanceManager and NPM client
"""

from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

# Test fixtures


@pytest.fixture
def mock_server_context() -> MagicMock:
    """Create a mock ServerContext for testing."""
    context = MagicMock()
    context.logger = MagicMock()
    context.instance_manager = MagicMock()
    context.config = MagicMock()
    return context


@pytest.fixture
def mock_mcp_context(mock_server_context: MagicMock) -> MagicMock:
    """Create a mock MCP Context for testing."""
    ctx = MagicMock()
    ctx.request_context = MagicMock()
    ctx.request_context.lifespan_context = mock_server_context
    return ctx


@pytest.fixture
def sample_stream_tcp() -> dict[str, Any]:
    """Sample TCP stream data."""
    return {
        "id": 10,
        "incoming_port": 3306,
        "forwarding_host": "192.168.1.50",
        "forwarding_port": 3306,
        "tcp_forwarding": True,
        "udp_forwarding": False,
        "enabled": True,
        "certificate_id": None,
        "created_on": datetime.now(UTC).isoformat(),
        "modified_on": datetime.now(UTC).isoformat(),
        "meta": {},
    }


@pytest.fixture
def sample_stream_udp() -> dict[str, Any]:
    """Sample UDP stream data."""
    return {
        "id": 11,
        "incoming_port": 53,
        "forwarding_host": "192.168.1.51",
        "forwarding_port": 53,
        "tcp_forwarding": False,
        "udp_forwarding": True,
        "enabled": True,
        "certificate_id": None,
        "created_on": datetime.now(UTC).isoformat(),
        "meta": {},
    }


@pytest.fixture
def sample_stream_both() -> dict[str, Any]:
    """Sample stream with both TCP and UDP."""
    return {
        "id": 12,
        "incoming_port": 5353,
        "forwarding_host": "192.168.1.52",
        "forwarding_port": 5353,
        "tcp_forwarding": True,
        "udp_forwarding": True,
        "enabled": True,
        "certificate_id": None,
        "created_on": datetime.now(UTC).isoformat(),
        "meta": {},
    }


@pytest.fixture
def sample_stream_disabled() -> dict[str, Any]:
    """Sample disabled stream."""
    return {
        "id": 13,
        "incoming_port": 5432,
        "forwarding_host": "192.168.1.53",
        "forwarding_port": 5432,
        "tcp_forwarding": True,
        "udp_forwarding": False,
        "enabled": False,
        "certificate_id": None,
        "created_on": datetime.now(UTC).isoformat(),
        "meta": {},
    }


# ============================================================================
# Tests for npm_list_streams
# ============================================================================


class TestListStreams:
    """Test suite for npm_list_streams tool."""

    @pytest.mark.asyncio
    async def test_list_all_streams(
        self, mock_mcp_context: MagicMock, mock_server_context: MagicMock, sample_stream_tcp: dict
    ):
        """Test listing all streams."""
        from npm_mcp.tools.stream import npm_list_streams

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_stream_tcp])
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_list_streams(mock_mcp_context)

        assert result["success"] is True
        assert len(result["streams"]) == 1
        assert result["total"] == 1
        assert result["enabled_count"] == 1
        mock_client.get.assert_called_once_with("/api/nginx/streams")

    @pytest.mark.asyncio
    async def test_list_streams_multiple(
        self,
        mock_mcp_context: MagicMock,
        mock_server_context: MagicMock,
        sample_stream_tcp: dict,
        sample_stream_udp: dict,
    ):
        """Test listing multiple streams."""
        from npm_mcp.tools.stream import npm_list_streams

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_stream_tcp, sample_stream_udp])
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_list_streams(mock_mcp_context)

        assert result["success"] is True
        assert len(result["streams"]) == 2
        assert result["total"] == 2

    @pytest.mark.asyncio
    async def test_list_streams_filter_tcp(
        self,
        mock_mcp_context: MagicMock,
        mock_server_context: MagicMock,
        sample_stream_tcp: dict,
        sample_stream_udp: dict,
        sample_stream_both: dict,
    ):
        """Test filtering streams by TCP protocol."""
        from npm_mcp.tools.stream import npm_list_streams

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(
            return_value=[sample_stream_tcp, sample_stream_udp, sample_stream_both]
        )
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_list_streams(mock_mcp_context, protocol="tcp")

        assert result["success"] is True
        assert len(result["streams"]) == 2  # TCP-only and Both
        stream_ids = {s["id"] for s in result["streams"]}
        assert stream_ids == {10, 12}

    @pytest.mark.asyncio
    async def test_list_streams_filter_udp(
        self,
        mock_mcp_context: MagicMock,
        mock_server_context: MagicMock,
        sample_stream_tcp: dict,
        sample_stream_udp: dict,
        sample_stream_both: dict,
    ):
        """Test filtering streams by UDP protocol."""
        from npm_mcp.tools.stream import npm_list_streams

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(
            return_value=[sample_stream_tcp, sample_stream_udp, sample_stream_both]
        )
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_list_streams(mock_mcp_context, protocol="udp")

        assert result["success"] is True
        assert len(result["streams"]) == 2  # UDP-only and Both
        stream_ids = {s["id"] for s in result["streams"]}
        assert stream_ids == {11, 12}

    @pytest.mark.asyncio
    async def test_list_streams_enabled_only(
        self,
        mock_mcp_context: MagicMock,
        mock_server_context: MagicMock,
        sample_stream_tcp: dict,
        sample_stream_disabled: dict,
    ):
        """Test filtering by enabled streams only."""
        from npm_mcp.tools.stream import npm_list_streams

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_stream_tcp, sample_stream_disabled])
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_list_streams(mock_mcp_context, enabled_only=True)

        assert result["success"] is True
        assert len(result["streams"]) == 1
        assert result["streams"][0]["id"] == 10
        assert result["enabled_count"] == 1
        assert result["total"] == 2  # Total before filtering

    @pytest.mark.asyncio
    async def test_list_streams_empty(
        self, mock_mcp_context: MagicMock, mock_server_context: MagicMock
    ):
        """Test listing when no streams exist."""
        from npm_mcp.tools.stream import npm_list_streams

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[])
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_list_streams(mock_mcp_context)

        assert result["success"] is True
        assert result["streams"] == []
        assert result["total"] == 0
        assert result["enabled_count"] == 0

    @pytest.mark.asyncio
    async def test_list_streams_specific_instance(
        self, mock_mcp_context: MagicMock, mock_server_context: MagicMock, sample_stream_tcp: dict
    ):
        """Test listing from a specific instance."""
        from npm_mcp.tools.stream import npm_list_streams

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_stream_tcp])
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_list_streams(mock_mcp_context, instance_name="production")

        assert result["success"] is True
        mock_server_context.instance_manager.get_client.assert_called_once_with("production")

    @pytest.mark.asyncio
    async def test_list_streams_api_error(
        self, mock_mcp_context: MagicMock, mock_server_context: MagicMock
    ):
        """Test handling API errors."""
        from npm_mcp.tools.stream import npm_list_streams

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=Exception("API Error"))
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_list_streams(mock_mcp_context)

        assert result["success"] is False
        assert "error" in result
        assert "API Error" in result["error"]


# ============================================================================
# Tests for npm_manage_stream - CREATE
# ============================================================================


class TestManageStreamCreate:
    """Test suite for npm_manage_stream CREATE operation."""

    @pytest.mark.asyncio
    async def test_create_tcp_stream(
        self, mock_mcp_context: MagicMock, mock_server_context: MagicMock, sample_stream_tcp: dict
    ):
        """Test creating a TCP stream."""
        from npm_mcp.tools.stream import npm_manage_stream

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=sample_stream_tcp)
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="create",
            incoming_port=3306,
            forwarding_host="192.168.1.50",
            forwarding_port=3306,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert result["success"] is True
        assert result["operation"] == "create"
        assert result["stream"]["id"] == 10
        mock_client.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_udp_stream(
        self, mock_mcp_context: MagicMock, mock_server_context: MagicMock, sample_stream_udp: dict
    ):
        """Test creating a UDP stream."""
        from npm_mcp.tools.stream import npm_manage_stream

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=sample_stream_udp)
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="create",
            incoming_port=53,
            forwarding_host="192.168.1.51",
            forwarding_port=53,
            tcp_forwarding=False,
            udp_forwarding=True,
        )

        assert result["success"] is True
        assert result["stream"]["udp_forwarding"] is True

    @pytest.mark.asyncio
    async def test_create_missing_parameters(self, mock_mcp_context: MagicMock):
        """Test create with missing required parameters."""
        from npm_mcp.tools.stream import npm_manage_stream

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="create",
            incoming_port=3306,
            # Missing forwarding_host and forwarding_port
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert result["success"] is False
        assert "error" in result
        assert "forwarding_host" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_create_invalid_port(self, mock_mcp_context: MagicMock):
        """Test create with invalid port number."""
        from npm_mcp.tools.stream import npm_manage_stream

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="create",
            incoming_port=65536,  # Invalid
            forwarding_host="192.168.1.50",
            forwarding_port=3306,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert result["success"] is False
        assert "error" in result
        assert "port" in result["error"].lower()


# ============================================================================
# Tests for npm_manage_stream - UPDATE
# ============================================================================


class TestManageStreamUpdate:
    """Test suite for npm_manage_stream UPDATE operation."""

    @pytest.mark.asyncio
    async def test_update_stream_port(
        self, mock_mcp_context: MagicMock, mock_server_context: MagicMock, sample_stream_tcp: dict
    ):
        """Test updating stream port."""
        from npm_mcp.tools.stream import npm_manage_stream

        updated = sample_stream_tcp.copy()
        updated["forwarding_port"] = 3307
        mock_client = AsyncMock()
        mock_client.put = AsyncMock(return_value=updated)
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="update",
            stream_id=10,
            forwarding_port=3307,
        )

        assert result["success"] is True
        assert result["operation"] == "update"
        assert result["stream"]["forwarding_port"] == 3307

    @pytest.mark.asyncio
    async def test_update_missing_stream_id(self, mock_mcp_context: MagicMock):
        """Test update without stream_id."""
        from npm_mcp.tools.stream import npm_manage_stream

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="update",
            forwarding_port=3307,
        )

        assert result["success"] is False
        assert "stream_id" in result["error"].lower()


# ============================================================================
# Tests for npm_manage_stream - DELETE
# ============================================================================


class TestManageStreamDelete:
    """Test suite for npm_manage_stream DELETE operation."""

    @pytest.mark.asyncio
    async def test_delete_stream(self, mock_mcp_context: MagicMock, mock_server_context: MagicMock):
        """Test deleting a stream."""
        from npm_mcp.tools.stream import npm_manage_stream

        mock_client = AsyncMock()
        mock_client.delete = AsyncMock(return_value={})
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="delete",
            stream_id=10,
        )

        assert result["success"] is True
        assert result["operation"] == "delete"
        assert result["stream_id"] == 10
        mock_client.delete.assert_called_once_with("/api/nginx/streams/10")


# ============================================================================
# Tests for npm_manage_stream - ENABLE/DISABLE
# ============================================================================


class TestManageStreamEnableDisable:
    """Test suite for npm_manage_stream ENABLE/DISABLE operations."""

    @pytest.mark.asyncio
    async def test_enable_stream(
        self, mock_mcp_context: MagicMock, mock_server_context: MagicMock, sample_stream_tcp: dict
    ):
        """Test enabling a stream."""
        from npm_mcp.tools.stream import npm_manage_stream

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=sample_stream_tcp)
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="enable",
            stream_id=10,
        )

        assert result["success"] is True
        assert result["operation"] == "enable"
        mock_client.post.assert_called_once_with("/api/nginx/streams/10/enable")

    @pytest.mark.asyncio
    async def test_disable_stream(
        self,
        mock_mcp_context: MagicMock,
        mock_server_context: MagicMock,
        sample_stream_disabled: dict,
    ):
        """Test disabling a stream."""
        from npm_mcp.tools.stream import npm_manage_stream

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=sample_stream_disabled)
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="disable",
            stream_id=10,
        )

        assert result["success"] is True
        assert result["operation"] == "disable"
        mock_client.post.assert_called_once_with("/api/nginx/streams/10/disable")


# ============================================================================
# Tests for npm_manage_stream - ERROR HANDLING
# ============================================================================


class TestManageStreamErrors:
    """Test suite for npm_manage_stream error handling."""

    @pytest.mark.asyncio
    async def test_invalid_operation(self, mock_mcp_context: MagicMock):
        """Test handling invalid operation."""
        from npm_mcp.tools.stream import npm_manage_stream

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="invalid",  # type: ignore
            stream_id=10,
        )

        assert result["success"] is False
        assert "operation" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_api_error(self, mock_mcp_context: MagicMock, mock_server_context: MagicMock):
        """Test handling API errors."""
        from npm_mcp.tools.stream import npm_manage_stream

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(side_effect=Exception("Port in use"))
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_manage_stream(
            mock_mcp_context,
            operation="create",
            incoming_port=3306,
            forwarding_host="192.168.1.50",
            forwarding_port=3306,
            tcp_forwarding=True,
            udp_forwarding=False,
        )

        assert result["success"] is False
        assert "Port in use" in result["error"]


class TestStreamToolsAdditionalCoverage:
    """Additional tests to achieve 80% coverage for stream tools."""

    @pytest.mark.asyncio
    async def test_create_stream_missing_incoming_port(self, mock_mcp_context):
        """Test creating stream without incoming_port."""
        from npm_mcp.tools import stream

        # Act
        result = await stream.npm_manage_stream(
            operation="create",
            ctx=mock_mcp_context,
            forwarding_host="192.168.1.100",
            forwarding_port=3306,
            tcp_forwarding=True,
        )

        # Assert
        assert result["success"] is False
        assert "incoming_port" in result["error"]

    @pytest.mark.asyncio
    async def test_create_stream_missing_protocol(self, mock_mcp_context):
        """Test creating stream without tcp/udp forwarding."""
        from npm_mcp.tools import stream

        # Act
        result = await stream.npm_manage_stream(
            operation="create",
            ctx=mock_mcp_context,
            incoming_port=3306,
            forwarding_host="192.168.1.100",
            forwarding_port=3306,
        )

        # Assert
        assert result["success"] is False
        assert "tcp_forwarding or udp_forwarding" in result["error"]

    @pytest.mark.asyncio
    async def test_create_stream_invalid_forwarding_port(self, mock_mcp_context):
        """Test creating stream with invalid forwarding_port."""
        from npm_mcp.tools import stream

        # Act
        result = await stream.npm_manage_stream(
            operation="create",
            ctx=mock_mcp_context,
            incoming_port=3306,
            forwarding_host="192.168.1.100",
            forwarding_port=70000,  # Invalid port
            tcp_forwarding=True,
        )

        # Assert
        assert result["success"] is False
        assert "forwarding_port must be between 1 and 65535" in result["error"]
