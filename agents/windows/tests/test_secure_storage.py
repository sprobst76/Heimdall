"""Tests for agent.secure_storage (DPAPI at-rest protection).

Regression tests for CRITICAL finding W2: device_token used to be written to
%PROGRAMDATA%\\Heimdall\\agent_config.json in plaintext. Real DPAPI
(win32crypt) only exists on Windows, so these tests fake it with a reversible
stand-in to verify the protect/unprotect contract cross-platform.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agent import secure_storage


class _FakeWin32Crypt:
    """Reversible stand-in for win32crypt.Crypt(Un)ProtectData."""

    def CryptProtectData(self, data, description, entropy, reserved, prompt, flags):
        return b"FAKE-DPAPI:" + entropy + b":" + data

    def CryptUnprotectData(self, blob, entropy, reserved, prompt, flags):
        prefix = b"FAKE-DPAPI:" + entropy + b":"
        assert blob.startswith(prefix), "entropy/blob mismatch"
        return ("Heimdall Agent Device Token", blob[len(prefix):])


@pytest.fixture()
def fake_dpapi(monkeypatch):
    monkeypatch.setattr(secure_storage, "_HAS_DPAPI", True)
    monkeypatch.setattr(secure_storage, "win32crypt", _FakeWin32Crypt())


class TestWithoutDPAPI:
    """Default state on non-Windows dev/test platforms."""

    def test_protect_passes_through_plaintext(self):
        assert secure_storage.protect("tok_abc123") == "tok_abc123"

    def test_protect_empty_string_is_noop(self):
        assert secure_storage.protect("") == ""

    def test_unprotect_unprefixed_value_passes_through(self):
        assert secure_storage.unprotect("tok_abc123") == "tok_abc123"

    def test_unprotect_empty_string_is_noop(self):
        assert secure_storage.unprotect("") == ""

    def test_restrict_file_acl_does_not_raise(self, tmp_path):
        secure_storage.restrict_file_acl(tmp_path / "agent_config.json")


class TestWithFakeDPAPI:
    def test_protect_produces_prefixed_ciphertext(self, fake_dpapi):
        protected = secure_storage.protect("tok_abc123")
        assert protected.startswith("dpapi1$")
        assert "tok_abc123" not in protected

    def test_protect_then_unprotect_roundtrip(self, fake_dpapi):
        protected = secure_storage.protect("tok_abc123")
        assert secure_storage.unprotect(protected) == "tok_abc123"

    def test_unprotect_legacy_plaintext_passes_through(self, fake_dpapi):
        """Tokens saved before this fix (no dpapi1$ prefix) must still load."""
        assert secure_storage.unprotect("legacy-plaintext-token") == "legacy-plaintext-token"
