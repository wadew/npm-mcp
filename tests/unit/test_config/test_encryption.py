"""Tests for credential encryption functionality.

This module tests the credential encryption/decryption following TDD methodology:
- Password encryption using cryptography.fernet
- Password decryption
- Key generation and management
- Error handling for invalid keys/encrypted data
"""

import base64
from pathlib import Path

import pytest
from cryptography.fernet import Fernet, InvalidToken

from npm_mcp.config.encryption import CredentialEncryptor


class TestCredentialEncryptor:
    """Tests for CredentialEncryptor class."""

    def test_generate_key(self) -> None:
        """Test generating a new encryption key."""
        encryptor = CredentialEncryptor()
        key = encryptor.generate_key()

        # Fernet keys are base64-encoded 32-byte keys
        assert isinstance(key, bytes)
        assert len(base64.urlsafe_b64decode(key)) == 32

    def test_encrypt_password(self) -> None:
        """Test encrypting a password."""
        key = Fernet.generate_key()
        encryptor = CredentialEncryptor(key=key)

        password = "my-secret-password"
        encrypted = encryptor.encrypt(password)

        # Encrypted data should be different from original
        assert encrypted != password
        # Encrypted data should be a string (base64-encoded)
        assert isinstance(encrypted, str)
        # Should be able to base64 decode it
        base64.urlsafe_b64decode(encrypted.encode())

    def test_decrypt_password(self) -> None:
        """Test decrypting a password."""
        key = Fernet.generate_key()
        encryptor = CredentialEncryptor(key=key)

        original_password = "my-secret-password"
        encrypted = encryptor.encrypt(original_password)
        decrypted = encryptor.decrypt(encrypted)

        assert decrypted == original_password

    def test_encrypt_decrypt_roundtrip(self) -> None:
        """Test that encrypt/decrypt is a perfect roundtrip."""
        key = Fernet.generate_key()
        encryptor = CredentialEncryptor(key=key)

        test_passwords = [
            "simple",
            "complex!@#$%^&*()_+-={}[]|:;<>?,./",
            "with spaces and unicode: 你好世界 🎉",
            "",  # Empty string
            "a" * 1000,  # Long password
        ]

        for password in test_passwords:
            encrypted = encryptor.encrypt(password)
            decrypted = encryptor.decrypt(encrypted)
            assert decrypted == password, f"Failed for password: {password!r}"

    def test_decrypt_with_wrong_key(self) -> None:
        """Test that decryption fails with wrong key."""
        key1 = Fernet.generate_key()
        key2 = Fernet.generate_key()

        encryptor1 = CredentialEncryptor(key=key1)
        encryptor2 = CredentialEncryptor(key=key2)

        password = "secret"
        encrypted = encryptor1.encrypt(password)

        # Trying to decrypt with wrong key should raise InvalidToken
        with pytest.raises(InvalidToken):
            encryptor2.decrypt(encrypted)

    def test_decrypt_invalid_data(self) -> None:
        """Test that decryption fails for invalid encrypted data."""
        key = Fernet.generate_key()
        encryptor = CredentialEncryptor(key=key)

        # Invalid base64
        with pytest.raises(Exception):  # Could be InvalidToken or other
            encryptor.decrypt("not-valid-encrypted-data")

        # Valid base64 but not encrypted with Fernet
        invalid_encrypted = base64.urlsafe_b64encode(b"random data").decode()
        with pytest.raises(InvalidToken):
            encryptor.decrypt(invalid_encrypted)

    def test_save_key_to_file(self, tmp_path: Path) -> None:
        """Test saving encryption key to a file."""
        key_file = tmp_path / "encryption.key"
        encryptor = CredentialEncryptor()

        key = encryptor.generate_key()
        encryptor.save_key(key, key_file)

        # File should exist and contain the key
        assert key_file.exists()
        saved_key = key_file.read_bytes()
        assert saved_key == key

    def test_load_key_from_file(self, tmp_path: Path) -> None:
        """Test loading encryption key from a file."""
        key_file = tmp_path / "encryption.key"
        original_key = Fernet.generate_key()
        key_file.write_bytes(original_key)

        encryptor = CredentialEncryptor()
        loaded_key = encryptor.load_key(key_file)

        assert loaded_key == original_key

    def test_save_and_load_key_roundtrip(self, tmp_path: Path) -> None:
        """Test that save/load key is a perfect roundtrip."""
        key_file = tmp_path / "encryption.key"
        encryptor = CredentialEncryptor()

        # Generate and save key
        original_key = encryptor.generate_key()
        encryptor.save_key(original_key, key_file)

        # Load key and verify
        loaded_key = encryptor.load_key(key_file)
        assert loaded_key == original_key

        # Encrypt/decrypt with loaded key should work
        encryptor_with_loaded_key = CredentialEncryptor(key=loaded_key)
        password = "test-password"
        encrypted = encryptor_with_loaded_key.encrypt(password)
        decrypted = encryptor_with_loaded_key.decrypt(encrypted)
        assert decrypted == password

    def test_load_key_from_nonexistent_file(self, tmp_path: Path) -> None:
        """Test that FileNotFoundError is raised for non-existent key file."""
        key_file = tmp_path / "nonexistent.key"
        encryptor = CredentialEncryptor()

        with pytest.raises(FileNotFoundError):
            encryptor.load_key(key_file)

    def test_encryptor_without_key_raises_error(self) -> None:
        """Test that operations fail when no key is set."""
        encryptor = CredentialEncryptor()  # No key provided

        with pytest.raises(ValueError, match="encryption key"):
            encryptor.encrypt("password")

        with pytest.raises(ValueError, match="encryption key"):
            encryptor.decrypt("encrypted-data")

    def test_different_encryptions_of_same_password(self) -> None:
        """Test that encrypting the same password twice produces different ciphertext."""
        key = Fernet.generate_key()
        encryptor = CredentialEncryptor(key=key)

        password = "same-password"
        encrypted1 = encryptor.encrypt(password)
        encrypted2 = encryptor.encrypt(password)

        # Ciphertexts should be different (Fernet includes timestamp/nonce)
        assert encrypted1 != encrypted2

        # But both should decrypt to the same password
        assert encryptor.decrypt(encrypted1) == password
        assert encryptor.decrypt(encrypted2) == password

    def test_encrypt_multiple_passwords_with_same_key(self) -> None:
        """Test encrypting multiple passwords with the same key."""
        key = Fernet.generate_key()
        encryptor = CredentialEncryptor(key=key)

        passwords = {
            "password1": "secret1",
            "password2": "secret2",
            "password3": "secret3",
        }

        encrypted = {}
        for name, password in passwords.items():
            encrypted[name] = encryptor.encrypt(password)

        # All encrypted values should be different
        assert len(set(encrypted.values())) == len(passwords)

        # All should decrypt correctly
        for name, password in passwords.items():
            decrypted = encryptor.decrypt(encrypted[name])
            assert decrypted == password

    def test_key_file_permissions(self, tmp_path: Path) -> None:
        """Test that key files are created with restrictive permissions."""
        key_file = tmp_path / "encryption.key"
        encryptor = CredentialEncryptor()

        key = encryptor.generate_key()
        encryptor.save_key(key, key_file)

        # Check file permissions (should be 0o600 or similar - owner read/write only)
        import stat

        file_stat = key_file.stat()
        mode = file_stat.st_mode

        # Owner should have read/write
        assert mode & stat.S_IRUSR
        assert mode & stat.S_IWUSR

        # Others should not have any permissions (on Unix-like systems)
        # Note: This might not work on all systems (e.g., Windows)
        if hasattr(stat, "S_IRWXO"):
            assert not (mode & stat.S_IRWXO), "Other users should have no permissions"
