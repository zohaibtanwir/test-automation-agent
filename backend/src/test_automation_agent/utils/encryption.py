"""Token encryption utilities using AES-256-GCM."""

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from test_automation_agent.config import settings


def get_encryption_key() -> bytes:
    """Get or generate the encryption key."""
    key = settings.token_encryption_key
    if not key:
        raise ValueError(
            "TOKEN_ENCRYPTION_KEY environment variable is required. "
            "Generate a 32-byte key with: python -c \"import secrets; print(secrets.token_hex(32))\""
        )
    # Convert hex string to bytes
    return bytes.fromhex(key)


def encrypt_token(token: str) -> bytes:
    """
    Encrypt a GitHub token using AES-256-GCM.

    Args:
        token: The plaintext GitHub token

    Returns:
        Encrypted token as bytes (nonce + ciphertext)
    """
    key = get_encryption_key()
    aesgcm = AESGCM(key)

    # Generate a random 12-byte nonce
    nonce = os.urandom(12)

    # Encrypt the token
    ciphertext = aesgcm.encrypt(nonce, token.encode("utf-8"), None)

    # Return nonce + ciphertext
    return nonce + ciphertext


def decrypt_token(encrypted_data: bytes) -> str:
    """
    Decrypt an encrypted GitHub token.

    Args:
        encrypted_data: The encrypted token (nonce + ciphertext)

    Returns:
        The plaintext GitHub token
    """
    key = get_encryption_key()
    aesgcm = AESGCM(key)

    # Extract nonce (first 12 bytes) and ciphertext
    nonce = encrypted_data[:12]
    ciphertext = encrypted_data[12:]

    # Decrypt
    plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext.decode("utf-8")


def generate_encryption_key() -> str:
    """Generate a new 32-byte encryption key as hex string."""
    import secrets
    return secrets.token_hex(32)
