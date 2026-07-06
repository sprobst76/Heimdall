"""AES-256-GCM encryption for secrets that must never be stored in cleartext
at rest (e.g. the per-child TOTP secret).

Ciphertext is stored as ``"v1$" + base64(nonce || ciphertext_with_tag)``. The
version prefix lets a future key/scheme rotation be detected on read without
guessing.
"""

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import settings

_VERSION = "v1"
_NONCE_LEN = 12


def _get_key() -> bytes:
    key = base64.b64decode(settings.TOTP_ENCRYPTION_KEY)
    if len(key) != 32:
        raise ValueError("TOTP_ENCRYPTION_KEY must decode to exactly 32 bytes (AES-256)")
    return key


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a secret for at-rest storage."""
    aesgcm = AESGCM(_get_key())
    nonce = os.urandom(_NONCE_LEN)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    payload = base64.b64encode(nonce + ciphertext).decode("ascii")
    return f"{_VERSION}${payload}"


def decrypt_secret(token: str) -> str:
    """Decrypt a secret previously produced by encrypt_secret()."""
    version, sep, payload = token.partition("$")
    if not sep or version != _VERSION:
        raise ValueError(f"Unsupported or missing encryption version tag: {version!r}")

    raw = base64.b64decode(payload)
    nonce, ciphertext = raw[:_NONCE_LEN], raw[_NONCE_LEN:]
    aesgcm = AESGCM(_get_key())
    return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")


def is_encrypted(value: str) -> bool:
    """Whether *value* already looks like an encrypt_secret() payload."""
    return value.startswith(f"{_VERSION}$")
