"""DPAPI-based at-rest protection for secrets persisted to disk.

CRITICAL finding W2: ``device_token`` used to be written to
``%PROGRAMDATA%\\Heimdall\\agent_config.json`` in plaintext, world-readable by
any process on the machine — including the child the agent exists to
restrict. Machine-scope DPAPI (``CRYPTPROTECT_LOCAL_MACHINE``) is used
instead of user-scope because the agent may run as a Windows service (under
SYSTEM/LocalService), not as the interactive child session.

On non-Windows platforms (dev/test only — the real agent only ever runs on
Windows) DPAPI is unavailable; values pass through unprotected so local
development keeps working, and this is logged loudly so it's never mistaken
for the production posture.
"""

from __future__ import annotations

import base64
import logging
import sys

log = logging.getLogger(__name__)

try:
    import win32crypt  # type: ignore[import-untyped]

    _HAS_DPAPI = sys.platform == "win32"
except ImportError:
    win32crypt = None  # type: ignore[assignment]
    _HAS_DPAPI = False

_PREFIX = "dpapi1$"
_ENTROPY = b"heimdall-agent-device-token-v1"
_DESCRIPTION = "Heimdall Agent Device Token"
_CRYPTPROTECT_LOCAL_MACHINE = 0x4


def protect(plaintext: str) -> str:
    """Encrypt *plaintext* for on-disk storage. Idempotent no-op for falsy input."""
    if not plaintext:
        return plaintext

    if not _HAS_DPAPI:
        log.warning(
            "DPAPI unavailable on this platform — storing secret unprotected. "
            "This must never happen on a real (Windows) deployment."
        )
        return plaintext

    blob = win32crypt.CryptProtectData(
        plaintext.encode("utf-8"),
        _DESCRIPTION,
        _ENTROPY,
        None,
        None,
        _CRYPTPROTECT_LOCAL_MACHINE,
    )
    return _PREFIX + base64.b64encode(blob).decode("ascii")


def unprotect(value: str) -> str:
    """Decrypt a value previously produced by protect().

    Values without the DPAPI prefix are returned unchanged — this covers the
    dev/test fallback above and legacy plaintext tokens from before this fix
    (config.py re-encrypts on the next save()).
    """
    if not value or not value.startswith(_PREFIX):
        return value

    if not _HAS_DPAPI:
        raise RuntimeError(
            "Cannot decrypt a DPAPI-protected secret on a non-Windows platform."
        )

    raw = base64.b64decode(value[len(_PREFIX):])
    _description, decrypted = win32crypt.CryptUnprotectData(
        raw, _ENTROPY, None, None, _CRYPTPROTECT_LOCAL_MACHINE,
    )
    return decrypted.decode("utf-8")


def restrict_file_acl(path) -> None:
    """Best-effort: restrict *path* to Administrators + SYSTEM only.

    Defense in depth on top of DPAPI — failures are logged, never raised,
    since DPAPI encryption already protects the secret's confidentiality even
    if this ACL tightening doesn't apply on a given system.
    """
    if not _HAS_DPAPI:
        return

    try:
        import ntsecuritycon as con
        import win32security

        user, _, _ = win32security.LookupAccountName("", "Administrators")
        system, _, _ = win32security.LookupAccountName("", "SYSTEM")

        dacl = win32security.ACL()
        dacl.AddAccessAllowedAce(win32security.ACL_REVISION, con.FILE_ALL_ACCESS, user)
        dacl.AddAccessAllowedAce(win32security.ACL_REVISION, con.FILE_ALL_ACCESS, system)

        sd = win32security.GetFileSecurity(
            str(path), win32security.DACL_SECURITY_INFORMATION
        )
        sd.SetSecurityDescriptorDacl(1, dacl, 0)
        win32security.SetFileSecurity(
            str(path), win32security.DACL_SECURITY_INFORMATION, sd
        )
    except Exception:
        log.warning("Could not restrict ACL on %s — DPAPI still protects the secret.", path, exc_info=True)
