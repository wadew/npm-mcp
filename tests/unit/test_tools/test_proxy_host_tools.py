"""
Unit tests for NPM proxy host management MCP tools.

This module tests the 3 proxy host management tools:
1. npm_list_proxy_hosts - List all proxy hosts with filtering
2. npm_get_proxy_host - Get detailed proxy host information
3. npm_manage_proxy_host - Create, update, delete, enable, disable proxy hosts

Tests follow TDD methodology (RED phase - write tests before implementation).
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

# Test data constants
SAMPLE_PROXY_HOST_1 = {
    "id": 1,
    "created_on": "2025-10-26T10:00:00Z",
    "modified_on": "2025-10-26T10:00:00Z",
    "owner_user_id": 1,
    "domain_names": ["api.example.com", "www.api.example.com"],
    "forward_scheme": "http",
    "forward_host": "192.168.1.100",
    "forward_port": 3000,
    "certificate_id": 5,
    "ssl_forced": True,
    "hsts_enabled": True,
    "hsts_subdomains": False,
    "http2_support": True,
    "allow_websocket_upgrade": True,
    "caching_enabled": False,
    "block_exploits": True,
    "access_list_id": 3,
    "advanced_config": "proxy_read_timeout 300s;",
    "enabled": True,
    "meta": {"description": "API Gateway"},
    "locations": []
}

SAMPLE_PROXY_HOST_2 = {
    "id": 2,
    "created_on": "2025-10-25T09:00:00Z",
    "modified_on": "2025-10-25T09:00:00Z",
    "owner_user_id": 1,
    "domain_names": ["web.example.com"],
    "forward_scheme": "https",
    "forward_host": "192.168.1.101",
    "forward_port": 443,
    "certificate_id": None,
    "ssl_forced": False,
    "hsts_enabled": False,
    "hsts_subdomains": False,
    "http2_support": False,
    "allow_websocket_upgrade": False,
    "caching_enabled": True,
    "block_exploits": True,
    "access_list_id": None,
    "advanced_config": None,
    "enabled": False,
    "meta": {},
    "locations": []
}

SAMPLE_PROXY_HOST_WITH_LOCATIONS = {
    "id": 3,
    "created_on": "2025-10-24T08:00:00Z",
    "modified_on": "2025-10-24T08:00:00Z",
    "owner_user_id": 1,
    "domain_names": ["multi.example.com"],
    "forward_scheme": "http",
    "forward_host": "192.168.1.102",
    "forward_port": 8080,
    "certificate_id": 5,
    "ssl_forced": True,
    "hsts_enabled": True,
    "hsts_subdomains": True,
    "http2_support": True,
    "allow_websocket_upgrade": True,
    "caching_enabled": False,
    "block_exploits": True,
    "access_list_id": None,
    "advanced_config": "",
    "enabled": True,
    "meta": {},
    "locations": [
        {
            "path": "/api",
            "forward_scheme": "http",
            "forward_host": "192.168.1.103",
            "forward_port": 8081,
            "forward_path": "/v1/api",
            "advanced_config": ""
        },
        {
            "path": "/static",
            "forward_scheme": "http",
            "forward_host": "192.168.1.104",
            "forward_port": 8082,
            "forward_path": "/",
            "advanced_config": ""
        }
    ]
}


@pytest.fixture
def mock_server_context():
    """Create a mock ServerContext with required components."""
    from unittest.mock import MagicMock

    context = MagicMock()
    context.config = MagicMock()
    context.instance_manager = MagicMock()
    context.logger = MagicMock()

    return context


@pytest.fixture
def mock_mcp_context(mock_server_context):
    """Create a mock MCP Context with ServerContext as lifespan context."""
    context = MagicMock()
    context.request_context = MagicMock()
    context.request_context.lifespan_context = mock_server_context

    return context


@pytest.fixture
def mock_npm_client():
    """Create a mock NPMClient with common API responses."""
    client = AsyncMock()

    # Default successful responses
    client.get = AsyncMock()
    client.post = AsyncMock()
    client.put = AsyncMock()
    client.delete = AsyncMock()

    return client


# ============================================================================
# Tests for npm_list_proxy_hosts
# ============================================================================

class TestListProxyHosts:
    """Tests for npm_list_proxy_hosts tool."""

    @pytest.mark.asyncio
    async def test_list_all_proxy_hosts(self, mock_mcp_context, mock_npm_client):
        """Test listing all proxy hosts without filters."""
        # Arrange
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = [SAMPLE_PROXY_HOST_1, SAMPLE_PROXY_HOST_2]

        # Act
        result = await proxy_host.npm_list_proxy_hosts(mock_mcp_context)

        # Assert
        assert result["success"] is True
        assert len(result["proxy_hosts"]) == 2
        assert result["total"] == 2
        mock_npm_client.get.assert_called_once_with("/api/nginx/proxy-hosts")

    @pytest.mark.asyncio
    async def test_list_proxy_hosts_with_domain_filter(self, mock_mcp_context, mock_npm_client):
        """Test listing proxy hosts filtered by domain name."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = [SAMPLE_PROXY_HOST_1]

        # Act
        result = await proxy_host.npm_list_proxy_hosts(
            mock_mcp_context,
            domain_filter="api.example.com"
        )

        # Assert
        assert result["success"] is True
        assert len(result["proxy_hosts"]) == 1
        assert "api.example.com" in result["proxy_hosts"][0]["domain_names"]

    @pytest.mark.asyncio
    async def test_list_proxy_hosts_enabled_only(self, mock_mcp_context, mock_npm_client):
        """Test listing only enabled proxy hosts."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = [SAMPLE_PROXY_HOST_1]

        # Act
        result = await proxy_host.npm_list_proxy_hosts(
            mock_mcp_context,
            enabled_only=True
        )

        # Assert
        assert result["success"] is True
        assert len(result["proxy_hosts"]) == 1
        assert result["proxy_hosts"][0]["enabled"] is True

    @pytest.mark.asyncio
    async def test_list_proxy_hosts_with_specific_instance(self, mock_mcp_context, mock_npm_client):
        """Test listing proxy hosts for a specific instance."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = [SAMPLE_PROXY_HOST_1]

        # Act
        result = await proxy_host.npm_list_proxy_hosts(
            mock_mcp_context,
            instance_name="production"
        )

        # Assert
        assert result["success"] is True
        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client.assert_called_once_with(
            "production"
        )

    @pytest.mark.asyncio
    async def test_list_proxy_hosts_empty_result(self, mock_mcp_context, mock_npm_client):
        """Test listing proxy hosts when no hosts exist."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = []

        # Act
        result = await proxy_host.npm_list_proxy_hosts(mock_mcp_context)

        # Assert
        assert result["success"] is True
        assert result["proxy_hosts"] == []
        assert result["total"] == 0

    @pytest.mark.asyncio
    async def test_list_proxy_hosts_with_pagination(self, mock_mcp_context, mock_npm_client):
        """Test listing proxy hosts with pagination parameters."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = [SAMPLE_PROXY_HOST_1]

        # Act
        result = await proxy_host.npm_list_proxy_hosts(
            mock_mcp_context,
            page=2,
            limit=25
        )

        # Assert
        assert result["success"] is True
        assert result["page"] == 2
        assert result["limit"] == 25

    @pytest.mark.asyncio
    async def test_list_proxy_hosts_api_error(self, mock_mcp_context, mock_npm_client):
        """Test handling API errors when listing proxy hosts."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.side_effect = Exception("API connection failed")

        # Act
        result = await proxy_host.npm_list_proxy_hosts(mock_mcp_context)

        # Assert
        assert result["success"] is False
        assert "error" in result
        assert "API connection failed" in result["error"]

    @pytest.mark.asyncio
    async def test_list_proxy_hosts_instance_not_found(self, mock_mcp_context):
        """Test listing proxy hosts when instance doesn't exist."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            side_effect=Exception("Instance 'nonexistent' not found")
        )

        # Act
        result = await proxy_host.npm_list_proxy_hosts(
            mock_mcp_context,
            instance_name="nonexistent"
        )

        # Assert
        assert result["success"] is False
        assert "error" in result


# ============================================================================
# Tests for npm_get_proxy_host
# ============================================================================

class TestGetProxyHost:
    """Tests for npm_get_proxy_host tool."""

    @pytest.mark.asyncio
    async def test_get_proxy_host_by_id(self, mock_mcp_context, mock_npm_client):
        """Test getting proxy host details by ID."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = SAMPLE_PROXY_HOST_1

        # Act
        result = await proxy_host.npm_get_proxy_host(
            mock_mcp_context,
            host_id=1
        )

        # Assert
        assert result["success"] is True
        assert result["proxy_host"]["id"] == 1
        assert result["proxy_host"]["domain_names"] == ["api.example.com", "www.api.example.com"]
        mock_npm_client.get.assert_called_once_with("/api/nginx/proxy-hosts/1")

    @pytest.mark.asyncio
    async def test_get_proxy_host_by_domain_name(self, mock_mcp_context, mock_npm_client):
        """Test getting proxy host by domain name."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        # First call returns list of all hosts, then we filter
        mock_npm_client.get.return_value = [SAMPLE_PROXY_HOST_1, SAMPLE_PROXY_HOST_2]

        # Act
        result = await proxy_host.npm_get_proxy_host(
            mock_mcp_context,
            domain_name="api.example.com"
        )

        # Assert
        assert result["success"] is True
        assert "api.example.com" in result["proxy_host"]["domain_names"]

    @pytest.mark.asyncio
    async def test_get_proxy_host_with_locations(self, mock_mcp_context, mock_npm_client):
        """Test getting proxy host with location-based routing rules."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = SAMPLE_PROXY_HOST_WITH_LOCATIONS

        # Act
        result = await proxy_host.npm_get_proxy_host(
            mock_mcp_context,
            host_id=3
        )

        # Assert
        assert result["success"] is True
        assert len(result["proxy_host"]["locations"]) == 2
        assert result["proxy_host"]["locations"][0]["path"] == "/api"
        assert result["proxy_host"]["locations"][1]["path"] == "/static"

    @pytest.mark.asyncio
    async def test_get_proxy_host_with_specific_instance(self, mock_mcp_context, mock_npm_client):
        """Test getting proxy host from a specific instance."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = SAMPLE_PROXY_HOST_1

        # Act
        result = await proxy_host.npm_get_proxy_host(
            mock_mcp_context,
            host_id=1,
            instance_name="staging"
        )

        # Assert
        assert result["success"] is True
        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client.assert_called_once_with(
            "staging"
        )

    @pytest.mark.asyncio
    async def test_get_proxy_host_not_found(self, mock_mcp_context, mock_npm_client):
        """Test getting non-existent proxy host."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.side_effect = Exception("Proxy host not found")

        # Act
        result = await proxy_host.npm_get_proxy_host(
            mock_mcp_context,
            host_id=999
        )

        # Assert
        assert result["success"] is False
        assert "error" in result

    @pytest.mark.asyncio
    async def test_get_proxy_host_domain_name_not_found(self, mock_mcp_context, mock_npm_client):
        """Test getting proxy host by non-existent domain name."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.return_value = [SAMPLE_PROXY_HOST_1, SAMPLE_PROXY_HOST_2]

        # Act
        result = await proxy_host.npm_get_proxy_host(
            mock_mcp_context,
            domain_name="nonexistent.example.com"
        )

        # Assert
        assert result["success"] is False
        assert "error" in result
        assert "not found" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_get_proxy_host_missing_parameters(self, mock_mcp_context, mock_npm_client):
        """Test getting proxy host without required parameters."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )

        # Act
        result = await proxy_host.npm_get_proxy_host(mock_mcp_context)

        # Assert
        assert result["success"] is False
        assert "error" in result
        assert "host_id or domain_name" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_get_proxy_host_api_error(self, mock_mcp_context, mock_npm_client):
        """Test handling API errors when getting proxy host."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.get.side_effect = Exception("Connection timeout")

        # Act
        result = await proxy_host.npm_get_proxy_host(
            mock_mcp_context,
            host_id=1
        )

        # Assert
        assert result["success"] is False
        assert "error" in result


# ============================================================================
# Tests for npm_manage_proxy_host - CREATE operation
# ============================================================================

class TestManageProxyHostCreate:
    """Tests for npm_manage_proxy_host tool - CREATE operation."""

    @pytest.mark.asyncio
    async def test_create_proxy_host_minimal(self, mock_mcp_context, mock_npm_client):
        """Test creating proxy host with minimal required parameters."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.post.return_value = SAMPLE_PROXY_HOST_1

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="create",
            ctx=mock_mcp_context,
            domain_names=["api.example.com"],
            forward_host="192.168.1.100",
            forward_port=3000,
            forward_scheme="http"
        )

        # Assert
        assert result["success"] is True
        assert result["operation"] == "create"
        assert result["proxy_host"]["id"] == 1
        mock_npm_client.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_proxy_host_with_ssl(self, mock_mcp_context, mock_npm_client):
        """Test creating proxy host with SSL configuration."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.post.return_value = SAMPLE_PROXY_HOST_1

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="create",
            ctx=mock_mcp_context,
            domain_names=["api.example.com", "www.api.example.com"],
            forward_host="192.168.1.100",
            forward_port=3000,
            forward_scheme="http",
            certificate_id=5,
            force_ssl=True,
            hsts_enabled=True,
            hsts_subdomains=False
        )

        # Assert
        assert result["success"] is True
        assert result["proxy_host"]["certificate_id"] == 5
        assert result["proxy_host"]["ssl_forced"] is True

    @pytest.mark.asyncio
    async def test_create_proxy_host_with_features(self, mock_mcp_context, mock_npm_client):
        """Test creating proxy host with various feature flags."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.post.return_value = SAMPLE_PROXY_HOST_1

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="create",
            ctx=mock_mcp_context,
            domain_names=["api.example.com"],
            forward_host="192.168.1.100",
            forward_port=3000,
            forward_scheme="http",
            http2_support=True,
            websocket_support=True,
            block_exploits=True,
            caching_enabled=False
        )

        # Assert
        assert result["success"] is True
        assert result["proxy_host"]["http2_support"] is True
        assert result["proxy_host"]["allow_websocket_upgrade"] is True

    @pytest.mark.asyncio
    async def test_create_proxy_host_with_access_list(self, mock_mcp_context, mock_npm_client):
        """Test creating proxy host with access list."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.post.return_value = SAMPLE_PROXY_HOST_1

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="create",
            ctx=mock_mcp_context,
            domain_names=["api.example.com"],
            forward_host="192.168.1.100",
            forward_port=3000,
            forward_scheme="http",
            access_list_id=3
        )

        # Assert
        assert result["success"] is True
        assert result["proxy_host"]["access_list_id"] == 3

    @pytest.mark.asyncio
    async def test_create_proxy_host_with_locations(self, mock_mcp_context, mock_npm_client):
        """Test creating proxy host with location-based routing."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.post.return_value = SAMPLE_PROXY_HOST_WITH_LOCATIONS

        locations = [
            {
                "path": "/api",
                "forward_scheme": "http",
                "forward_host": "192.168.1.103",
                "forward_port": 8081,
                "forward_path": "/v1/api"
            }
        ]

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="create",
            ctx=mock_mcp_context,
            domain_names=["multi.example.com"],
            forward_host="192.168.1.102",
            forward_port=8080,
            forward_scheme="http",
            locations=locations
        )

        # Assert
        assert result["success"] is True
        assert len(result["proxy_host"]["locations"]) >= 1

    @pytest.mark.asyncio
    async def test_create_proxy_host_with_advanced_config(self, mock_mcp_context, mock_npm_client):
        """Test creating proxy host with advanced Nginx configuration."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.post.return_value = SAMPLE_PROXY_HOST_1

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="create",
            ctx=mock_mcp_context,
            domain_names=["api.example.com"],
            forward_host="192.168.1.100",
            forward_port=3000,
            forward_scheme="http",
            advanced_config="proxy_read_timeout 300s;\nproxy_connect_timeout 60s;"
        )

        # Assert
        assert result["success"] is True
        assert result["proxy_host"]["advanced_config"] is not None

    @pytest.mark.asyncio
    async def test_create_proxy_host_missing_required_params(self, mock_mcp_context, mock_npm_client):
        """Test creating proxy host without required parameters."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="create",
            ctx=mock_mcp_context,
            domain_names=["api.example.com"]
            # Missing forward_host, forward_port, forward_scheme
        )

        # Assert
        assert result["success"] is False
        assert "error" in result
        assert "required" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_create_proxy_host_invalid_port(self, mock_mcp_context, mock_npm_client):
        """Test creating proxy host with invalid port number."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="create",
            ctx=mock_mcp_context,
            domain_names=["api.example.com"],
            forward_host="192.168.1.100",
            forward_port=70000,  # Invalid port
            forward_scheme="http"
        )

        # Assert
        assert result["success"] is False
        assert "error" in result
        assert "port" in result["error"].lower()


# ============================================================================
# Tests for npm_manage_proxy_host - UPDATE operation
# ============================================================================

class TestManageProxyHostUpdate:
    """Tests for npm_manage_proxy_host tool - UPDATE operation."""

    @pytest.mark.asyncio
    async def test_update_proxy_host_basic(self, mock_mcp_context, mock_npm_client):
        """Test updating proxy host with basic parameters."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        updated_host = SAMPLE_PROXY_HOST_1.copy()
        updated_host["forward_port"] = 3001
        # Mock both GET (to fetch current) and PUT (to update)
        mock_npm_client.get.return_value = SAMPLE_PROXY_HOST_1.copy()
        mock_npm_client.put.return_value = updated_host

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="update",
            ctx=mock_mcp_context,
            host_id=1,
            forward_port=3001
        )

        # Assert
        assert result["success"] is True
        assert result["operation"] == "update"
        assert result["proxy_host"]["forward_port"] == 3001
        mock_npm_client.put.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_proxy_host_domain_names(self, mock_mcp_context, mock_npm_client):
        """Test updating proxy host domain names."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        updated_host = SAMPLE_PROXY_HOST_1.copy()
        updated_host["domain_names"] = ["new.example.com", "www.new.example.com"]
        # Mock both GET (to fetch current) and PUT (to update)
        mock_npm_client.get.return_value = SAMPLE_PROXY_HOST_1.copy()
        mock_npm_client.put.return_value = updated_host

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="update",
            ctx=mock_mcp_context,
            host_id=1,
            domain_names=["new.example.com", "www.new.example.com"]
        )

        # Assert
        assert result["success"] is True
        assert "new.example.com" in result["proxy_host"]["domain_names"]

    @pytest.mark.asyncio
    async def test_update_proxy_host_ssl_settings(self, mock_mcp_context, mock_npm_client):
        """Test updating proxy host SSL settings."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        updated_host = SAMPLE_PROXY_HOST_1.copy()
        updated_host["certificate_id"] = 10
        updated_host["hsts_subdomains"] = True
        # Mock both GET (to fetch current) and PUT (to update)
        mock_npm_client.get.return_value = SAMPLE_PROXY_HOST_1.copy()
        mock_npm_client.put.return_value = updated_host

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="update",
            ctx=mock_mcp_context,
            host_id=1,
            certificate_id=10,
            hsts_subdomains=True
        )

        # Assert
        assert result["success"] is True
        assert result["proxy_host"]["certificate_id"] == 10
        assert result["proxy_host"]["hsts_subdomains"] is True

    @pytest.mark.asyncio
    async def test_update_proxy_host_missing_host_id(self, mock_mcp_context, mock_npm_client):
        """Test updating proxy host without host_id."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="update",
            ctx=mock_mcp_context,
            forward_port=3001
        )

        # Assert
        assert result["success"] is False
        assert "error" in result
        assert "host_id" in result["error"].lower()


# ============================================================================
# Tests for npm_manage_proxy_host - DELETE, ENABLE, DISABLE operations
# ============================================================================

class TestManageProxyHostOtherOperations:
    """Tests for npm_manage_proxy_host tool - DELETE, ENABLE, DISABLE operations."""

    @pytest.mark.asyncio
    async def test_delete_proxy_host(self, mock_mcp_context, mock_npm_client):
        """Test deleting a proxy host."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        mock_npm_client.delete.return_value = {"success": True}

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="delete",
            ctx=mock_mcp_context,
            host_id=1
        )

        # Assert
        assert result["success"] is True
        assert result["operation"] == "delete"
        mock_npm_client.delete.assert_called_once_with("/api/nginx/proxy-hosts/1")

    @pytest.mark.asyncio
    async def test_enable_proxy_host(self, mock_mcp_context, mock_npm_client):
        """Test enabling a proxy host."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        enabled_host = SAMPLE_PROXY_HOST_2.copy()
        enabled_host["enabled"] = True
        mock_npm_client.put.return_value = enabled_host

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="enable",
            ctx=mock_mcp_context,
            host_id=2
        )

        # Assert
        assert result["success"] is True
        assert result["operation"] == "enable"
        assert result["proxy_host"]["enabled"] is True

    @pytest.mark.asyncio
    async def test_disable_proxy_host(self, mock_mcp_context, mock_npm_client):
        """Test disabling a proxy host."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )
        disabled_host = SAMPLE_PROXY_HOST_1.copy()
        disabled_host["enabled"] = False
        mock_npm_client.put.return_value = disabled_host

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="disable",
            ctx=mock_mcp_context,
            host_id=1
        )

        # Assert
        assert result["success"] is True
        assert result["operation"] == "disable"
        assert result["proxy_host"]["enabled"] is False

    @pytest.mark.asyncio
    async def test_delete_proxy_host_missing_host_id(self, mock_mcp_context, mock_npm_client):
        """Test deleting proxy host without host_id."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="delete",
            ctx=mock_mcp_context
        )

        # Assert
        assert result["success"] is False
        assert "error" in result
        assert "host_id" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_invalid_operation(self, mock_mcp_context, mock_npm_client):
        """Test using invalid operation type."""
        from src.npm_mcp.tools import proxy_host

        mock_mcp_context.request_context.lifespan_context.instance_manager.get_client = AsyncMock(
            return_value=mock_npm_client
        )

        # Act
        result = await proxy_host.npm_manage_proxy_host(
            operation="invalid_op",
            ctx=mock_mcp_context,
            host_id=1
        )

        # Assert
        assert result["success"] is False
        assert "error" in result
        assert "invalid" in result["error"].lower() or "operation" in result["error"].lower()
