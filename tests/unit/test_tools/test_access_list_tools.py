"""
Comprehensive test suite for Access List Management MCP Tools.

This module tests all access list management tools following TDD methodology:
- npm_list_access_lists
- npm_manage_access_list

Test Coverage:
- Happy path scenarios
- Edge cases and boundary conditions
- Error handling
- Parameter validation
- Integration with InstanceManager and NPM client
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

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
def sample_access_list_data():
    """Sample access list data for testing."""
    return {
        "id": 3,
        "name": "Office Network",
        "created_on": datetime.now().isoformat(),
        "modified_on": datetime.now().isoformat(),
        "satisfy_any": True,
        "pass_auth": False,
        "items": [
            {"directive": "allow", "address": "192.168.1.0/24"},
            {"directive": "allow", "address": "10.0.0.0/8"},
        ],
        "clients": [],
        "meta": {},
    }


@pytest.fixture
def sample_access_list_with_auth():
    """Sample access list with HTTP basic auth."""
    return {
        "id": 4,
        "name": "Protected Area",
        "created_on": datetime.now().isoformat(),
        "satisfy_any": False,
        "pass_auth": False,
        "items": [{"directive": "allow", "address": "all"}],
        "clients": [
            {"username": "admin", "password": "hashed_password"},
            {"username": "user1", "password": "hashed_password"},
        ],
        "meta": {},
    }


# ============================================================================
# Tests for npm_list_access_lists
# ============================================================================


class TestListAccessLists:
    """Test suite for npm_list_access_lists tool."""

    @pytest.mark.asyncio
    async def test_list_all_access_lists(
        self, mock_mcp_context, mock_server_context, sample_access_list_data
    ):
        """Test listing all access lists."""
        from npm_mcp.tools.access_list import npm_list_access_lists

        # Setup mock client
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_access_list_data])
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_access_lists(mock_mcp_context)

        # Verify
        assert result["success"] is True
        assert len(result["access_lists"]) == 1
        assert result["total"] == 1
        assert result["access_lists"][0]["id"] == 3
        assert result["access_lists"][0]["name"] == "Office Network"
        mock_client.get.assert_called_once_with("/api/nginx/access-lists")

    @pytest.mark.asyncio
    async def test_list_access_lists_multiple(
        self,
        mock_mcp_context,
        mock_server_context,
        sample_access_list_data,
        sample_access_list_with_auth,
    ):
        """Test listing multiple access lists."""
        from npm_mcp.tools.access_list import npm_list_access_lists

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(
            return_value=[sample_access_list_data, sample_access_list_with_auth]
        )
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_access_lists(mock_mcp_context)

        # Verify
        assert result["success"] is True
        assert len(result["access_lists"]) == 2
        assert result["total"] == 2
        assert result["access_lists"][0]["name"] == "Office Network"
        assert result["access_lists"][1]["name"] == "Protected Area"

    @pytest.mark.asyncio
    async def test_list_access_lists_with_client_counts(
        self, mock_mcp_context, mock_server_context, sample_access_list_with_auth
    ):
        """Test that access lists include client counts."""
        from npm_mcp.tools.access_list import npm_list_access_lists

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_access_list_with_auth])
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_access_lists(mock_mcp_context)

        # Verify
        assert result["success"] is True
        assert result["access_lists"][0]["client_count"] == 2
        assert len(result["access_lists"][0]["clients"]) == 2

    @pytest.mark.asyncio
    async def test_list_access_lists_empty_result(
        self, mock_mcp_context, mock_server_context
    ):
        """Test listing access lists when none exist."""
        from npm_mcp.tools.access_list import npm_list_access_lists

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[])
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_access_lists(mock_mcp_context)

        # Verify
        assert result["success"] is True
        assert result["access_lists"] == []
        assert result["total"] == 0

    @pytest.mark.asyncio
    async def test_list_access_lists_with_specific_instance(
        self, mock_mcp_context, mock_server_context, sample_access_list_data
    ):
        """Test listing access lists from a specific instance."""
        from npm_mcp.tools.access_list import npm_list_access_lists

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=[sample_access_list_data])
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_access_lists(
            mock_mcp_context, instance_name="production"
        )

        # Verify
        assert result["success"] is True
        mock_server_context.instance_manager.get_client.assert_called_once_with(
            "production"
        )

    @pytest.mark.asyncio
    async def test_list_access_lists_api_error(
        self, mock_mcp_context, mock_server_context
    ):
        """Test handling API errors when listing access lists."""
        from npm_mcp.tools.access_list import npm_list_access_lists

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(side_effect=Exception("API connection failed"))
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_list_access_lists(mock_mcp_context)

        # Verify
        assert result["success"] is False
        assert "error" in result
        assert "API connection failed" in result["error"]

    @pytest.mark.asyncio
    async def test_list_access_lists_instance_not_found(
        self, mock_mcp_context, mock_server_context
    ):
        """Test handling when instance is not found."""
        from npm_mcp.tools.access_list import npm_list_access_lists

        mock_server_context.instance_manager.get_client = AsyncMock(
            side_effect=ValueError("Instance 'nonexistent' not found")
        )

        # Execute
        result = await npm_list_access_lists(
            mock_mcp_context, instance_name="nonexistent"
        )

        # Verify
        assert result["success"] is False
        assert "Instance" in result["error"] or "not found" in result["error"]


# ============================================================================
# Tests for npm_manage_access_list - Create Operations
# ============================================================================


class TestManageAccessListCreate:
    """Test suite for npm_manage_access_list create operations."""

    @pytest.mark.asyncio
    async def test_create_access_list_ip_only(
        self, mock_mcp_context, mock_server_context, sample_access_list_data
    ):
        """Test creating an IP-based access list."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=sample_access_list_data)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context,
            operation="create",
            name="Office Network",
            satisfy_any=True,
            items=[
                {"directive": "allow", "address": "192.168.1.0/24"},
                {"directive": "allow", "address": "10.0.0.0/8"},
            ],
        )

        # Verify
        assert result["success"] is True
        assert result["operation"] == "create"
        assert result["access_list"]["name"] == "Office Network"
        assert result["access_list"]["satisfy_any"] is True
        assert len(result["access_list"]["items"]) == 2
        mock_client.post.assert_called_once()
        call_args = mock_client.post.call_args
        assert call_args[0][0] == "/api/nginx/access-lists"

    @pytest.mark.asyncio
    async def test_create_access_list_with_http_auth(
        self, mock_mcp_context, mock_server_context, sample_access_list_with_auth
    ):
        """Test creating an access list with HTTP basic authentication."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=sample_access_list_with_auth)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context,
            operation="create",
            name="Protected Area",
            satisfy_any=False,
            items=[{"directive": "allow", "address": "all"}],
            clients=[
                {"username": "admin", "password": "secure_password"},
                {"username": "user1", "password": "another_password"},
            ],
        )

        # Verify
        assert result["success"] is True
        assert result["access_list"]["name"] == "Protected Area"
        assert result["access_list"]["satisfy_any"] is False
        assert len(result["access_list"]["clients"]) == 2
        call_args = mock_client.post.call_args[1]["json"]
        assert "clients" in call_args
        assert len(call_args["clients"]) == 2

    @pytest.mark.asyncio
    async def test_create_access_list_ipv6_support(
        self, mock_mcp_context, mock_server_context
    ):
        """Test creating an access list with IPv6 addresses."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        access_list_data = {
            "id": 5,
            "name": "IPv6 Network",
            "satisfy_any": True,
            "items": [
                {"directive": "allow", "address": "2001:db8::/32"},
                {"directive": "allow", "address": "fe80::/10"},
            ],
        }

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=access_list_data)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context,
            operation="create",
            name="IPv6 Network",
            items=[
                {"directive": "allow", "address": "2001:db8::/32"},
                {"directive": "allow", "address": "fe80::/10"},
            ],
        )

        # Verify
        assert result["success"] is True
        assert result["access_list"]["items"][0]["address"] == "2001:db8::/32"

    @pytest.mark.asyncio
    async def test_create_access_list_deny_directive(
        self, mock_mcp_context, mock_server_context
    ):
        """Test creating an access list with deny directives."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        access_list_data = {
            "id": 6,
            "name": "Blocked Networks",
            "items": [
                {"directive": "deny", "address": "203.0.113.0/24"},
                {"directive": "allow", "address": "all"},
            ],
        }

        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value=access_list_data)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context,
            operation="create",
            name="Blocked Networks",
            items=[
                {"directive": "deny", "address": "203.0.113.0/24"},
                {"directive": "allow", "address": "all"},
            ],
        )

        # Verify
        assert result["success"] is True
        assert result["access_list"]["items"][0]["directive"] == "deny"

    @pytest.mark.asyncio
    async def test_create_access_list_missing_required_params(
        self, mock_mcp_context, mock_server_context
    ):
        """Test creating access list with missing required parameters."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        # Execute - missing name
        result = await npm_manage_access_list(
            mock_mcp_context,
            operation="create",
            items=[{"directive": "allow", "address": "192.168.1.0/24"}],
        )

        # Verify
        assert result["success"] is False
        assert "error" in result
        assert "name" in result["error"].lower() or "required" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_create_access_list_invalid_directive(
        self, mock_mcp_context, mock_server_context
    ):
        """Test creating access list with invalid directive."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context,
            operation="create",
            name="Invalid List",
            items=[{"directive": "invalid_directive", "address": "192.168.1.0/24"}],
        )

        # Verify
        assert result["success"] is False
        assert "error" in result


# ============================================================================
# Tests for npm_manage_access_list - Update Operations
# ============================================================================


class TestManageAccessListUpdate:
    """Test suite for npm_manage_access_list update operations."""

    @pytest.mark.asyncio
    async def test_update_access_list_name(
        self, mock_mcp_context, mock_server_context, sample_access_list_data
    ):
        """Test updating an access list's name."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        updated_list = sample_access_list_data.copy()
        updated_list["name"] = "Updated Office Network"

        mock_client = AsyncMock()
        mock_client.put = AsyncMock(return_value=updated_list)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context,
            operation="update",
            list_id=3,
            name="Updated Office Network",
        )

        # Verify
        assert result["success"] is True
        assert result["operation"] == "update"
        assert result["access_list"]["name"] == "Updated Office Network"
        mock_client.put.assert_called_once_with(
            "/api/nginx/access-lists/3", json={"name": "Updated Office Network"}
        )

    @pytest.mark.asyncio
    async def test_update_access_list_add_items(
        self, mock_mcp_context, mock_server_context, sample_access_list_data
    ):
        """Test updating an access list by adding items."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        updated_list = sample_access_list_data.copy()
        updated_list["items"].append({"directive": "allow", "address": "172.16.0.0/12"})

        mock_client = AsyncMock()
        mock_client.put = AsyncMock(return_value=updated_list)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context,
            operation="update",
            list_id=3,
            items=[
                {"directive": "allow", "address": "192.168.1.0/24"},
                {"directive": "allow", "address": "10.0.0.0/8"},
                {"directive": "allow", "address": "172.16.0.0/12"},
            ],
        )

        # Verify
        assert result["success"] is True
        assert len(result["access_list"]["items"]) == 3

    @pytest.mark.asyncio
    async def test_update_access_list_add_clients(
        self, mock_mcp_context, mock_server_context, sample_access_list_data
    ):
        """Test updating an access list by adding HTTP auth clients."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        updated_list = sample_access_list_data.copy()
        updated_list["clients"] = [{"username": "newuser", "password": "password"}]

        mock_client = AsyncMock()
        mock_client.put = AsyncMock(return_value=updated_list)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context,
            operation="update",
            list_id=3,
            clients=[{"username": "newuser", "password": "password"}],
        )

        # Verify
        assert result["success"] is True
        assert len(result["access_list"]["clients"]) == 1

    @pytest.mark.asyncio
    async def test_update_access_list_satisfy_any(
        self, mock_mcp_context, mock_server_context, sample_access_list_data
    ):
        """Test updating an access list's satisfy_any setting."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        updated_list = sample_access_list_data.copy()
        updated_list["satisfy_any"] = False

        mock_client = AsyncMock()
        mock_client.put = AsyncMock(return_value=updated_list)
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context, operation="update", list_id=3, satisfy_any=False
        )

        # Verify
        assert result["success"] is True
        assert result["access_list"]["satisfy_any"] is False

    @pytest.mark.asyncio
    async def test_update_access_list_missing_list_id(
        self, mock_mcp_context, mock_server_context
    ):
        """Test updating access list without providing list_id."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context, operation="update", name="Updated Name"
        )

        # Verify
        assert result["success"] is False
        assert "list_id" in result["error"].lower() or "required" in result[
            "error"
        ].lower()


# ============================================================================
# Tests for npm_manage_access_list - Delete Operations
# ============================================================================


class TestManageAccessListDelete:
    """Test suite for npm_manage_access_list delete operations."""

    @pytest.mark.asyncio
    async def test_delete_access_list(
        self, mock_mcp_context, mock_server_context
    ):
        """Test deleting an access list."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        mock_client = AsyncMock()
        mock_client.delete = AsyncMock(return_value={"success": True})
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context, operation="delete", list_id=3
        )

        # Verify
        assert result["success"] is True
        assert result["operation"] == "delete"
        assert result["list_id"] == 3
        mock_client.delete.assert_called_once_with("/api/nginx/access-lists/3")

    @pytest.mark.asyncio
    async def test_delete_access_list_missing_list_id(
        self, mock_mcp_context, mock_server_context
    ):
        """Test deleting access list without providing list_id."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        # Execute
        result = await npm_manage_access_list(mock_mcp_context, operation="delete")

        # Verify
        assert result["success"] is False
        assert "list_id" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_delete_access_list_not_found(
        self, mock_mcp_context, mock_server_context
    ):
        """Test deleting a non-existent access list."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        mock_client = AsyncMock()
        mock_client.delete = AsyncMock(
            side_effect=Exception("Access list not found")
        )
        mock_server_context.instance_manager.get_client = AsyncMock(
            return_value=mock_client
        )

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context, operation="delete", list_id=999
        )

        # Verify
        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_invalid_operation(self, mock_mcp_context, mock_server_context):
        """Test npm_manage_access_list with invalid operation."""
        from npm_mcp.tools.access_list import npm_manage_access_list

        # Execute
        result = await npm_manage_access_list(
            mock_mcp_context, operation="invalid_op", list_id=3
        )

        # Verify
        assert result["success"] is False
        assert "operation" in result["error"].lower() or "invalid" in result[
            "error"
        ].lower()


# ============================================================================
# Tool Registration Tests
# ============================================================================


def test_access_list_tools_registration():
    """Test that all access list tools can be registered with FastMCP."""
    from unittest.mock import MagicMock

    from npm_mcp.tools.access_list import register_access_list_tools

    # Create mock FastMCP server
    mock_server = MagicMock()
    mock_server.tool = MagicMock(return_value=lambda f: f)

    # Register tools
    register_access_list_tools(mock_server)

    # Verify tool decorator was called 2 times (2 tools)
    assert mock_server.tool.call_count == 2
