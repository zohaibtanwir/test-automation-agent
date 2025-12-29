"""Tests for encryption utilities."""

import os
import pytest
from unittest.mock import patch


class TestEncryption:
    """Test encryption and decryption functions."""

    @pytest.fixture(autouse=True)
    def setup_encryption_key(self):
        """Set up encryption key for each test."""
        import secrets
        test_key = secrets.token_hex(32)

        # Patch at the config level
        with patch.dict(os.environ, {"TOKEN_ENCRYPTION_KEY": test_key}):
            # Re-import to get fresh settings
            from test_automation_agent import config
            original_key = config.settings.token_encryption_key
            config.settings.token_encryption_key = test_key
            yield test_key
            config.settings.token_encryption_key = original_key

    def test_encrypt_decrypt_roundtrip(self) -> None:
        """Test that encryption and decryption work correctly."""
        from test_automation_agent.utils.encryption import decrypt_token, encrypt_token

        original_token = "ghp_1234567890abcdefghijklmnopqrstuvwxyz"
        encrypted = encrypt_token(original_token)
        decrypted = decrypt_token(encrypted)
        assert decrypted == original_token

    def test_encrypt_produces_different_output(self) -> None:
        """Test that encrypting the same token twice produces different output."""
        from test_automation_agent.utils.encryption import encrypt_token

        token = "ghp_test_token_12345"
        encrypted1 = encrypt_token(token)
        encrypted2 = encrypt_token(token)
        # Different nonces should produce different ciphertext
        assert encrypted1 != encrypted2

    def test_encrypted_data_format(self) -> None:
        """Test that encrypted data has expected format."""
        from test_automation_agent.utils.encryption import encrypt_token

        token = "ghp_test"
        encrypted = encrypt_token(token)
        # Should have at least 12 bytes for nonce + some ciphertext + 16 bytes tag
        assert len(encrypted) >= 12 + len(token) + 16

    def test_decrypt_invalid_data(self) -> None:
        """Test that decrypting invalid data raises an error."""
        from test_automation_agent.utils.encryption import decrypt_token

        with pytest.raises(Exception):
            decrypt_token(b"invalid_encrypted_data")

    def test_generate_encryption_key(self) -> None:
        """Test encryption key generation."""
        from test_automation_agent.utils.encryption import generate_encryption_key

        key = generate_encryption_key()
        # Should be 64 hex characters (32 bytes)
        assert len(key) == 64
        # Should be valid hex
        bytes.fromhex(key)

    def test_decrypt_tampered_data(self) -> None:
        """Test that tampered encrypted data is detected."""
        from test_automation_agent.utils.encryption import encrypt_token, decrypt_token

        token = "ghp_secret_token"
        encrypted = encrypt_token(token)
        # Tamper with the ciphertext
        tampered = encrypted[:-1] + bytes([encrypted[-1] ^ 0xFF])
        with pytest.raises(Exception):
            decrypt_token(tampered)
