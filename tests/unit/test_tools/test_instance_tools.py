"""Tests for Instance Management MCP Tools.

This test suite covers all 7 instance management tools:
1. npm_manage_instance - CRUD operations (create, update, delete, test)
2. npm_get_instance - Get instance details
3. npm_list_instances - List all instances with filtering
4. npm_select_instance - Set active instance
5. npm_update_instance_credentials - Rotate credentials
6. npm_validate_instance_config - Pre-flight validation
7. npm_set_default_instance - Change default instance

All tests follow TDD methodology - tests written BEFORE implementation.
Target coverage: 80%+
"""

from unittest.mock import AsyncMock, MagicMock, Mock

import pytest

from npm_mcp.config.models import Config, GlobalSettings, InstanceConfig
from npm_mcp.server import ServerContext

# Fixtures


@pytest.fixture
def sample_instances():
    """Create sample instance configurations."""
    return [
        InstanceConfig(
            name="prod",
            host="npm.prod.example.com",
            port=81,
            use_https=True,
            username="admin@prod.com",
            password="prodpass",
            default=True,
        ),
        InstanceConfig(
            name="staging",
            host="npm.staging.example.com",
            port=81,
            use_https=True,
            username="admin@staging.com",
            password="stagingpass",
            default=False,
        ),
    ]


@pytest.fixture
def mock_config(sample_instances):
    """Create mock Config object."""
    return Config(
        instances=sample_instances,
        settings=GlobalSettings(),
    )


@pytest.fixture
def mock_server_context(mock_config):
    """Create mock ServerContext for tool testing."""
    context = Mock(spec=ServerContext)
    context.config = mock_config
    context.auth_manager = Mock()
    context.instance_manager = Mock()
    context.logger = Mock()
    context.active_instance = None

    # Mock instance_manager methods
    context.instance_manager.add_instance = AsyncMock(
        return_value={"success": True, "instance_name": "new_instance"}
    )
    context.instance_manager.remove_instance = AsyncMock(
        return_value={"success": True, "instance_name": "removed_instance"}
    )
    context.instance_manager.test_instance = AsyncMock(
        return_value={
            "success": True,
            "instance_name": "test_instance",
            "status": "online",
            "response_time_ms": 123.45,
        }
    )
    context.instance_manager.select_instance = Mock()
    context.instance_manager.get_active_instance = Mock(return_value=None)

    return context


@pytest.fixture
def mock_mcp_context(mock_server_context):
    """Create mock MCP Context for tool invocation."""
    mcp_ctx = MagicMock()
    # Mock the context chain to get to lifespan_context
    mcp_ctx.request_context.lifespan_context = mock_server_context
    return mcp_ctx


# Test Class 1: npm_manage_instance Tool


class TestNpmManageInstance:
    """Tests for npm_manage_instance tool - CRUD operations."""

    @pytest.mark.asyncio
    async def test_create_operation_success(self, mock_mcp_context):
        """Test create operation adds new instance successfully."""
        from npm_mcp.tools.instance import npm_manage_instance

        result = await npm_manage_instance(
            operation="create",
            instance_name="new_prod",
            host="npm.new.com",
            port=81,
            use_https=True,
            username="admin@new.com",
            password="newpass",
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["operation"] == "create"
        assert "instance" in result

    @pytest.mark.asyncio
    async def test_create_operation_missing_required_params(self, mock_mcp_context):
        """Test create operation fails without required parameters."""
        from npm_mcp.tools.instance import npm_manage_instance

        result = await npm_manage_instance(
            operation="create",
            instance_name="incomplete",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_update_operation_success(self, mock_mcp_context):
        """Test update operation modifies existing instance."""
        from npm_mcp.tools.instance import npm_manage_instance

        result = await npm_manage_instance(
            operation="update",
            instance_name="prod",
            use_https=False,  # Change HTTPS setting
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["operation"] == "update"

    @pytest.mark.asyncio
    async def test_update_nonexistent_instance(self, mock_mcp_context):
        """Test update operation fails for nonexistent instance."""
        from npm_mcp.tools.instance import npm_manage_instance

        result = await npm_manage_instance(
            operation="update",
            instance_name="nonexistent",
            use_https=False,
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "not found" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_delete_operation_success(self, mock_mcp_context):
        """Test delete operation removes instance."""
        from npm_mcp.tools.instance import npm_manage_instance

        result = await npm_manage_instance(
            operation="delete",
            instance_name="staging",
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["operation"] == "delete"

    @pytest.mark.asyncio
    async def test_delete_nonexistent_instance(self, mock_mcp_context):
        """Test delete operation fails for nonexistent instance."""
        from npm_mcp.tools.instance import npm_manage_instance

        # Configure mock to raise error for nonexistent instance
        server_ctx = mock_mcp_context.request_context.lifespan_context
        server_ctx.instance_manager.remove_instance = AsyncMock(
            side_effect=ValueError("Instance 'nonexistent' not found in configuration")
        )

        result = await npm_manage_instance(
            operation="delete",
            instance_name="nonexistent",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_test_operation_success(self, mock_mcp_context):
        """Test test operation validates connection."""
        from npm_mcp.tools.instance import npm_manage_instance

        result = await npm_manage_instance(
            operation="test",
            instance_name="prod",
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["operation"] == "test"
        assert "status" in result

    @pytest.mark.asyncio
    async def test_invalid_operation(self, mock_mcp_context):
        """Test invalid operation type returns error."""
        from npm_mcp.tools.instance import npm_manage_instance

        result = await npm_manage_instance(
            operation="invalid_op",
            instance_name="prod",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "invalid" in result["error"].lower() or "unknown" in result["error"].lower()


# Test Class 2: npm_get_instance Tool


class TestNpmGetInstance:
    """Tests for npm_get_instance tool - Get instance details."""

    @pytest.mark.asyncio
    async def test_get_existing_instance(self, mock_mcp_context):
        """Test getting details for existing instance."""
        from npm_mcp.tools.instance import npm_get_instance

        result = await npm_get_instance(
            instance_name="prod",
            ctx=mock_mcp_context,
        )

        assert result["name"] == "prod"
        assert result["host"] == "npm.prod.example.com"
        assert result["port"] == 81
        assert result["use_https"] is True

    @pytest.mark.asyncio
    async def test_get_nonexistent_instance(self, mock_mcp_context):
        """Test getting details for nonexistent instance."""
        from npm_mcp.tools.instance import npm_get_instance

        result = await npm_get_instance(
            instance_name="nonexistent",
            ctx=mock_mcp_context,
        )

        assert "error" in result
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_get_instance_masks_credentials_by_default(self, mock_mcp_context):
        """Test that credentials are masked by default."""
        from npm_mcp.tools.instance import npm_get_instance

        result = await npm_get_instance(
            instance_name="prod",
            ctx=mock_mcp_context,
        )

        # Should have credential indicators but not actual values
        assert result.get("has_username") is True
        assert result.get("has_password") is True
        # Credentials should be None when not showing credentials
        assert result.get("username") is None
        assert result.get("password") is None

    @pytest.mark.asyncio
    async def test_get_instance_shows_credentials_when_requested(self, mock_mcp_context):
        """Test showing credentials when show_credentials=True."""
        from npm_mcp.tools.instance import npm_get_instance

        result = await npm_get_instance(
            instance_name="prod",
            show_credentials=True,
            ctx=mock_mcp_context,
        )

        # Should show actual username (password may still be masked for security)
        assert result.get("username") == "admin@prod.com"


# Test Class 3: npm_list_instances Tool


class TestNpmListInstances:
    """Tests for npm_list_instances tool - List all instances."""

    @pytest.mark.asyncio
    async def test_list_all_instances(self, mock_mcp_context):
        """Test listing all configured instances."""
        from npm_mcp.tools.instance import npm_list_instances

        result = await npm_list_instances(ctx=mock_mcp_context)

        assert "instances" in result
        assert len(result["instances"]) == 2
        assert result["total"] == 2

    @pytest.mark.asyncio
    async def test_list_instances_includes_correct_fields(self, mock_mcp_context):
        """Test that listed instances include expected fields."""
        from npm_mcp.tools.instance import npm_list_instances

        result = await npm_list_instances(ctx=mock_mcp_context)

        instance = result["instances"][0]
        assert "name" in instance
        assert "host" in instance
        assert "port" in instance
        assert "use_https" in instance
        assert "is_default" in instance

    @pytest.mark.asyncio
    async def test_list_instances_with_no_instances(self, mock_mcp_context):
        """Test listing when no instances configured (edge case)."""
        # Modify config to have no instances (though validation prevents this normally)
        mock_mcp_context.request_context.lifespan_context.config.instances = []

        from npm_mcp.tools.instance import npm_list_instances

        result = await npm_list_instances(ctx=mock_mcp_context)

        assert result["instances"] == []
        assert result["total"] == 0


# Test Class 4: npm_select_instance Tool


class TestNpmSelectInstance:
    """Tests for npm_select_instance tool - Set active instance."""

    @pytest.mark.asyncio
    async def test_select_existing_instance(self, mock_mcp_context):
        """Test selecting an existing instance."""
        from npm_mcp.tools.instance import npm_select_instance

        result = await npm_select_instance(
            instance_name="staging",
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["selected_instance"] == "staging"

    @pytest.mark.asyncio
    async def test_select_nonexistent_instance(self, mock_mcp_context):
        """Test selecting nonexistent instance fails."""
        from npm_mcp.tools.instance import npm_select_instance

        result = await npm_select_instance(
            instance_name="nonexistent",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_select_instance_updates_context(self, mock_mcp_context):
        """Test that selecting instance updates server context."""
        from npm_mcp.tools.instance import npm_select_instance

        await npm_select_instance(
            instance_name="staging",
            ctx=mock_mcp_context,
        )

        # Verify instance_manager.select_instance was called
        server_ctx = mock_mcp_context.request_context.lifespan_context
        server_ctx.instance_manager.select_instance.assert_called_once_with("staging")


# Test Class 5: npm_update_instance_credentials Tool


class TestNpmUpdateInstanceCredentials:
    """Tests for npm_update_instance_credentials tool - Rotate credentials."""

    @pytest.mark.asyncio
    async def test_update_credentials_with_username_password(self, mock_mcp_context):
        """Test updating credentials with new username/password."""
        from npm_mcp.tools.instance import npm_update_instance_credentials

        result = await npm_update_instance_credentials(
            instance_name="prod",
            new_username="admin2@prod.com",
            new_password="newpassword123",
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["instance_name"] == "prod"
        assert result["credentials_updated"] is True

    @pytest.mark.asyncio
    async def test_update_credentials_missing_new_credentials(self, mock_mcp_context):
        """Test update fails when no new credentials provided."""
        from npm_mcp.tools.instance import npm_update_instance_credentials

        result = await npm_update_instance_credentials(
            instance_name="prod",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_update_credentials_nonexistent_instance(self, mock_mcp_context):
        """Test update fails for nonexistent instance."""
        from npm_mcp.tools.instance import npm_update_instance_credentials

        result = await npm_update_instance_credentials(
            instance_name="nonexistent",
            new_username="admin",
            new_password="pass",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_update_credentials_with_test(self, mock_mcp_context):
        """Test credential update with connection test."""
        # Mock test_instance to succeed
        server_ctx = mock_mcp_context.request_context.lifespan_context
        server_ctx.instance_manager.test_instance = AsyncMock(
            return_value={"success": True, "status": "online"}
        )

        from npm_mcp.tools.instance import npm_update_instance_credentials

        result = await npm_update_instance_credentials(
            instance_name="prod",
            new_username="admin",
            new_password="pass",
            test_before_applying=True,
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        if "test_successful" in result:
            assert result["test_successful"] is True


# Test Class 6: npm_validate_instance_config Tool


class TestNpmValidateInstanceConfig:
    """Tests for npm_validate_instance_config tool - Pre-flight validation."""

    @pytest.mark.asyncio
    async def test_validate_valid_config(self, mock_mcp_context):
        """Test validation succeeds for valid configuration."""
        from npm_mcp.tools.instance import npm_validate_instance_config

        result = await npm_validate_instance_config(
            host="npm.test.com",
            port=81,
            username="admin",
            password="testpass",
            _ctx=mock_mcp_context,
        )

        assert result["valid"] is True
        assert "validation_results" in result

    @pytest.mark.asyncio
    async def test_validate_missing_required_fields(self, mock_mcp_context):
        """Test validation fails for incomplete configuration."""
        from npm_mcp.tools.instance import npm_validate_instance_config

        result = await npm_validate_instance_config(
            host="npm.test.com",
            # Missing username and password
            _ctx=mock_mcp_context,
        )

        assert result["valid"] is False
        assert "errors" in result

    @pytest.mark.asyncio
    async def test_validate_includes_multiple_checks(self, mock_mcp_context):
        """Test validation performs multiple checks."""
        from npm_mcp.tools.instance import npm_validate_instance_config

        result = await npm_validate_instance_config(
            host="npm.test.com",
            port=81,
            username="admin",
            password="pass",
            _ctx=mock_mcp_context,
        )

        # Should have validation results for various checks
        assert len(result["validation_results"]) > 0


# Test Class 7: npm_set_default_instance Tool


class TestNpmSetDefaultInstance:
    """Tests for npm_set_default_instance tool - Change default instance."""

    @pytest.mark.asyncio
    async def test_set_default_existing_instance(self, mock_mcp_context):
        """Test setting an existing instance as default."""
        from npm_mcp.tools.instance import npm_set_default_instance

        result = await npm_set_default_instance(
            instance_name="staging",
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["new_default"] == "staging"
        assert result["previous_default"] == "prod"

    @pytest.mark.asyncio
    async def test_set_default_nonexistent_instance(self, mock_mcp_context):
        """Test setting nonexistent instance as default fails."""
        from npm_mcp.tools.instance import npm_set_default_instance

        result = await npm_set_default_instance(
            instance_name="nonexistent",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_set_default_when_already_default(self, mock_mcp_context):
        """Test setting already-default instance as default (idempotent)."""
        from npm_mcp.tools.instance import npm_set_default_instance

        result = await npm_set_default_instance(
            instance_name="prod",  # Already default
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["new_default"] == "prod"


# Test Class 8: Integration and Edge Cases


class TestInstanceToolsIntegration:
    """Integration tests combining multiple tool operations."""

    @pytest.mark.asyncio
    async def test_create_then_select_then_delete(self, mock_mcp_context):
        """Test full lifecycle: create, select, delete instance."""
        from npm_mcp.config.models import InstanceConfig
        from npm_mcp.tools.instance import (
            npm_manage_instance,
            npm_select_instance,
        )

        # Create
        create_result = await npm_manage_instance(
            operation="create",
            instance_name="temp",
            host="npm.temp.com",
            port=81,
            username="admin",
            password="temp",
            ctx=mock_mcp_context,
        )
        assert create_result["success"] is True

        # Manually add the temp instance to config for select to work
        # (since add_instance is mocked, it doesn't actually add to config)
        server_ctx = mock_mcp_context.request_context.lifespan_context
        temp_instance = InstanceConfig(
            name="temp",
            host="npm.temp.com",
            port=81,
            username="admin",
            password="temp",
        )
        server_ctx.config.instances.append(temp_instance)

        # Select
        select_result = await npm_select_instance(
            instance_name="temp",
            ctx=mock_mcp_context,
        )
        assert select_result["success"] is True

        # Delete
        delete_result = await npm_manage_instance(
            operation="delete",
            instance_name="temp",
            ctx=mock_mcp_context,
        )
        assert delete_result["success"] is True

    @pytest.mark.asyncio
    async def test_error_handling_consistency(self, mock_mcp_context):
        """Test that all tools handle errors consistently."""
        from npm_mcp.tools.instance import (
            npm_get_instance,
            npm_select_instance,
            npm_set_default_instance,
        )

        # All should return success=False and error message
        result1 = await npm_get_instance(
            instance_name="nonexistent",
            ctx=mock_mcp_context,
        )
        result2 = await npm_select_instance(
            instance_name="nonexistent",
            ctx=mock_mcp_context,
        )
        result3 = await npm_set_default_instance(
            instance_name="nonexistent",
            ctx=mock_mcp_context,
        )

        for result in [result1, result2, result3]:
            assert result["success"] is False
            assert "error" in result


# Test Class 9: Exception Handling


class TestExceptionHandling:
    """Test exception handling in all tools."""

    @pytest.mark.asyncio
    async def test_manage_instance_create_exception(self, mock_mcp_context):
        """Test exception handling in create operation."""
        from npm_mcp.tools.instance import npm_manage_instance

        # Make add_instance raise an exception
        server_ctx = mock_mcp_context.request_context.lifespan_context
        server_ctx.instance_manager.add_instance = AsyncMock(
            side_effect=Exception("Database error")
        )

        result = await npm_manage_instance(
            operation="create",
            instance_name="new",
            host="npm.new.com",
            username="admin",
            password="pass",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result
        assert "Database error" in result["error"]

    @pytest.mark.asyncio
    async def test_manage_instance_test_exception(self, mock_mcp_context):
        """Test exception handling in test operation."""
        from npm_mcp.tools.instance import npm_manage_instance

        # Make test_instance raise an exception
        server_ctx = mock_mcp_context.request_context.lifespan_context
        server_ctx.instance_manager.test_instance = AsyncMock(
            side_effect=Exception("Test error")
        )

        result = await npm_manage_instance(
            operation="test",
            instance_name="prod",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result
        assert "Test error" in result["error"]

    @pytest.mark.asyncio
    async def test_list_instances_exception(self, mock_mcp_context):
        """Test exception handling in list_instances."""
        from npm_mcp.tools.instance import npm_list_instances

        # Make config.instances raise an exception
        server_ctx = mock_mcp_context.request_context.lifespan_context
        server_ctx.config.instances = Mock(side_effect=Exception("List error"))

        result = await npm_list_instances(ctx=mock_mcp_context)

        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_select_instance_exception(self, mock_mcp_context):
        """Test exception handling in select_instance."""
        from npm_mcp.tools.instance import npm_select_instance

        # Make select_instance raise an exception
        server_ctx = mock_mcp_context.request_context.lifespan_context
        server_ctx.instance_manager.select_instance = Mock(
            side_effect=Exception("Selection error")
        )

        result = await npm_select_instance(
            instance_name="prod",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result
        assert "Selection error" in result["error"]



# Test Class 10: Additional Edge Cases


class TestAdditionalEdgeCases:
    """Additional edge cases to reach 80%+ coverage."""

    @pytest.mark.asyncio
    async def test_update_with_set_as_default(self, mock_mcp_context):
        """Test update operation with set_as_default=True."""
        from npm_mcp.tools.instance import npm_manage_instance

        result = await npm_manage_instance(
            operation="update",
            instance_name="staging",
            host="new.staging.com",
            set_as_default=True,
            ctx=mock_mcp_context,
        )

        assert result["success"] is True
        assert result["operation"] == "update"

        # Verify staging is now default
        server_ctx = mock_mcp_context.request_context.lifespan_context
        staging = server_ctx.config.get_instance("staging")
        assert staging.default is True

        # Verify prod is no longer default
        prod = server_ctx.config.get_instance("prod")
        assert prod.default is False

    @pytest.mark.asyncio
    async def test_validation_missing_authentication(self):
        """Test validation with no authentication method."""
        from npm_mcp.tools.instance import npm_validate_instance_config

        # Create minimal mock context (validation doesn't use it)
        mock_ctx = MagicMock()

        result = await npm_validate_instance_config(
            host="npm.example.com",
            port=81,
            _ctx=mock_ctx,
            # No username or api_token
        )

        assert result["valid"] is False
        assert len(result["errors"]) > 0
        # Check for username/api_token error
        has_auth_error = any(
            "username" in err.lower() or "api_token" in err.lower()
            for err in result["errors"]
        )
        assert has_auth_error

    @pytest.mark.asyncio
    async def test_validation_password_without_username(self):
        """Test validation with password but no username."""
        from npm_mcp.tools.instance import npm_validate_instance_config

        mock_ctx = MagicMock()

        result = await npm_validate_instance_config(
            host="npm.example.com",
            username="admin",
            # Password not provided
            _ctx=mock_ctx,
        )

        assert result["valid"] is False
        assert any("password" in err.lower() for err in result["errors"])

    @pytest.mark.asyncio
    async def test_validation_invalid_port_range(self):
        """Test validation with port out of valid range."""
        from npm_mcp.tools.instance import npm_validate_instance_config

        mock_ctx = MagicMock()

        result = await npm_validate_instance_config(
            host="npm.example.com",
            port=99999,  # Invalid port
            username="admin",
            password="pass",
            _ctx=mock_ctx,
        )

        assert result["valid"] is False
        assert any("port" in err.lower() for err in result["errors"])

    @pytest.mark.asyncio
    async def test_create_connection_test_failure(self, mock_mcp_context):
        """Test create operation when connection test fails."""
        from npm_mcp.tools.instance import npm_manage_instance

        # Make add_instance return connection failure
        server_ctx = mock_mcp_context.request_context.lifespan_context
        server_ctx.instance_manager.add_instance = AsyncMock(
            return_value={
                "success": False,
                "error": "Connection timeout",
            }
        )

        result = await npm_manage_instance(
            operation="create",
            instance_name="failing",
            host="npm.failing.com",
            username="admin",
            password="pass",
            ctx=mock_mcp_context,
        )

        assert result["success"] is False
        assert "error" in result
        assert "Connection timeout" in result["error"]

    @pytest.mark.asyncio
    async def test_update_all_fields(self, mock_mcp_context):
        """Test update operation updating all possible fields."""
        from npm_mcp.tools.instance import npm_manage_instance

        result = await npm_manage_instance(
            operation="update",
            instance_name="prod",
            host="new.prod.com",
            port=8080,
            use_https=False,
            username="newadmin",
            password="newpass",
            api_token="newtoken",
            ctx=mock_mcp_context,
        )

        assert result["success"] is True

        # Verify all fields updated
        server_ctx = mock_mcp_context.request_context.lifespan_context
        prod = server_ctx.config.get_instance("prod")
        assert prod.host == "new.prod.com"
        assert prod.port == 8080
        assert prod.use_https is False
        assert prod.username == "newadmin"
        assert prod.password == "newpass"
        assert prod.api_token == "newtoken"
