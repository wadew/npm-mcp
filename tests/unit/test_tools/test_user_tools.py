"""Tests for User Management MCP Tools.

This test suite covers 2 user management tools:
1. npm_list_users - List all users
2. npm_manage_user - Create, update, delete users, change passwords

All tests follow TDD methodology - tests written BEFORE implementation.
Target coverage: 80%+

SECURITY FOCUS:
- Password masking in all responses
- No password logging
- Password validation
- Admin permission enforcement
"""

from unittest.mock import AsyncMock, MagicMock, Mock, patch

import httpx
import pytest

from npm_mcp.server import ServerContext

# Fixtures


@pytest.fixture
def sample_users():
    """Create sample user data."""
    return [
        {
            "id": 1,
            "email": "admin@example.com",
            "name": "Admin User",
            "nickname": "admin",
            "avatar": "",
            "is_disabled": False,
            "roles": ["admin"],
            "created_on": "2025-01-01T00:00:00Z",
            "modified_on": "2025-01-01T00:00:00Z",
        },
        {
            "id": 5,
            "email": "john@example.com",
            "name": "John Doe",
            "nickname": "john",
            "avatar": "",
            "is_disabled": False,
            "roles": [],
            "created_on": "2025-10-26T10:30:00Z",
            "modified_on": "2025-10-26T10:30:00Z",
        },
    ]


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


# Test Class 1: npm_list_users Tool


class TestListUsers:
    """Tests for npm_list_users tool."""

    @pytest.mark.asyncio
    async def test_list_all_users(self, mock_mcp_context, mock_server_context, sample_users):
        """Test listing all users successfully."""
        from npm_mcp.tools.user import npm_list_users

        # Mock the API response
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.get.return_value = sample_users

        # Call the tool
        result = await npm_list_users(ctx=mock_mcp_context)

        # Verify API was called correctly
        mock_client.get.assert_called_once_with("/api/users")

        # Verify result structure
        assert result["success"] is True
        assert "users" in result
        assert result["total"] == 2
        assert len(result["users"]) == 2

        # Verify user data structure
        assert result["users"][0]["id"] == 1
        assert result["users"][0]["email"] == "admin@example.com"
        assert result["users"][0]["name"] == "Admin User"
        assert result["users"][0]["roles"] == ["admin"]

        # Verify no password fields in response
        for user in result["users"]:
            assert "password" not in user

    @pytest.mark.asyncio
    async def test_list_users_empty(self, mock_mcp_context, mock_server_context):
        """Test listing users when no users exist."""
        from npm_mcp.tools.user import npm_list_users

        # Mock empty response
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.get.return_value = []

        result = await npm_list_users(ctx=mock_mcp_context)

        assert result["success"] is True
        assert result["users"] == []
        assert result["total"] == 0

    @pytest.mark.asyncio
    async def test_list_users_with_specific_instance(
        self, mock_mcp_context, mock_server_context, sample_users
    ):
        """Test listing users from a specific instance."""
        from npm_mcp.tools.user import npm_list_users

        # Set up mock client for the specific instance
        mock_client = AsyncMock()
        mock_client.get.return_value = sample_users
        mock_server_context.instance_manager.get_client = AsyncMock(return_value=mock_client)

        result = await npm_list_users(instance_name="production", ctx=mock_mcp_context)

        # Verify correct instance was selected
        mock_server_context.instance_manager.get_client.assert_called_once_with(
            "production"
        )

        assert result["success"] is True
        assert result["total"] == 2

    @pytest.mark.asyncio
    async def test_list_users_api_error(self, mock_mcp_context, mock_server_context):
        """Test handling API errors when listing users."""
        from npm_mcp.tools.user import npm_list_users

        # Mock API error
        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.get.side_effect = httpx.HTTPStatusError(
            "Server error",
            request=Mock(),
            response=Mock(status_code=500),
        )

        result = await npm_list_users(ctx=mock_mcp_context)

        assert result["success"] is False
        assert "error" in result
        assert "Failed to list users" in result["error"]

    @pytest.mark.asyncio
    async def test_list_users_instance_not_found(self, mock_mcp_context, mock_server_context):
        """Test handling when instance is not found."""
        from npm_mcp.tools.user import npm_list_users

        # Mock instance not found
        mock_server_context.instance_manager.get_client.side_effect = ValueError(
            "Instance 'nonexistent' not found"
        )

        result = await npm_list_users(instance_name="nonexistent", ctx=mock_mcp_context)

        assert result["success"] is False
        assert "error" in result
        assert "not found" in result["error"].lower()


# Test Class 2: npm_manage_user Create Operation


class TestManageUserCreate:
    """Tests for npm_manage_user create operation."""

    @pytest.mark.asyncio
    async def test_create_user_basic(self, mock_mcp_context, mock_server_context):
        """Test creating a user with basic information."""
        from npm_mcp.tools.user import npm_manage_user

        created_user = {
            "id": 10,
            "email": "newuser@example.com",
            "name": "New User",
            "nickname": "",
            "avatar": "",
            "is_disabled": False,
            "roles": [],
            "created_on": "2025-10-27T08:00:00Z",
            "modified_on": "2025-10-27T08:00:00Z",
        }

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.post.return_value = created_user

        result = await npm_manage_user(
            operation="create",
            name="New User",
            email="newuser@example.com",
            password="securepassword123",
            ctx=mock_mcp_context,
        )

        # Verify API call
        mock_client.post.assert_called_once()
        call_args = mock_client.post.call_args
        assert call_args[0][0] == "/api/users"

        # Verify request body contains required fields
        request_body = call_args[1]["json"]
        assert request_body["email"] == "newuser@example.com"
        assert request_body["name"] == "New User"
        assert request_body["secret"] == "securepassword123"  # NPM uses 'secret' for password

        # Verify result
        assert result["success"] is True
        assert result["operation"] == "create"
        assert result["user"]["id"] == 10
        assert result["user"]["email"] == "newuser@example.com"

        # CRITICAL: Verify password is NOT in response
        assert "password" not in result["user"]
        assert "secret" not in result["user"]

    @pytest.mark.asyncio
    async def test_create_user_with_admin_role(self, mock_mcp_context, mock_server_context):
        """Test creating a user with admin role."""
        from npm_mcp.tools.user import npm_manage_user

        created_user = {
            "id": 11,
            "email": "admin2@example.com",
            "name": "Admin Two",
            "roles": ["admin"],
            "created_on": "2025-10-27T08:00:00Z",
        }

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.post.return_value = created_user

        result = await npm_manage_user(
            operation="create",
            name="Admin Two",
            email="admin2@example.com",
            password="adminpass123",
            is_admin=True,
            ctx=mock_mcp_context,
        )

        # Verify request includes admin role
        call_args = mock_client.post.call_args
        request_body = call_args[1]["json"]
        assert "admin" in request_body.get("roles", [])

        assert result["success"] is True
        assert result["user"]["roles"] == ["admin"]

    @pytest.mark.asyncio
    async def test_create_user_missing_required_fields(self, mock_mcp_context):
        """Test creating a user without required fields."""
        from npm_mcp.tools.user import npm_manage_user

        # Missing password
        result = await npm_manage_user(
            operation="create",
            name="Incomplete User",
            email="incomplete@example.com",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result
        assert "required" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_create_user_invalid_email(self, mock_mcp_context, mock_server_context):
        """Test creating a user with invalid email format."""
        from npm_mcp.tools.user import npm_manage_user

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.post.side_effect = httpx.HTTPStatusError(
            "Bad Request",
            request=Mock(),
            response=Mock(status_code=400, json=lambda: {"message": "Invalid email format"}),
        )

        result = await npm_manage_user(
            operation="create",
            name="Bad Email User",
            email="not-an-email",
            password="password123",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_create_user_duplicate_email(self, mock_mcp_context, mock_server_context):
        """Test creating a user with duplicate email."""
        from npm_mcp.tools.user import npm_manage_user

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.post.side_effect = httpx.HTTPStatusError(
            "Conflict",
            request=Mock(),
            response=Mock(status_code=409, json=lambda: {"message": "Email already exists"}),
        )

        result = await npm_manage_user(
            operation="create",
            name="Duplicate User",
            email="admin@example.com",  # Existing email
            password="password123",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result


# Test Class 3: npm_manage_user Update Operation


class TestManageUserUpdate:
    """Tests for npm_manage_user update operation."""

    @pytest.mark.asyncio
    async def test_update_user_name(self, mock_mcp_context, mock_server_context):
        """Test updating a user's name."""
        from npm_mcp.tools.user import npm_manage_user

        updated_user = {
            "id": 5,
            "email": "john@example.com",
            "name": "John Smith",  # Updated name
            "roles": [],
            "modified_on": "2025-10-27T08:30:00Z",
        }

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.put.return_value = updated_user

        result = await npm_manage_user(
            operation="update",
            user_id=5,
            name="John Smith",
            ctx=mock_mcp_context,
        )

        # Verify API call
        mock_client.put.assert_called_once()
        call_args = mock_client.put.call_args
        assert "/api/users/5" in call_args[0][0]

        assert result["success"] is True
        assert result["operation"] == "update"
        assert result["user"]["name"] == "John Smith"

    @pytest.mark.asyncio
    async def test_update_user_roles(self, mock_mcp_context, mock_server_context):
        """Test updating a user's roles."""
        from npm_mcp.tools.user import npm_manage_user

        updated_user = {
            "id": 5,
            "email": "john@example.com",
            "name": "John Doe",
            "roles": ["admin"],
            "modified_on": "2025-10-27T08:30:00Z",
        }

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.put.return_value = updated_user

        result = await npm_manage_user(
            operation="update",
            user_id=5,
            is_admin=True,
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["user"]["roles"] == ["admin"]

    @pytest.mark.asyncio
    async def test_update_user_missing_id(self, mock_mcp_context):
        """Test updating a user without providing user_id."""
        from npm_mcp.tools.user import npm_manage_user

        result = await npm_manage_user(
            operation="update",
            name="New Name",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result
        assert "user_id" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_update_user_not_found(self, mock_mcp_context, mock_server_context):
        """Test updating a non-existent user."""
        from npm_mcp.tools.user import npm_manage_user

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.put.side_effect = httpx.HTTPStatusError(
            "Not Found",
            request=Mock(),
            response=Mock(status_code=404),
        )

        result = await npm_manage_user(
            operation="update",
            user_id=999,
            name="Ghost User",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result


# Test Class 4: npm_manage_user Delete Operation


class TestManageUserDelete:
    """Tests for npm_manage_user delete operation."""

    @pytest.mark.asyncio
    async def test_delete_user(self, mock_mcp_context, mock_server_context):
        """Test deleting a user successfully."""
        from npm_mcp.tools.user import npm_manage_user

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.delete.return_value = {}  # NPM returns empty object on delete

        result = await npm_manage_user(
            operation="delete",
            user_id=5,
            ctx=mock_mcp_context,
        )

        # Verify API call
        mock_client.delete.assert_called_once()
        call_args = mock_client.delete.call_args
        assert "/api/users/5" in call_args[0][0]

        assert result["success"] is True
        assert result["operation"] == "delete"
        assert result["message"] == "User deleted successfully"

    @pytest.mark.asyncio
    async def test_delete_user_missing_id(self, mock_mcp_context):
        """Test deleting a user without providing user_id."""
        from npm_mcp.tools.user import npm_manage_user

        result = await npm_manage_user(
            operation="delete",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result
        assert "user_id" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_delete_user_not_found(self, mock_mcp_context, mock_server_context):
        """Test deleting a non-existent user."""
        from npm_mcp.tools.user import npm_manage_user

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.delete.side_effect = httpx.HTTPStatusError(
            "Not Found",
            request=Mock(),
            response=Mock(status_code=404),
        )

        result = await npm_manage_user(
            operation="delete",
            user_id=999,
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result


# Test Class 5: npm_manage_user Change Password Operation


class TestManageUserChangePassword:
    """Tests for npm_manage_user change_password operation."""

    @pytest.mark.asyncio
    async def test_change_password_success(self, mock_mcp_context, mock_server_context):
        """Test changing a user's password successfully."""
        from npm_mcp.tools.user import npm_manage_user

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.put.return_value = {}  # Password change returns empty object

        result = await npm_manage_user(
            operation="change_password",
            user_id=5,
            current_password="oldpassword123",
            new_password="newpassword456",
            ctx=mock_mcp_context,
        )

        # Verify API call
        mock_client.put.assert_called_once()
        call_args = mock_client.put.call_args
        assert "/api/users/5" in call_args[0][0]

        # Verify request body
        request_body = call_args[1]["json"]
        assert "current" in request_body or "old" in request_body  # Different API versions
        assert "secret" in request_body  # New password

        assert result["success"] is True
        assert result["operation"] == "change_password"
        assert result["message"] == "Password changed successfully"

        # CRITICAL: Verify passwords are NOT in response
        assert "password" not in result
        assert "current_password" not in result
        assert "new_password" not in result

    @pytest.mark.asyncio
    async def test_change_password_missing_fields(self, mock_mcp_context):
        """Test changing password without required fields."""
        from npm_mcp.tools.user import npm_manage_user

        # Missing new_password
        result = await npm_manage_user(
            operation="change_password",
            user_id=5,
            current_password="oldpass",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result
        assert "required" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_change_password_incorrect_current(
        self, mock_mcp_context, mock_server_context
    ):
        """Test changing password with incorrect current password."""
        from npm_mcp.tools.user import npm_manage_user

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.put.side_effect = httpx.HTTPStatusError(
            "Unauthorized",
            request=Mock(),
            response=Mock(
                status_code=401,
                json=lambda: {"message": "Current password is incorrect"},
            ),
        )

        result = await npm_manage_user(
            operation="change_password",
            user_id=5,
            current_password="wrongpassword",
            new_password="newpassword456",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_change_password_weak_password(
        self, mock_mcp_context, mock_server_context
    ):
        """Test changing password to a weak password."""
        from npm_mcp.tools.user import npm_manage_user

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.put.side_effect = httpx.HTTPStatusError(
            "Bad Request",
            request=Mock(),
            response=Mock(
                status_code=400,
                json=lambda: {"message": "Password too weak"},
            ),
        )

        result = await npm_manage_user(
            operation="change_password",
            user_id=5,
            current_password="oldpassword123",
            new_password="123",  # Weak password
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result


# Test Class 6: Security Tests


class TestPasswordSecurity:
    """Tests for password security and masking."""

    @pytest.mark.asyncio
    async def test_password_not_logged(self, mock_mcp_context, mock_server_context):
        """Test that passwords are never logged."""
        from npm_mcp.tools.user import npm_manage_user

        created_user = {
            "id": 10,
            "email": "secure@example.com",
            "name": "Secure User",
            "roles": [],
        }

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.post.return_value = created_user

        # Capture log calls
        with patch("npm_mcp.tools.user.logger") as mock_logger:
            await npm_manage_user(
                operation="create",
                name="Secure User",
                email="secure@example.com",
                password="supersecretpassword123",
                ctx=mock_mcp_context,
            )

            # Check that password was not logged
            log_calls = mock_logger.info.call_args_list
            for call in log_calls:
                call_str = str(call)
                assert "supersecretpassword123" not in call_str
                assert "password" not in call_str.lower() or "***" in call_str

    @pytest.mark.asyncio
    async def test_password_masked_in_error_messages(
        self, mock_mcp_context, mock_server_context
    ):
        """Test that passwords are masked in error messages."""
        from npm_mcp.tools.user import npm_manage_user

        mock_client = await mock_server_context.instance_manager.get_client()
        mock_client.post.side_effect = Exception("Database error with data: ...")

        result = await npm_manage_user(
            operation="create",
            name="Error User",
            email="error@example.com",
            password="secretpass",
            ctx=mock_mcp_context,
        )

        # Verify password is not in error message
        assert result["success"] is False
        assert "secretpass" not in str(result["error"])


# Test Class 7: Tool Registration


def test_user_tools_registration():
    """Test that user management tools are properly registered."""
    from npm_mcp.tools import user

    # Check that tools are defined
    assert hasattr(user, "npm_list_users")
    assert hasattr(user, "npm_manage_user")

    # Check that they are callable
    assert callable(user.npm_list_users)
    assert callable(user.npm_manage_user)
