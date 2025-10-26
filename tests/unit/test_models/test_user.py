"""
Unit tests for User Pydantic model.

Tests cover:
- Model validation and field types
- Email validation (unique identifier)
- Role and permission configuration
- Serialization/deserialization
- Edge cases
"""

import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from npm_mcp.models.user import User


class TestUserValidation:
    """Test User model validation."""

    def test_create_user_with_minimal_fields(self):
        """Test creating a User with minimal fields."""
        user = User(
            email="admin@example.com",
            name="Admin User",
        )
        
        assert user.email == "admin@example.com"
        assert user.name == "Admin User"

    def test_create_user_with_all_fields(self):
        """Test creating a User with all fields."""
        user = User(
            id=1,
            created_on=datetime.now(timezone.utc),
            modified_on=datetime.now(timezone.utc),
            email="admin@example.com",
            name="Admin User",
            nickname="admin",
            avatar="https://example.com/avatar.png",
            is_disabled=False,
            roles=["admin"],
        )
        
        assert user.id == 1
        assert user.is_disabled is False
        assert "admin" in user.roles

    def test_email_is_required(self):
        """Test that email is required."""
        with pytest.raises(ValidationError):
            User(name="Test User")

    def test_name_is_required(self):
        """Test that name is required."""
        with pytest.raises(ValidationError):
            User(email="test@example.com")


class TestUserOptionalFields:
    """Test User optional fields and defaults."""

    def test_is_disabled_defaults_to_false(self):
        """Test that is_disabled defaults to False."""
        user = User(email="test@example.com", name="Test")
        assert user.is_disabled is False

    def test_roles_defaults_to_empty_list(self):
        """Test that roles defaults to empty list."""
        user = User(email="test@example.com", name="Test")
        assert user.roles == []


class TestUserSerialization:
    """Test User serialization."""

    def test_model_validate_from_dict(self):
        """Test creating User from dict."""
        api_response = {
            "id": 1,
            "email": "admin@example.com",
            "name": "Admin",
            "roles": ["admin"],
        }
        
        user = User.model_validate(api_response)
        assert user.id == 1


class TestUserBusinessLogic:
    """Test User business logic."""

    def test_admin_user(self):
        """Test admin user configuration."""
        user = User(
            email="admin@example.com",
            name="Administrator",
            roles=["admin"],
        )
        
        assert "admin" in user.roles

    def test_disabled_user(self):
        """Test disabled user."""
        user = User(
            email="disabled@example.com",
            name="Disabled User",
            is_disabled=True,
        )
        
        assert user.is_disabled is True
