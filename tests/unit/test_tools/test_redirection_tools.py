"""
Unit tests for redirection and dead host MCP tools.

This module contains comprehensive tests for the redirection and dead host
management tools following TDD methodology.

Tests cover:
- npm_list_redirections: List all redirections with filtering
- npm_manage_redirection: Create, update, delete redirections
- npm_list_dead_hosts: List all dead hosts with filtering
- npm_manage_dead_host: Create, update, delete dead hosts
"""

import pytest
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock

from npm_mcp.tools.redirection import (
    npm_list_redirections,
    npm_manage_redirection,
    npm_list_dead_hosts,
    npm_manage_dead_host,
)


# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def mock_server_context():
    """Create a mock ServerContext for testing."""
    context = MagicMock()
    context.logger = MagicMock()
    context.instance_manager = MagicMock()
    context.config = MagicMock()
    return context


@pytest.fixture
def mock_context(mock_server_context):
    """Create a mock MCP context with server context."""
    ctx = MagicMock()
    ctx.request_context = MagicMock()
    ctx.request_context.lifespan_context = mock_server_context
    return ctx


@pytest.fixture
def sample_redirection_data():
    """Sample redirection data for testing."""
    return {
        "id": 10,
        "created_on": "2025-10-27T10:00:00Z",
        "modified_on": "2025-10-27T10:00:00Z",
        "domain_names": ["old.example.com"],
        "forward_scheme": "https",
        "forward_domain_name": "new.example.com",
        "forward_http_code": 301,
        "preserve_path": True,
        "certificate_id": None,
        "ssl_forced": False,
        "hsts_enabled": False,
        "hsts_subdomains": False,
        "http2_support": False,
        "block_exploits": True,
        "advanced_config": "",
        "enabled": True,
        "meta": {},
    }


@pytest.fixture
def sample_dead_host_data():
    """Sample dead host data for testing."""
    return {
        "id": 15,
        "created_on": "2025-10-27T10:00:00Z",
        "modified_on": "2025-10-27T10:00:00Z",
        "domain_names": ["404.example.com"],
        "certificate_id": None,
        "ssl_forced": False,
        "hsts_enabled": False,
        "hsts_subdomains": False,
        "http2_support": False,
        "advanced_config": "",
        "enabled": True,
        "meta": {},
    }


# =============================================================================
# npm_list_redirections Tests (8 tests)
# =============================================================================


@pytest.mark.asyncio
async def test_list_redirections_all(mock_context, mock_server_context, sample_redirection_data):
    """Test listing all redirections."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=[sample_redirection_data])
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_redirections(ctx=mock_context)

    # Assert
    assert result["total"] == 1
    assert len(result["redirections"]) == 1
    assert result["redirections"][0]["id"] == 10
    assert result["redirections"][0]["domain_names"] == ["old.example.com"]
    assert result["redirections"][0]["forward_http_code"] == 301
    mock_client.get.assert_called_once_with("/api/nginx/redirection-hosts")


@pytest.mark.asyncio
async def test_list_redirections_multiple(mock_context, mock_server_context, sample_redirection_data):
    """Test listing multiple redirections."""
    # Arrange
    redirection1 = sample_redirection_data.copy()
    redirection2 = sample_redirection_data.copy()
    redirection2["id"] = 11
    redirection2["domain_names"] = ["old2.example.com"]
    redirection2["forward_http_code"] = 302

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(
        return_value=[redirection1, redirection2]
    )
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_redirections(ctx=mock_context)

    # Assert
    assert result["total"] == 2
    assert len(result["redirections"]) == 2
    assert result["redirections"][0]["id"] == 10
    assert result["redirections"][1]["id"] == 11
    assert result["redirections"][0]["forward_http_code"] == 301
    assert result["redirections"][1]["forward_http_code"] == 302


@pytest.mark.asyncio
async def test_list_redirections_filter_enabled_only(
    mock_context, sample_server_context, sample_redirection_data
):
    """Test filtering redirections by enabled status."""
    # Arrange
    enabled_redirection = sample_redirection_data.copy()
    disabled_redirection = sample_redirection_data.copy()
    disabled_redirection["id"] = 11
    disabled_redirection["enabled"] = False

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(
        return_value=[enabled_redirection, disabled_redirection]
    )
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_redirections(ctx=mock_context, enabled_only=True)

    # Assert
    assert result["total"] == 2  # Total in NPM
    assert result["enabled_count"] == 1  # Filtered count
    assert len(result["redirections"]) == 1
    assert result["redirections"][0]["enabled"] is True


@pytest.mark.asyncio
async def test_list_redirections_filter_by_http_code(
    mock_context, sample_server_context, sample_redirection_data
):
    """Test filtering redirections by HTTP status code."""
    # Arrange
    redirect_301 = sample_redirection_data.copy()
    redirect_302 = sample_redirection_data.copy()
    redirect_302["id"] = 11
    redirect_302["forward_http_code"] = 302

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(
        return_value=[redirect_301, redirect_302]
    )
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_redirections(ctx=mock_context, http_code=301)

    # Assert
    assert result["total"] == 2  # Total in NPM
    assert len(result["redirections"]) == 1
    assert result["redirections"][0]["forward_http_code"] == 301


@pytest.mark.asyncio
async def test_list_redirections_empty_results(mock_context, mock_server_context):
    """Test listing redirections when none exist."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=[])
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_redirections(ctx=mock_context)

    # Assert
    assert result["total"] == 0
    assert result["redirections"] == []
    assert result["enabled_count"] == 0


@pytest.mark.asyncio
async def test_list_redirections_specific_instance(
    mock_context, sample_server_context, sample_redirection_data
):
    """Test listing redirections from a specific instance."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=[sample_redirection_data])
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_redirections(
        ctx=mock_context, instance_name="production"
    )

    # Assert
    assert result["total"] == 1
    mock_context.server_context.instance_manager.get_client.assert_called_once_with(
        "production"
    )


@pytest.mark.asyncio
async def test_list_redirections_filter_with_ssl(
    mock_context, sample_server_context, sample_redirection_data
):
    """Test filtering redirections with SSL certificate."""
    # Arrange
    with_ssl = sample_redirection_data.copy()
    with_ssl["certificate_id"] = 5
    without_ssl = sample_redirection_data.copy()
    without_ssl["id"] = 11
    without_ssl["certificate_id"] = None

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=[with_ssl, without_ssl])
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_redirections(ctx=mock_context, with_certificate=True)

    # Assert
    assert result["total"] == 2
    assert len(result["redirections"]) == 1
    assert result["redirections"][0]["certificate_id"] == 5


@pytest.mark.asyncio
async def test_list_redirections_api_error(mock_context, mock_server_context):
    """Test handling API errors when listing redirections."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(
        side_effect=Exception("API connection failed")
    )
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act & Assert
    with pytest.raises(Exception, match="API connection failed"):
        await npm_list_redirections(ctx=mock_context)


# =============================================================================
# npm_manage_redirection Tests (11 tests)
# =============================================================================


@pytest.mark.asyncio
async def test_create_redirection_basic(mock_context, mock_server_context, sample_redirection_data):
    """Test creating a basic redirection."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=sample_redirection_data)
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_redirection(
        operation="create",
        ctx=mock_context,
        domain_names=["old.example.com"],
        forward_scheme="https",
        forward_domain_name="new.example.com",
        forward_http_code=301,
        preserve_path=True,
    )

    # Assert
    assert result["success"] is True
    assert result["operation"] == "create"
    assert result["redirection"]["id"] == 10
    assert result["redirection"]["forward_http_code"] == 301
    mock_client.post.assert_called_once()


@pytest.mark.asyncio
async def test_create_redirection_with_ssl(mock_context, mock_server_context, sample_redirection_data):
    """Test creating a redirection with SSL certificate."""
    # Arrange
    redirection_with_ssl = sample_redirection_data.copy()
    redirection_with_ssl["certificate_id"] = 5
    redirection_with_ssl["ssl_forced"] = True

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=redirection_with_ssl)
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_redirection(
        operation="create",
        ctx=mock_context,
        domain_names=["old.example.com"],
        forward_scheme="https",
        forward_domain_name="new.example.com",
        forward_http_code=301,
        certificate_id=5,
        ssl_forced=True,
    )

    # Assert
    assert result["success"] is True
    assert result["redirection"]["certificate_id"] == 5
    assert result["redirection"]["ssl_forced"] is True


@pytest.mark.asyncio
async def test_create_redirection_preserve_scheme(
    mock_context, sample_server_context, sample_redirection_data
):
    """Test creating a redirection with $scheme to preserve original scheme."""
    # Arrange
    redirection_preserve_scheme = sample_redirection_data.copy()
    redirection_preserve_scheme["forward_scheme"] = "$scheme"

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(
        return_value=redirection_preserve_scheme
    )
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_redirection(
        operation="create",
        ctx=mock_context,
        domain_names=["www.example.com"],
        forward_scheme="$scheme",
        forward_domain_name="example.com",
        forward_http_code=301,
    )

    # Assert
    assert result["success"] is True
    assert result["redirection"]["forward_scheme"] == "$scheme"


@pytest.mark.asyncio
async def test_create_redirection_missing_domain_names(mock_context, mock_server_context):
    """Test creating a redirection without domain_names (should fail)."""
    # Act & Assert
    with pytest.raises(Exception):
        await npm_manage_redirection(
            operation="create",
            ctx=mock_context,
            domain_names=None,
            forward_scheme="https",
            forward_domain_name="new.example.com",
            forward_http_code=301,
        )


@pytest.mark.asyncio
async def test_create_redirection_invalid_http_code(mock_context, mock_server_context):
    """Test creating a redirection with invalid HTTP code (should fail)."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.post = AsyncMock(
        side_effect=ValueError("forward_http_code must be one of {301, 302, 307, 308}")
    )
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act & Assert
    with pytest.raises(ValueError, match="forward_http_code must be one of"):
        await npm_manage_redirection(
            operation="create",
            ctx=mock_context,
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
            forward_http_code=200,  # Invalid redirect code
        )


@pytest.mark.asyncio
async def test_update_redirection(mock_context, mock_server_context, sample_redirection_data):
    """Test updating an existing redirection."""
    # Arrange
    updated_redirection = sample_redirection_data.copy()
    updated_redirection["forward_http_code"] = 302
    updated_redirection["preserve_path"] = False

    mock_client = AsyncMock()
    mock_client.put = AsyncMock(return_value=updated_redirection)
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_redirection(
        operation="update",
        ctx=mock_context,
        redirect_id=10,
        forward_http_code=302,
        preserve_path=False,
    )

    # Assert
    assert result["success"] is True
    assert result["operation"] == "update"
    assert result["redirection"]["forward_http_code"] == 302
    assert result["redirection"]["preserve_path"] is False
    mock_client.put.assert_called_once()


@pytest.mark.asyncio
async def test_update_redirection_missing_id(mock_context, mock_server_context):
    """Test updating a redirection without redirect_id (should fail)."""
    # Act & Assert
    with pytest.raises(Exception):
        await npm_manage_redirection(
            operation="update",
            ctx=mock_context,
            redirect_id=None,
            forward_http_code=302,
        )


@pytest.mark.asyncio
async def test_delete_redirection(mock_context, mock_server_context):
    """Test deleting a redirection."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.delete = AsyncMock(return_value={"deleted": True})
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_redirection(
        operation="delete",
        ctx=mock_context,
        redirect_id=10,
    )

    # Assert
    assert result["success"] is True
    assert result["operation"] == "delete"
    assert result["redirect_id"] == 10
    mock_client.delete.assert_called_once_with("/api/nginx/redirection-hosts/10")


@pytest.mark.asyncio
async def test_manage_redirection_invalid_operation(mock_context, mock_server_context):
    """Test using an invalid operation (should fail)."""
    # Act & Assert
    with pytest.raises(Exception):
        await npm_manage_redirection(
            operation="invalid_op",  # type: ignore
            ctx=mock_context,
            redirect_id=10,
        )


@pytest.mark.asyncio
async def test_manage_redirection_specific_instance(
    mock_context, sample_server_context, sample_redirection_data
):
    """Test managing a redirection on a specific instance."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=sample_redirection_data)
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_redirection(
        operation="create",
        ctx=mock_context,
        instance_name="staging",
        domain_names=["old.example.com"],
        forward_scheme="https",
        forward_domain_name="new.example.com",
        forward_http_code=301,
    )

    # Assert
    assert result["success"] is True
    mock_context.server_context.instance_manager.get_client.assert_called_once_with(
        "staging"
    )


@pytest.mark.asyncio
async def test_manage_redirection_api_error(mock_context, mock_server_context):
    """Test handling API errors when managing redirections."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.post = AsyncMock(
        side_effect=Exception("NPM API error")
    )
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act & Assert
    with pytest.raises(Exception, match="NPM API error"):
        await npm_manage_redirection(
            operation="create",
            ctx=mock_context,
            domain_names=["old.example.com"],
            forward_scheme="https",
            forward_domain_name="new.example.com",
            forward_http_code=301,
        )


# =============================================================================
# npm_list_dead_hosts Tests (6 tests)
# =============================================================================


@pytest.mark.asyncio
async def test_list_dead_hosts_all(mock_context, mock_server_context, sample_dead_host_data):
    """Test listing all dead hosts."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=[sample_dead_host_data])
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_dead_hosts(ctx=mock_context)

    # Assert
    assert result["total"] == 1
    assert len(result["dead_hosts"]) == 1
    assert result["dead_hosts"][0]["id"] == 15
    assert result["dead_hosts"][0]["domain_names"] == ["404.example.com"]
    mock_client.get.assert_called_once_with("/api/nginx/dead-hosts")


@pytest.mark.asyncio
async def test_list_dead_hosts_multiple(mock_context, mock_server_context, sample_dead_host_data):
    """Test listing multiple dead hosts."""
    # Arrange
    dead_host1 = sample_dead_host_data.copy()
    dead_host2 = sample_dead_host_data.copy()
    dead_host2["id"] = 16
    dead_host2["domain_names"] = ["*.unused.example.com"]

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=[dead_host1, dead_host2])
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_dead_hosts(ctx=mock_context)

    # Assert
    assert result["total"] == 2
    assert len(result["dead_hosts"]) == 2
    assert result["dead_hosts"][0]["id"] == 15
    assert result["dead_hosts"][1]["id"] == 16


@pytest.mark.asyncio
async def test_list_dead_hosts_filter_enabled_only(
    mock_context, sample_server_context, sample_dead_host_data
):
    """Test filtering dead hosts by enabled status."""
    # Arrange
    enabled_dead_host = sample_dead_host_data.copy()
    disabled_dead_host = sample_dead_host_data.copy()
    disabled_dead_host["id"] = 16
    disabled_dead_host["enabled"] = False

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(
        return_value=[enabled_dead_host, disabled_dead_host]
    )
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_dead_hosts(ctx=mock_context, enabled_only=True)

    # Assert
    assert result["total"] == 2  # Total in NPM
    assert result["enabled_count"] == 1  # Filtered count
    assert len(result["dead_hosts"]) == 1
    assert result["dead_hosts"][0]["enabled"] is True


@pytest.mark.asyncio
async def test_list_dead_hosts_empty_results(mock_context, mock_server_context):
    """Test listing dead hosts when none exist."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=[])
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_dead_hosts(ctx=mock_context)

    # Assert
    assert result["total"] == 0
    assert result["dead_hosts"] == []
    assert result["enabled_count"] == 0


@pytest.mark.asyncio
async def test_list_dead_hosts_specific_instance(mock_context, mock_server_context, sample_dead_host_data):
    """Test listing dead hosts from a specific instance."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=[sample_dead_host_data])
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_list_dead_hosts(ctx=mock_context, instance_name="production")

    # Assert
    assert result["total"] == 1
    mock_context.server_context.instance_manager.get_client.assert_called_once_with(
        "production"
    )


@pytest.mark.asyncio
async def test_list_dead_hosts_api_error(mock_context, mock_server_context):
    """Test handling API errors when listing dead hosts."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(
        side_effect=Exception("API connection failed")
    )
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act & Assert
    with pytest.raises(Exception, match="API connection failed"):
        await npm_list_dead_hosts(ctx=mock_context)


# =============================================================================
# npm_manage_dead_host Tests (8 tests)
# =============================================================================


@pytest.mark.asyncio
async def test_create_dead_host_basic(mock_context, mock_server_context, sample_dead_host_data):
    """Test creating a basic dead host."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=sample_dead_host_data)
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_dead_host(
        operation="create",
        ctx=mock_context,
        domain_names=["404.example.com"],
    )

    # Assert
    assert result["success"] is True
    assert result["operation"] == "create"
    assert result["dead_host"]["id"] == 15
    assert result["dead_host"]["domain_names"] == ["404.example.com"]
    mock_client.post.assert_called_once()


@pytest.mark.asyncio
async def test_create_dead_host_with_ssl(mock_context, mock_server_context, sample_dead_host_data):
    """Test creating a dead host with SSL certificate."""
    # Arrange
    dead_host_with_ssl = sample_dead_host_data.copy()
    dead_host_with_ssl["certificate_id"] = 5
    dead_host_with_ssl["ssl_forced"] = True

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=dead_host_with_ssl)
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_dead_host(
        operation="create",
        ctx=mock_context,
        domain_names=["404.example.com"],
        certificate_id=5,
        ssl_forced=True,
    )

    # Assert
    assert result["success"] is True
    assert result["dead_host"]["certificate_id"] == 5
    assert result["dead_host"]["ssl_forced"] is True


@pytest.mark.asyncio
async def test_create_dead_host_wildcard_domain(mock_context, mock_server_context, sample_dead_host_data):
    """Test creating a dead host with wildcard domain."""
    # Arrange
    wildcard_dead_host = sample_dead_host_data.copy()
    wildcard_dead_host["domain_names"] = ["*.unused.example.com"]

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=wildcard_dead_host)
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_dead_host(
        operation="create",
        ctx=mock_context,
        domain_names=["*.unused.example.com"],
    )

    # Assert
    assert result["success"] is True
    assert result["dead_host"]["domain_names"] == ["*.unused.example.com"]


@pytest.mark.asyncio
async def test_create_dead_host_missing_domain_names(mock_context, mock_server_context):
    """Test creating a dead host without domain_names (should fail)."""
    # Act & Assert
    with pytest.raises(Exception):
        await npm_manage_dead_host(
            operation="create",
            ctx=mock_context,
            domain_names=None,
        )


@pytest.mark.asyncio
async def test_update_dead_host(mock_context, mock_server_context, sample_dead_host_data):
    """Test updating an existing dead host."""
    # Arrange
    updated_dead_host = sample_dead_host_data.copy()
    updated_dead_host["certificate_id"] = 7
    updated_dead_host["ssl_forced"] = True

    mock_client = AsyncMock()
    mock_client.put = AsyncMock(return_value=updated_dead_host)
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_dead_host(
        operation="update",
        ctx=mock_context,
        host_id=15,
        certificate_id=7,
        ssl_forced=True,
    )

    # Assert
    assert result["success"] is True
    assert result["operation"] == "update"
    assert result["dead_host"]["certificate_id"] == 7
    assert result["dead_host"]["ssl_forced"] is True
    mock_client.put.assert_called_once()


@pytest.mark.asyncio
async def test_update_dead_host_missing_id(mock_context, mock_server_context):
    """Test updating a dead host without host_id (should fail)."""
    # Act & Assert
    with pytest.raises(Exception):
        await npm_manage_dead_host(
            operation="update",
            ctx=mock_context,
            host_id=None,
            certificate_id=5,
        )


@pytest.mark.asyncio
async def test_delete_dead_host(mock_context, mock_server_context):
    """Test deleting a dead host."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.delete = AsyncMock(return_value={"deleted": True})
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act
    result = await npm_manage_dead_host(
        operation="delete",
        ctx=mock_context,
        host_id=15,
    )

    # Assert
    assert result["success"] is True
    assert result["operation"] == "delete"
    assert result["host_id"] == 15
    mock_client.delete.assert_called_once_with("/api/nginx/dead-hosts/15")


@pytest.mark.asyncio
async def test_manage_dead_host_api_error(mock_context, mock_server_context):
    """Test handling API errors when managing dead hosts."""
    # Arrange
    mock_client = AsyncMock()
    mock_client.post = AsyncMock(side_effect=Exception("NPM API error"))
    mock_server_context.instance_manager.get_client = AsyncMock(
        return_value=mock_client
    )

    # Act & Assert
    with pytest.raises(Exception, match="NPM API error"):
        await npm_manage_dead_host(
            operation="create",
            ctx=mock_context,
            domain_names=["404.example.com"],
        )
