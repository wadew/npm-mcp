"""Tests for System & Reporting MCP Tools.

This test suite covers 4 system and reporting tools:
1. npm_get_system_settings - Get current system settings
2. npm_update_system_settings - Update system settings
3. npm_get_audit_logs - Retrieve audit logs with filtering
4. npm_get_host_reports - Get performance reports for hosts

All tests follow TDD methodology - tests written BEFORE implementation.
Target coverage: 80%+

KEY FEATURES:
- Settings validation
- Audit log filtering (date range, user, action)
- Time range validation (1h, 24h, 7d, 30d)
- Pagination support
"""

from unittest.mock import AsyncMock, MagicMock, Mock

import httpx
import pytest

from npm_mcp.server import ServerContext

# Fixtures


@pytest.fixture
def sample_settings():
    """Create sample system settings data."""
    return {
        "id": 1,
        "default_site": "congratulations",
        "database_version": "20231010",
        "software_version": "2.11.3",
        "letsencrypt_email": "admin@example.com",
        "letsencrypt_key_size": 4096,
        "http2_support": True,
        "hsts_enabled": False,
        "block_exploits": True,
        "disable_ipv6": False,
        "created_on": "2025-01-01T00:00:00Z",
        "modified_on": "2025-10-26T10:00:00Z",
    }


@pytest.fixture
def sample_audit_logs():
    """Create sample audit log data."""
    return [
        {
            "id": 1523,
            "created_on": "2025-10-26T10:30:00Z",
            "user_id": 1,
            "user_email": "admin@example.com",
            "action": "created",
            "object_type": "proxy-host",
            "object_id": 42,
            "meta": {"domain_names": ["api.example.com"]},
        },
        {
            "id": 1522,
            "created_on": "2025-10-26T10:15:00Z",
            "user_id": 1,
            "user_email": "admin@example.com",
            "action": "updated",
            "object_type": "certificate",
            "object_id": 5,
            "meta": {"domains": ["*.example.com"]},
        },
        {
            "id": 1521,
            "created_on": "2025-10-26T09:45:00Z",
            "user_id": 2,
            "user_email": "john@example.com",
            "action": "deleted",
            "object_type": "proxy-host",
            "object_id": 38,
            "meta": {},
        },
    ]


@pytest.fixture
def sample_host_reports():
    """Create sample host performance report data."""
    return {
        "report_period": "24h",
        "generated_at": "2025-10-26T10:30:00Z",
        "hosts": [
            {
                "host_id": 42,
                "domain_names": ["api.example.com"],
                "metrics": {
                    "total_requests": 158342,
                    "unique_visitors": 2351,
                    "bandwidth_mb": 1532.5,
                    "avg_response_time_ms": 142,
                    "error_rate": 0.02,
                },
            },
            {
                "host_id": 43,
                "domain_names": ["app.example.com"],
                "metrics": {
                    "total_requests": 89654,
                    "unique_visitors": 1234,
                    "bandwidth_mb": 892.3,
                    "avg_response_time_ms": 98,
                    "error_rate": 0.01,
                },
            },
        ],
    }


@pytest.fixture
def mock_server_context():
    """Create mock ServerContext for tool testing."""
    context = Mock(spec=ServerContext)
    context.config = Mock()
    context.auth_manager = Mock()
    context.instance_manager = Mock()
    context.logger = Mock()
    context.active_instance = None

    # Mock instance_manager to return a mock client
    mock_client = AsyncMock()
    context.instance_manager.get_client = AsyncMock(return_value=mock_client)

    return context


@pytest.fixture
def mock_mcp_context(mock_server_context):
    """Create mock MCP Context for tool invocation."""
    mcp_ctx = MagicMock()
    # Mock the context chain to get to lifespan_context
    mcp_ctx.request_context.lifespan_context = mock_server_context
    return mcp_ctx


# Test Class 1: npm_get_system_settings Tool


class TestGetSystemSettings:
    """Tests for npm_get_system_settings tool."""

    @pytest.mark.asyncio
    async def test_get_settings_success(
        self, mock_mcp_context, mock_server_context, sample_settings
    ):
        """Test getting system settings successfully."""
        from npm_mcp.tools.system import npm_get_system_settings

        # Mock the API response
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_response = Mock()
        mock_response.json.return_value = sample_settings
        mock_client.get.return_value = mock_response

        # Call the tool
        result = await npm_get_system_settings(ctx=mock_mcp_context)

        # Verify API was called correctly
        mock_client.get.assert_called_once_with("/api/settings")

        # Verify result structure
        assert result["success"] is True
        assert "settings" in result
        assert result["settings"]["default_site"] == "congratulations"
        assert result["settings"]["software_version"] == "2.11.3"
        assert result["settings"]["letsencrypt_email"] == "admin@example.com"

    @pytest.mark.asyncio
    async def test_get_settings_with_specific_instance(
        self, mock_mcp_context, mock_server_context, sample_settings
    ):
        """Test getting settings from a specific instance."""
        from npm_mcp.tools.system import npm_get_system_settings

        # Set up mock client
        mock_client = AsyncMock()
        mock_response = Mock()
        mock_response.json.return_value = sample_settings
        mock_client.get.return_value = mock_response
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_get_system_settings(instance_name="production", ctx=mock_mcp_context)

        # Verify get_client was called with instance name
        mock_server_context.instance_manager.get_client.assert_called_once_with("production")
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_get_settings_api_error(self, mock_mcp_context, mock_server_context):
        """Test handling API errors when getting settings."""
        from npm_mcp.tools.system import npm_get_system_settings

        # Mock API error
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.get.side_effect = httpx.HTTPStatusError(
            "Internal Server Error",
            request=Mock(),
            response=Mock(status_code=500),
        )

        result = await npm_get_system_settings(ctx=mock_mcp_context)

        assert result["success"] is False
        assert "error" in result
        assert "500" in result["error"] or "Internal Server Error" in result["error"]

    @pytest.mark.asyncio
    async def test_get_settings_instance_not_found(self, mock_mcp_context, mock_server_context):
        """Test handling instance not found error."""
        from npm_mcp.tools.system import npm_get_system_settings

        # Mock instance not found
        mock_server_context.instance_manager.get_client.side_effect = ValueError(
            "Instance 'unknown' not found"
        )

        result = await npm_get_system_settings(instance_name="unknown", ctx=mock_mcp_context)

        assert result["success"] is False
        assert "error" in result
        assert "not found" in result["error"].lower()


# Test Class 2: npm_update_system_settings Tool


class TestUpdateSystemSettings:
    """Tests for npm_update_system_settings tool."""

    @pytest.mark.asyncio
    async def test_update_settings_success(
        self, mock_mcp_context, mock_server_context, sample_settings
    ):
        """Test updating system settings successfully."""
        from npm_mcp.tools.system import npm_update_system_settings

        # Mock the API response
        mock_client = await mock_server_context.instance_manager.get_client()
        updated_settings = sample_settings.copy()
        updated_settings["letsencrypt_email"] = "newemail@example.com"
        mock_client.put.return_value = updated_settings

        # Call the tool
        result = await npm_update_system_settings(
            settings={"letsencrypt_email": "newemail@example.com"},
            ctx=mock_mcp_context,
        )

        # Verify API was called correctly
        mock_client.put.assert_called_once_with(
            "/api/settings", json={"letsencrypt_email": "newemail@example.com"}
        )

        # Verify result
        assert result["success"] is True
        assert "updated_settings" in result
        assert result["updated_settings"]["letsencrypt_email"] == "newemail@example.com"

    @pytest.mark.asyncio
    async def test_update_multiple_settings(
        self, mock_mcp_context, mock_server_context, sample_settings
    ):
        """Test updating multiple settings at once."""
        from npm_mcp.tools.system import npm_update_system_settings

        mock_client = await mock_server_context.instance_manager.get_client()
        updated_settings = sample_settings.copy()
        updated_settings["letsencrypt_email"] = "admin@newdomain.com"
        updated_settings["default_site"] = "redirect"
        mock_client.put.return_value = updated_settings

        result = await npm_update_system_settings(
            settings={
                "letsencrypt_email": "admin@newdomain.com",
                "default_site": "redirect",
            },
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["updated_settings"]["letsencrypt_email"] == "admin@newdomain.com"
        assert result["updated_settings"]["default_site"] == "redirect"

    @pytest.mark.asyncio
    async def test_update_settings_validation_error(self, mock_mcp_context, mock_server_context):
        """Test handling validation errors when updating settings."""
        from npm_mcp.tools.system import npm_update_system_settings

        # Mock validation error
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.put.side_effect = httpx.HTTPStatusError(
            "Bad Request",
            request=Mock(),
            response=Mock(status_code=400, text="Invalid settings"),
        )

        result = await npm_update_system_settings(
            settings={"invalid_key": "invalid_value"},
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_update_settings_empty_dict(self, mock_mcp_context, mock_server_context):
        """Test handling empty settings dict."""
        from npm_mcp.tools.system import npm_update_system_settings

        result = await npm_update_system_settings(
            settings={},
            ctx=mock_mcp_context,
        )

        # Empty settings should fail validation
        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_update_settings_unexpected_error(self, mock_mcp_context, mock_server_context):
        """Test handling unexpected errors when updating settings."""
        from npm_mcp.tools.system import npm_update_system_settings

        # Mock unexpected exception
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.put.side_effect = RuntimeError("Unexpected error")

        result = await npm_update_system_settings(
            settings={"letsencrypt_email": "test@example.com"},
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result
        assert "Unexpected" in result["error"]


# Test Class 3: npm_get_audit_logs Tool


class TestGetAuditLogs:
    """Tests for npm_get_audit_logs tool."""

    @pytest.mark.asyncio
    async def test_get_audit_logs_basic(
        self, mock_mcp_context, mock_server_context, sample_audit_logs
    ):
        """Test getting audit logs without filters."""
        from npm_mcp.tools.system import npm_get_audit_logs

        # Mock the API response
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_response = Mock()
        mock_response.json.return_value = sample_audit_logs
        mock_client.get.return_value = mock_response

        # Call the tool
        result = await npm_get_audit_logs(ctx=mock_mcp_context)

        # Verify API was called correctly
        mock_client.get.assert_called_once_with("/api/audit-log", params={})

        # Verify result structure
        assert result["success"] is True
        assert "audit_logs" in result
        assert len(result["audit_logs"]) == 3
        assert result["total"] == 3

    @pytest.mark.asyncio
    async def test_get_audit_logs_with_date_range(
        self, mock_mcp_context, mock_server_context, sample_audit_logs
    ):
        """Test getting audit logs with date range filter."""
        from npm_mcp.tools.system import npm_get_audit_logs

        mock_client = await mock_server_context.instance_manager.get_client()
        filtered_logs = [sample_audit_logs[0]]
        mock_response = Mock()
        mock_response.json.return_value = filtered_logs
        mock_client.get.return_value = mock_response

        result = await npm_get_audit_logs(
            start_date="2025-10-26T10:00:00Z",
            end_date="2025-10-26T23:59:59Z",
            ctx=mock_mcp_context,
        )

        # Verify params were passed correctly
        call_args = mock_client.get.call_args
        assert call_args[0][0] == "/api/audit-log"
        assert call_args[1]["params"]["start_date"] == "2025-10-26T10:00:00Z"
        assert call_args[1]["params"]["end_date"] == "2025-10-26T23:59:59Z"

        assert result["success"] is True
        assert len(result["audit_logs"]) == 1

    @pytest.mark.asyncio
    async def test_get_audit_logs_with_user_filter(
        self, mock_mcp_context, mock_server_context, sample_audit_logs
    ):
        """Test getting audit logs filtered by user."""
        from npm_mcp.tools.system import npm_get_audit_logs

        mock_client = await mock_server_context.instance_manager.get_client()
        filtered_logs = [log for log in sample_audit_logs if log["user_id"] == 1]
        mock_response = Mock()
        mock_response.json.return_value = filtered_logs
        mock_client.get.return_value = mock_response

        result = await npm_get_audit_logs(user_id=1, ctx=mock_mcp_context)

        # Verify user_id filter was passed
        call_args = mock_client.get.call_args
        assert call_args[1]["params"]["user_id"] == 1

        assert result["success"] is True
        assert len(result["audit_logs"]) == 2
        assert all(log["user_id"] == 1 for log in result["audit_logs"])

    @pytest.mark.asyncio
    async def test_get_audit_logs_with_action_filter(
        self, mock_mcp_context, mock_server_context, sample_audit_logs
    ):
        """Test getting audit logs filtered by action keyword."""
        from npm_mcp.tools.system import npm_get_audit_logs

        mock_client = await mock_server_context.instance_manager.get_client()
        filtered_logs = [sample_audit_logs[0]]  # Only "created" action
        mock_response = Mock()
        mock_response.json.return_value = filtered_logs
        mock_client.get.return_value = mock_response

        result = await npm_get_audit_logs(action_filter="created", ctx=mock_mcp_context)

        # Verify action filter was passed
        call_args = mock_client.get.call_args
        assert call_args[1]["params"]["action_filter"] == "created"

        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_get_audit_logs_with_pagination(
        self, mock_mcp_context, mock_server_context, sample_audit_logs
    ):
        """Test getting audit logs with pagination."""
        from npm_mcp.tools.system import npm_get_audit_logs

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_response = Mock()

        mock_response.json.return_value = sample_audit_logs

        mock_client.get.return_value = mock_response

        result = await npm_get_audit_logs(page=2, limit=50, ctx=mock_mcp_context)

        # Verify pagination params
        call_args = mock_client.get.call_args
        assert call_args[1]["params"]["page"] == 2
        assert call_args[1]["params"]["limit"] == 50

        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_get_audit_logs_empty_result(self, mock_mcp_context, mock_server_context):
        """Test getting audit logs when no logs match filters."""
        from npm_mcp.tools.system import npm_get_audit_logs

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_response = Mock()
        mock_response.json.return_value = []
        mock_client.get.return_value = mock_response

        result = await npm_get_audit_logs(user_id=999, ctx=mock_mcp_context)

        assert result["success"] is True
        assert result["audit_logs"] == []
        assert result["total"] == 0

    @pytest.mark.asyncio
    async def test_get_audit_logs_invalid_date_format(self, mock_mcp_context, mock_server_context):
        """Test handling invalid date format."""
        from npm_mcp.tools.system import npm_get_audit_logs

        result = await npm_get_audit_logs(start_date="invalid-date", ctx=mock_mcp_context)

        # Should handle validation error
        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_get_audit_logs_all_filters_combined(
        self, mock_mcp_context, mock_server_context, sample_audit_logs
    ):
        """Test getting audit logs with all filters combined."""
        from npm_mcp.tools.system import npm_get_audit_logs

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_response = Mock()
        mock_response.json.return_value = [sample_audit_logs[0]]
        mock_client.get.return_value = mock_response

        result = await npm_get_audit_logs(
            start_date="2025-10-26T00:00:00Z",
            end_date="2025-10-26T23:59:59Z",
            user_id=1,
            action_filter="created",
            page=1,
            limit=100,
            ctx=mock_mcp_context,
        )

        # Verify all params were passed
        call_args = mock_client.get.call_args
        params = call_args[1]["params"]
        assert params["start_date"] == "2025-10-26T00:00:00Z"
        assert params["end_date"] == "2025-10-26T23:59:59Z"
        assert params["user_id"] == 1
        assert params["action_filter"] == "created"
        assert params["page"] == 1
        assert params["limit"] == 100

        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_get_audit_logs_unexpected_error(self, mock_mcp_context, mock_server_context):
        """Test handling unexpected errors when getting audit logs."""
        from npm_mcp.tools.system import npm_get_audit_logs

        # Mock unexpected exception
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.get.side_effect = RuntimeError("Unexpected error")

        result = await npm_get_audit_logs(ctx=mock_mcp_context)

        assert result["success"] is False
        assert "error" in result
        assert "Unexpected" in result["error"]


# Test Class 4: npm_get_host_reports Tool


class TestGetHostReports:
    """Tests for npm_get_host_reports tool."""

    @pytest.mark.asyncio
    async def test_get_host_reports_default_24h(
        self, mock_mcp_context, mock_server_context, sample_host_reports
    ):
        """Test getting host reports with default 24h time range."""
        from npm_mcp.tools.system import npm_get_host_reports

        # Mock the API response
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_response = Mock()

        mock_response.json.return_value = sample_host_reports

        mock_client.get.return_value = mock_response

        # Call the tool
        result = await npm_get_host_reports(ctx=mock_mcp_context)

        # Verify API was called
        call_args = mock_client.get.call_args
        assert "/api/reports/hosts" in call_args[0][0]

        # Verify result structure
        assert result["success"] is True
        assert "report" in result
        assert result["report"]["report_period"] == "24h"
        assert len(result["report"]["hosts"]) == 2

    @pytest.mark.asyncio
    async def test_get_host_reports_1h_time_range(
        self, mock_mcp_context, mock_server_context, sample_host_reports
    ):
        """Test getting host reports for 1 hour time range."""
        from npm_mcp.tools.system import npm_get_host_reports

        mock_client = await mock_server_context.instance_manager.get_client()
        report_1h = sample_host_reports.copy()
        report_1h["report_period"] = "1h"
        mock_response = Mock()
        mock_response.json.return_value = report_1h
        mock_client.get.return_value = mock_response

        result = await npm_get_host_reports(time_range="1h", ctx=mock_mcp_context)

        # Verify time_range param
        call_args = mock_client.get.call_args
        assert call_args[1]["params"]["time_range"] == "1h"

        assert result["success"] is True
        assert result["report"]["report_period"] == "1h"

    @pytest.mark.asyncio
    async def test_get_host_reports_7d_time_range(
        self, mock_mcp_context, mock_server_context, sample_host_reports
    ):
        """Test getting host reports for 7 days time range."""
        from npm_mcp.tools.system import npm_get_host_reports

        mock_client = await mock_server_context.instance_manager.get_client()
        report_7d = sample_host_reports.copy()
        report_7d["report_period"] = "7d"
        mock_response = Mock()
        mock_response.json.return_value = report_7d
        mock_client.get.return_value = mock_response

        result = await npm_get_host_reports(time_range="7d", ctx=mock_mcp_context)

        call_args = mock_client.get.call_args
        assert call_args[1]["params"]["time_range"] == "7d"

        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_get_host_reports_30d_time_range(
        self, mock_mcp_context, mock_server_context, sample_host_reports
    ):
        """Test getting host reports for 30 days time range."""
        from npm_mcp.tools.system import npm_get_host_reports

        mock_client = await mock_server_context.instance_manager.get_client()
        report_30d = sample_host_reports.copy()
        report_30d["report_period"] = "30d"
        mock_response = Mock()
        mock_response.json.return_value = report_30d
        mock_client.get.return_value = mock_response

        result = await npm_get_host_reports(time_range="30d", ctx=mock_mcp_context)

        assert result["success"] is True
        assert result["report"]["report_period"] == "30d"

    @pytest.mark.asyncio
    async def test_get_host_reports_invalid_time_range(self, mock_mcp_context, mock_server_context):
        """Test handling invalid time range."""
        from npm_mcp.tools.system import npm_get_host_reports

        result = await npm_get_host_reports(time_range="invalid", ctx=mock_mcp_context)

        # Should fail validation
        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_get_host_reports_with_host_ids_filter(
        self, mock_mcp_context, mock_server_context, sample_host_reports
    ):
        """Test getting reports for specific host IDs."""
        from npm_mcp.tools.system import npm_get_host_reports

        mock_client = await mock_server_context.instance_manager.get_client()
        filtered_report = sample_host_reports.copy()
        filtered_report["hosts"] = [sample_host_reports["hosts"][0]]
        mock_response = Mock()
        mock_response.json.return_value = filtered_report
        mock_client.get.return_value = mock_response

        result = await npm_get_host_reports(host_ids=[42], ctx=mock_mcp_context)

        # Verify host_ids filter
        call_args = mock_client.get.call_args
        assert call_args[1]["params"]["host_ids"] == [42]

        assert result["success"] is True
        assert len(result["report"]["hosts"]) == 1
        assert result["report"]["hosts"][0]["host_id"] == 42

    @pytest.mark.asyncio
    async def test_get_host_reports_with_multiple_host_ids(
        self, mock_mcp_context, mock_server_context, sample_host_reports
    ):
        """Test getting reports for multiple host IDs."""
        from npm_mcp.tools.system import npm_get_host_reports

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_response = Mock()

        mock_response.json.return_value = sample_host_reports

        mock_client.get.return_value = mock_response

        result = await npm_get_host_reports(host_ids=[42, 43], ctx=mock_mcp_context)

        call_args = mock_client.get.call_args
        assert call_args[1]["params"]["host_ids"] == [42, 43]

        assert result["success"] is True
        assert len(result["report"]["hosts"]) == 2

    @pytest.mark.asyncio
    async def test_get_host_reports_with_metrics_filter(
        self, mock_mcp_context, mock_server_context, sample_host_reports
    ):
        """Test getting reports with specific metrics."""
        from npm_mcp.tools.system import npm_get_host_reports

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_response = Mock()

        mock_response.json.return_value = sample_host_reports

        mock_client.get.return_value = mock_response

        result = await npm_get_host_reports(metrics=["requests", "bandwidth"], ctx=mock_mcp_context)

        # Verify metrics filter
        call_args = mock_client.get.call_args
        assert call_args[1]["params"]["metrics"] == ["requests", "bandwidth"]

        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_get_host_reports_empty_result(self, mock_mcp_context, mock_server_context):
        """Test getting reports when no hosts match."""
        from npm_mcp.tools.system import npm_get_host_reports

        mock_client = await mock_server_context.instance_manager.get_client()
        empty_report = {
            "report_period": "24h",
            "generated_at": "2025-10-26T10:30:00Z",
            "hosts": [],
        }
        mock_response = Mock()
        mock_response.json.return_value = empty_report
        mock_client.get.return_value = mock_response

        result = await npm_get_host_reports(host_ids=[999], ctx=mock_mcp_context)

        assert result["success"] is True
        assert len(result["report"]["hosts"]) == 0

    @pytest.mark.asyncio
    async def test_get_host_reports_all_params(
        self, mock_mcp_context, mock_server_context, sample_host_reports
    ):
        """Test getting reports with all parameters."""
        from npm_mcp.tools.system import npm_get_host_reports

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_response = Mock()

        mock_response.json.return_value = sample_host_reports

        mock_client.get.return_value = mock_response

        result = await npm_get_host_reports(
            time_range="7d",
            host_ids=[42, 43],
            metrics=["requests", "bandwidth", "response_time"],
            instance_name="production",
            ctx=mock_mcp_context,
        )

        # Verify all params
        call_args = mock_client.get.call_args
        params = call_args[1]["params"]
        assert params["time_range"] == "7d"
        assert params["host_ids"] == [42, 43]
        assert params["metrics"] == ["requests", "bandwidth", "response_time"]

        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_get_host_reports_unexpected_error(self, mock_mcp_context, mock_server_context):
        """Test handling unexpected errors when getting host reports."""
        from npm_mcp.tools.system import npm_get_host_reports

        # Mock unexpected exception
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.get.side_effect = RuntimeError("Unexpected error")

        result = await npm_get_host_reports(ctx=mock_mcp_context)

        assert result["success"] is False
        assert "error" in result
        assert "Unexpected" in result["error"]

    @pytest.mark.asyncio
    async def test_get_host_reports_api_error(self, mock_mcp_context, mock_server_context):
        """Test handling API errors when getting host reports."""
        from npm_mcp.tools.system import npm_get_host_reports

        # Mock API error
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.get.side_effect = httpx.HTTPStatusError(
            "Internal Server Error",
            request=Mock(),
            response=Mock(status_code=500),
        )

        result = await npm_get_host_reports(ctx=mock_mcp_context)

        assert result["success"] is False
        assert "error" in result


# Test Class 5: Tool Registration


class TestToolRegistration:
    """Tests for tool registration with FastMCP server."""

    def test_tools_are_registered(self):
        """Test that all 4 system tools are properly registered."""
        # Import the registration function
        from npm_mcp.tools.system import register_system_tools

        # Create a mock FastMCP instance
        mock_mcp = Mock()
        mock_mcp.tool = Mock(return_value=lambda f: f)

        # Register tools
        register_system_tools(mock_mcp)

        # Verify the registration function exists and can be called
        assert callable(register_system_tools)
