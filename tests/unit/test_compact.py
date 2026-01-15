"""Tests for response compaction utilities."""

from npm_mcp.tools.compact import (
    ESSENTIAL_CERTIFICATE_FIELDS,
    ESSENTIAL_DEAD_HOST_FIELDS,
    ESSENTIAL_PROXY_HOST_FIELDS,
    ESSENTIAL_REDIRECTION_FIELDS,
    ESSENTIAL_STREAM_FIELDS,
    ESSENTIAL_USER_FIELDS,
    compact_access_list,
    compact_certificate,
    compact_dead_host,
    compact_proxy_host,
    compact_redirection,
    compact_response_list,
    compact_stream,
    compact_user,
)


class TestCompactProxyHost:
    """Tests for compact_proxy_host function."""

    def test_keeps_essential_fields(self) -> None:
        """Should keep only essential proxy host fields."""
        full_host = {
            "id": 1,
            "domain_names": ["example.com"],
            "forward_scheme": "https",
            "forward_host": "backend",
            "forward_port": 8080,
            "enabled": True,
            "ssl_forced": True,
            "certificate_id": 5,
            "access_list_id": 2,
            "block_exploits": True,
            "caching_enabled": False,
            "websocket_support": True,
            "http2_support": True,
            "hsts_enabled": True,
            # Fields that should be removed
            "created_on": "2024-01-01T00:00:00Z",
            "modified_on": "2024-01-02T00:00:00Z",
            "owner_user_id": 1,
            "meta": {"some": "data"},
            "advanced_config": "# nginx config",
            "locations": [],
        }

        result = compact_proxy_host(full_host)

        # Should have all essential fields
        for field in ESSENTIAL_PROXY_HOST_FIELDS:
            if field in full_host:
                assert field in result

        # Should not have non-essential fields
        assert "created_on" not in result
        assert "modified_on" not in result
        assert "owner_user_id" not in result
        assert "meta" not in result
        assert "advanced_config" not in result
        assert "locations" not in result

    def test_empty_dict(self) -> None:
        """Should handle empty dict."""
        result = compact_proxy_host({})
        assert result == {}

    def test_preserves_values(self) -> None:
        """Should preserve the values of kept fields."""
        host = {
            "id": 42,
            "domain_names": ["test.com", "www.test.com"],
            "enabled": False,
        }

        result = compact_proxy_host(host)

        assert result["id"] == 42
        assert result["domain_names"] == ["test.com", "www.test.com"]
        assert result["enabled"] is False


class TestCompactCertificate:
    """Tests for compact_certificate function."""

    def test_keeps_essential_fields(self) -> None:
        """Should keep only essential certificate fields."""
        full_cert = {
            "id": 1,
            "nice_name": "My Certificate",
            "domain_names": ["example.com"],
            "expires_on": "2025-01-01T00:00:00Z",
            "provider": "letsencrypt",
            "created_on": "2024-01-01T00:00:00Z",
            # Fields that should be removed
            "modified_on": "2024-01-02T00:00:00Z",
            "owner_user_id": 1,
            "meta": {"letsencrypt_email": "test@example.com"},
        }

        result = compact_certificate(full_cert)

        for field in ESSENTIAL_CERTIFICATE_FIELDS:
            if field in full_cert:
                assert field in result

        assert "modified_on" not in result
        assert "owner_user_id" not in result
        assert "meta" not in result


class TestCompactAccessList:
    """Tests for compact_access_list function."""

    def test_keeps_essential_fields(self) -> None:
        """Should keep only essential access list fields."""
        full_list = {
            "id": 1,
            "name": "Admin Access",
            "satisfy_any": True,
            "pass_auth": False,
            "items": [
                {
                    "id": 1,
                    "directive": "allow",
                    "address": "192.168.1.0/24",
                    "created_on": "2024-01-01",
                },
                {"id": 2, "directive": "deny", "address": "all", "created_on": "2024-01-01"},
            ],
            "clients": [
                {"id": 1, "username": "admin", "password": "hashed_pw", "created_on": "2024-01-01"},
            ],
            # Fields that should be removed
            "created_on": "2024-01-01T00:00:00Z",
            "modified_on": "2024-01-02T00:00:00Z",
            "owner_user_id": 1,
        }

        result = compact_access_list(full_list)

        assert result["id"] == 1
        assert result["name"] == "Admin Access"
        assert result["satisfy_any"] is True
        assert result["pass_auth"] is False

        # Items should be compacted to only directive and address
        assert result["items"] == [
            {"directive": "allow", "address": "192.168.1.0/24"},
            {"directive": "deny", "address": "all"},
        ]

        # Clients should be compacted to only username (no passwords!)
        assert result["clients"] == [{"username": "admin"}]

        # Non-essential fields removed
        assert "created_on" not in result
        assert "modified_on" not in result
        assert "owner_user_id" not in result

    def test_handles_missing_items_clients(self) -> None:
        """Should handle missing items and clients."""
        minimal = {"id": 1, "name": "Test"}
        result = compact_access_list(minimal)

        assert result["id"] == 1
        assert result["name"] == "Test"
        assert "items" not in result
        assert "clients" not in result

    def test_handles_empty_items_clients(self) -> None:
        """Should handle empty items and clients lists."""
        with_empty = {"id": 1, "name": "Test", "items": [], "clients": []}
        result = compact_access_list(with_empty)

        # Empty lists should remain empty, not become absent
        assert result.get("items") == []
        assert result.get("clients") == []


class TestCompactStream:
    """Tests for compact_stream function."""

    def test_keeps_essential_fields(self) -> None:
        """Should keep only essential stream fields."""
        full_stream = {
            "id": 1,
            "incoming_port": 3306,
            "forwarding_host": "mysql-server",
            "forwarding_port": 3306,
            "tcp_forwarding": True,
            "udp_forwarding": False,
            "enabled": True,
            "certificate_id": None,
            # Fields that should be removed
            "created_on": "2024-01-01T00:00:00Z",
            "modified_on": "2024-01-02T00:00:00Z",
            "owner_user_id": 1,
            "meta": {},
        }

        result = compact_stream(full_stream)

        for field in ESSENTIAL_STREAM_FIELDS:
            if field in full_stream:
                assert field in result

        assert "created_on" not in result
        assert "modified_on" not in result
        assert "owner_user_id" not in result
        assert "meta" not in result


class TestCompactRedirection:
    """Tests for compact_redirection function."""

    def test_keeps_essential_fields(self) -> None:
        """Should keep only essential redirection fields."""
        full_redir = {
            "id": 1,
            "domain_names": ["old.example.com"],
            "forward_scheme": "https",
            "forward_domain_name": "new.example.com",
            "forward_http_code": 301,
            "preserve_path": True,
            "enabled": True,
            "certificate_id": 5,
            "ssl_forced": True,
            # Fields that should be removed
            "created_on": "2024-01-01T00:00:00Z",
            "modified_on": "2024-01-02T00:00:00Z",
            "owner_user_id": 1,
            "meta": {},
        }

        result = compact_redirection(full_redir)

        for field in ESSENTIAL_REDIRECTION_FIELDS:
            if field in full_redir:
                assert field in result

        assert "created_on" not in result
        assert "modified_on" not in result
        assert "owner_user_id" not in result
        assert "meta" not in result


class TestCompactDeadHost:
    """Tests for compact_dead_host function."""

    def test_keeps_essential_fields(self) -> None:
        """Should keep only essential dead host fields."""
        full_host = {
            "id": 1,
            "domain_names": ["dead.example.com"],
            "enabled": True,
            "certificate_id": 5,
            "ssl_forced": True,
            # Fields that should be removed
            "created_on": "2024-01-01T00:00:00Z",
            "modified_on": "2024-01-02T00:00:00Z",
            "owner_user_id": 1,
            "meta": {},
        }

        result = compact_dead_host(full_host)

        for field in ESSENTIAL_DEAD_HOST_FIELDS:
            if field in full_host:
                assert field in result

        assert "created_on" not in result
        assert "modified_on" not in result
        assert "owner_user_id" not in result
        assert "meta" not in result


class TestCompactUser:
    """Tests for compact_user function."""

    def test_keeps_essential_fields(self) -> None:
        """Should keep only essential user fields (no passwords)."""
        full_user = {
            "id": 1,
            "name": "Admin User",
            "nickname": "admin",
            "email": "admin@example.com",
            "is_admin": True,
            "is_disabled": False,
            "roles": ["admin"],
            "created_on": "2024-01-01T00:00:00Z",
            # Fields that should be removed
            "modified_on": "2024-01-02T00:00:00Z",
            "password": "hashed_password_value",
            "secret": "some_secret_value",
            "avatar": "https://example.com/avatar.png",
        }

        result = compact_user(full_user)

        for field in ESSENTIAL_USER_FIELDS:
            if field in full_user:
                assert field in result

        # Security: passwords should never be in result
        assert "password" not in result
        assert "secret" not in result
        assert "modified_on" not in result
        assert "avatar" not in result
        # roles should now be kept (added to essential fields)
        assert "roles" in result


class TestCompactResponseList:
    """Tests for compact_response_list function."""

    def test_applies_compact_to_all_items(self) -> None:
        """Should apply compact function to all items in list."""
        items = [
            {"id": 1, "name": "First", "extra": "data"},
            {"id": 2, "name": "Second", "extra": "more"},
        ]

        # Simple compact function that keeps only id and name
        def simple_compact(item: dict) -> dict:
            return {k: v for k, v in item.items() if k in {"id", "name"}}

        result = compact_response_list(items, simple_compact)

        assert len(result) == 2
        assert result[0] == {"id": 1, "name": "First"}
        assert result[1] == {"id": 2, "name": "Second"}

    def test_empty_list(self) -> None:
        """Should handle empty list."""
        result = compact_response_list([], compact_proxy_host)
        assert result == []

    def test_with_proxy_host_compact(self) -> None:
        """Should work with actual compact functions."""
        hosts = [
            {"id": 1, "domain_names": ["a.com"], "enabled": True, "meta": {}},
            {"id": 2, "domain_names": ["b.com"], "enabled": False, "meta": {}},
        ]

        result = compact_response_list(hosts, compact_proxy_host)

        assert len(result) == 2
        assert "meta" not in result[0]
        assert "meta" not in result[1]
        assert result[0]["id"] == 1
        assert result[1]["id"] == 2
