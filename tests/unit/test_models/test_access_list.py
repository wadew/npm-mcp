"""
Unit tests for AccessList Pydantic model.

Tests cover:
- Model validation and field types
- Directive validation (allow/deny)
- IP address validation (IPv4, IPv6, CIDR)
- HTTP Basic Auth clients
- Serialization/deserialization
- Edge cases and boundary conditions
"""

import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from npm_mcp.models.access_list import AccessList, AccessListClient, AccessListItem


class TestAccessListValidation:
    """Test AccessList model validation and field types."""

    def test_create_access_list_with_minimal_fields(self):
        """Test creating an AccessList with minimal fields."""
        access_list = AccessList(
            name="My Access List",
            items=[
                {
                    "directive": "allow",
                    "address": "192.168.1.0/24",
                }
            ],
        )

        assert access_list.name == "My Access List"
        assert len(access_list.items) == 1

    def test_create_access_list_with_all_fields(self):
        """Test creating an AccessList with all fields populated."""
        access_list = AccessList(
            id=1,
            created_on=datetime.now(UTC),
            modified_on=datetime.now(UTC),
            name="Production Access List",
            satisfy_any=True,
            pass_auth=False,
            items=[
                {
                    "directive": "allow",
                    "address": "192.168.1.0/24",
                },
                {
                    "directive": "deny",
                    "address": "all",
                },
            ],
            clients=[
                {
                    "username": "admin",
                    "password": "secure_password",
                }
            ],
            meta={"department": "IT"},
        )

        assert access_list.id == 1
        assert access_list.name == "Production Access List"
        assert access_list.satisfy_any is True
        assert len(access_list.items) == 2
        assert len(access_list.clients) == 1

    def test_name_is_required(self):
        """Test that name is required."""
        with pytest.raises(ValidationError) as exc_info:
            AccessList(
                items=[{"directive": "allow", "address": "192.168.1.1"}],
            )

        assert "name" in str(exc_info.value)


class TestAccessListItemValidation:
    """Test AccessListItem model validation."""

    def test_create_item_with_allow_directive(self):
        """Test creating an item with 'allow' directive."""
        item = AccessListItem(
            directive="allow",
            address="192.168.1.100",
        )

        assert item.directive == "allow"
        assert item.address == "192.168.1.100"

    def test_create_item_with_deny_directive(self):
        """Test creating an item with 'deny' directive."""
        item = AccessListItem(
            directive="deny",
            address="10.0.0.0/8",
        )

        assert item.directive == "deny"
        assert item.address == "10.0.0.0/8"

    def test_directive_must_be_valid(self):
        """Test that directive must be 'allow' or 'deny'."""
        with pytest.raises(ValidationError) as exc_info:
            AccessListItem(
                directive="block",  # Invalid
                address="192.168.1.1",
            )

        assert "directive" in str(exc_info.value)

    def test_address_can_be_all(self):
        """Test that address can be 'all'."""
        item = AccessListItem(
            directive="deny",
            address="all",
        )

        assert item.address == "all"

    def test_address_ipv4_single(self):
        """Test single IPv4 address."""
        item = AccessListItem(
            directive="allow",
            address="192.168.1.1",
        )

        assert item.address == "192.168.1.1"

    def test_address_ipv4_cidr(self):
        """Test IPv4 CIDR notation."""
        item = AccessListItem(
            directive="allow",
            address="10.0.0.0/8",
        )

        assert item.address == "10.0.0.0/8"

    def test_address_ipv6_single(self):
        """Test single IPv6 address."""
        item = AccessListItem(
            directive="allow",
            address="2001:0db8:85a3:0000:0000:8a2e:0370:7334",
        )

        assert "2001" in item.address

    def test_address_ipv6_cidr(self):
        """Test IPv6 CIDR notation."""
        item = AccessListItem(
            directive="allow",
            address="2001:db8::/32",
        )

        assert item.address == "2001:db8::/32"


class TestAccessListClientValidation:
    """Test AccessListClient model validation."""

    def test_create_client_with_username_password(self):
        """Test creating a client with username and password."""
        client = AccessListClient(
            username="admin",
            password="secure_password123",
        )

        assert client.username == "admin"
        assert client.password == "secure_password123"

    def test_username_is_required(self):
        """Test that username is required."""
        with pytest.raises(ValidationError) as exc_info:
            AccessListClient(
                password="password",
            )

        assert "username" in str(exc_info.value)

    def test_password_is_required(self):
        """Test that password is required."""
        with pytest.raises(ValidationError) as exc_info:
            AccessListClient(
                username="admin",
            )

        assert "password" in str(exc_info.value)


class TestAccessListOptionalFields:
    """Test AccessList optional fields and defaults."""

    def test_id_defaults_to_none(self):
        """Test that id is optional and defaults to None."""
        access_list = AccessList(
            name="Test",
            items=[{"directive": "allow", "address": "all"}],
        )

        assert access_list.id is None

    def test_satisfy_any_defaults_to_false(self):
        """Test that satisfy_any defaults to False."""
        access_list = AccessList(
            name="Test",
            items=[{"directive": "allow", "address": "all"}],
        )

        assert access_list.satisfy_any is False

    def test_pass_auth_defaults_to_false(self):
        """Test that pass_auth defaults to False."""
        access_list = AccessList(
            name="Test",
            items=[{"directive": "allow", "address": "all"}],
        )

        assert access_list.pass_auth is False

    def test_clients_defaults_to_empty_list(self):
        """Test that clients defaults to empty list."""
        access_list = AccessList(
            name="Test",
            items=[{"directive": "allow", "address": "all"}],
        )

        assert access_list.clients == []

    def test_meta_defaults_to_empty_dict(self):
        """Test that meta defaults to empty dict."""
        access_list = AccessList(
            name="Test",
            items=[{"directive": "allow", "address": "all"}],
        )

        assert access_list.meta == {}


class TestAccessListSerialization:
    """Test AccessList serialization and deserialization."""

    def test_model_dump_includes_all_fields(self):
        """Test that model_dump() includes all fields."""
        access_list = AccessList(
            name="Test Access List",
            items=[{"directive": "allow", "address": "192.168.1.0/24"}],
        )

        data = access_list.model_dump()

        assert "name" in data
        assert "items" in data
        assert "satisfy_any" in data

    def test_model_dump_json_serializable(self):
        """Test that model can be serialized to JSON."""
        access_list = AccessList(
            name="Test",
            items=[
                {"directive": "allow", "address": "192.168.1.0/24"},
                {"directive": "deny", "address": "all"},
            ],
        )

        json_str = access_list.model_dump_json()
        data = json.loads(json_str)

        assert data["name"] == "Test"
        assert len(data["items"]) == 2

    def test_model_validate_from_dict(self):
        """Test creating AccessList from dict (API response simulation)."""
        api_response = {
            "id": 1,
            "name": "Production Access",
            "satisfy_any": True,
            "pass_auth": False,
            "items": [
                {
                    "directive": "allow",
                    "address": "10.0.0.0/8",
                },
            ],
            "clients": [],
        }

        access_list = AccessList.model_validate(api_response)

        assert access_list.id == 1
        assert access_list.name == "Production Access"
        assert access_list.satisfy_any is True

    def test_model_validate_from_json_string(self):
        """Test creating AccessList from JSON string."""
        json_str = json.dumps(
            {
                "name": "Office Network",
                "items": [
                    {"directive": "allow", "address": "192.168.1.0/24"},
                ],
            }
        )

        access_list = AccessList.model_validate_json(json_str)

        assert access_list.name == "Office Network"
        assert len(access_list.items) == 1


class TestAccessListBusinessLogic:
    """Test AccessList business logic and use cases."""

    def test_multiple_items_allow_and_deny(self):
        """Test access list with multiple allow and deny rules."""
        access_list = AccessList(
            name="Complex Rules",
            items=[
                {"directive": "allow", "address": "192.168.1.0/24"},
                {"directive": "allow", "address": "10.0.0.0/8"},
                {"directive": "deny", "address": "all"},
            ],
        )

        assert len(access_list.items) == 3

    def test_satisfy_any_logic(self):
        """Test satisfy_any flag for OR logic."""
        access_list = AccessList(
            name="Satisfy Any",
            satisfy_any=True,
            items=[{"directive": "allow", "address": "192.168.1.0/24"}],
            clients=[{"username": "admin", "password": "pass"}],
        )

        # satisfy_any=True means satisfy IP OR password (not both)
        assert access_list.satisfy_any is True

    def test_satisfy_all_logic(self):
        """Test satisfy_any=False for AND logic."""
        access_list = AccessList(
            name="Satisfy All",
            satisfy_any=False,
            items=[{"directive": "allow", "address": "192.168.1.0/24"}],
            clients=[{"username": "admin", "password": "pass"}],
        )

        # satisfy_any=False means satisfy IP AND password (both required)
        assert access_list.satisfy_any is False

    def test_multiple_http_basic_auth_users(self):
        """Test access list with multiple HTTP basic auth users."""
        access_list = AccessList(
            name="Multi User",
            items=[{"directive": "allow", "address": "all"}],
            clients=[
                {"username": "admin", "password": "admin_pass"},
                {"username": "user1", "password": "user1_pass"},
                {"username": "user2", "password": "user2_pass"},
            ],
        )

        assert len(access_list.clients) == 3

    def test_pass_auth_flag(self):
        """Test pass_auth flag for authentication pass-through."""
        access_list = AccessList(
            name="Pass Auth",
            pass_auth=True,
            items=[{"directive": "allow", "address": "all"}],
        )

        assert access_list.pass_auth is True

    def test_timestamps_can_be_set(self):
        """Test that created_on and modified_on can be set."""
        now = datetime.now(UTC)
        access_list = AccessList(
            name="Test",
            items=[{"directive": "allow", "address": "all"}],
            created_on=now,
            modified_on=now,
        )

        assert access_list.created_on == now
        assert access_list.modified_on == now
