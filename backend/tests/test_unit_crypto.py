"""Unit tests for app.core.crypto (AES-256-GCM at-rest encryption).

Regression tests for CRITICAL finding S2: totp_secret must never be stored
or transmitted as cleartext.
"""

import pytest

from app.core.crypto import decrypt_secret, encrypt_secret, is_encrypted


class TestRoundTrip:
    def test_encrypt_then_decrypt_returns_original(self):
        secret = "JBSWY3DPEHPK3PXP"
        token = encrypt_secret(secret)
        assert decrypt_secret(token) == secret

    def test_ciphertext_does_not_contain_plaintext(self):
        secret = "JBSWY3DPEHPK3PXP"
        token = encrypt_secret(secret)
        assert secret not in token

    def test_ciphertext_is_versioned(self):
        token = encrypt_secret("JBSWY3DPEHPK3PXP")
        assert token.startswith("v1$")
        assert is_encrypted(token)

    def test_two_encryptions_of_same_secret_differ(self):
        """Random nonce per call — same plaintext must not yield identical ciphertext."""
        secret = "JBSWY3DPEHPK3PXP"
        assert encrypt_secret(secret) != encrypt_secret(secret)


class TestTamperDetection:
    def test_modified_ciphertext_fails_to_decrypt(self):
        token = encrypt_secret("JBSWY3DPEHPK3PXP")
        version, payload = token.split("$", 1)
        tampered_payload = ("A" if payload[0] != "A" else "B") + payload[1:]
        with pytest.raises(Exception):
            decrypt_secret(f"{version}${tampered_payload}")

    def test_plaintext_value_rejected_as_unsupported_version(self):
        with pytest.raises(ValueError):
            decrypt_secret("JBSWY3DPEHPK3PXP")


class TestIsEncrypted:
    def test_plaintext_is_not_encrypted(self):
        assert is_encrypted("JBSWY3DPEHPK3PXP") is False

    def test_encrypted_token_is_encrypted(self):
        assert is_encrypted(encrypt_secret("JBSWY3DPEHPK3PXP")) is True
