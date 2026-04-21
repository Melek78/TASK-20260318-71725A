"""
AES-256-GCM reversible encryption for sensitive fields (ID numbers, phone, etc.).
"""

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import settings


def _get_key() -> bytes:
    """Derive 32-byte key from hex-encoded AES_KEY setting."""
    return bytes.fromhex(settings.AES_KEY)


def encrypt_value(plaintext: str) -> str:
    """
    Encrypt a string value using AES-256-GCM.
    Returns base64-encoded string: nonce(12) + ciphertext + tag(16).
    """
    key = _get_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    # Combine nonce + ciphertext for storage
    combined = nonce + ciphertext
    return base64.b64encode(combined).decode("utf-8")


def decrypt_value(encrypted: str) -> str:
    """
    Decrypt a base64-encoded AES-256-GCM encrypted value.
    """
    key = _get_key()
    aesgcm = AESGCM(key)
    combined = base64.b64decode(encrypted.encode("utf-8"))
    nonce = combined[:12]
    ciphertext = combined[12:]
    plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext.decode("utf-8")
