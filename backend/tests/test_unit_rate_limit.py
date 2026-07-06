"""Unit tests for app.core.rate_limit.client_ip_key.

Regression tests for finding S5: rate limiting used get_remote_address alone,
which behind Traefik always returns the proxy's IP — every user shares one
bucket. client_ip_key must only trust X-Forwarded-For when the immediate
peer is a configured trusted proxy, otherwise any client could spoof it to
evade their own rate limit or frame another IP.
"""

from unittest.mock import MagicMock

import pytest

from app.core.rate_limit import client_ip_key


def _make_request(peer_ip: str, forwarded_for: str | None = None) -> MagicMock:
    request = MagicMock()
    request.client.host = peer_ip
    request.headers = {"x-forwarded-for": forwarded_for} if forwarded_for else {}
    return request


class TestUntrustedPeer:
    def test_untrusted_peer_ignores_forwarded_for(self, monkeypatch):
        from app.config import settings

        monkeypatch.setattr(settings, "TRUSTED_PROXY_IPS", "10.0.0.5")
        request = _make_request("203.0.113.9", forwarded_for="1.2.3.4")

        assert client_ip_key(request) == "203.0.113.9"

    def test_no_forwarded_for_header_uses_peer(self, monkeypatch):
        from app.config import settings

        monkeypatch.setattr(settings, "TRUSTED_PROXY_IPS", "*")
        request = _make_request("203.0.113.9")

        assert client_ip_key(request) == "203.0.113.9"


class TestTrustedPeer:
    def test_trusted_peer_uses_forwarded_for(self, monkeypatch):
        from app.config import settings

        monkeypatch.setattr(settings, "TRUSTED_PROXY_IPS", "10.0.0.5")
        request = _make_request("10.0.0.5", forwarded_for="1.2.3.4")

        assert client_ip_key(request) == "1.2.3.4"

    def test_trusted_peer_takes_leftmost_of_forwarded_chain(self, monkeypatch):
        from app.config import settings

        monkeypatch.setattr(settings, "TRUSTED_PROXY_IPS", "10.0.0.5")
        request = _make_request("10.0.0.5", forwarded_for="1.2.3.4, 10.0.0.5")

        assert client_ip_key(request) == "1.2.3.4"

    def test_wildcard_trusts_any_peer(self, monkeypatch):
        from app.config import settings

        monkeypatch.setattr(settings, "TRUSTED_PROXY_IPS", "*")
        request = _make_request("anything", forwarded_for="1.2.3.4")

        assert client_ip_key(request) == "1.2.3.4"

    def test_trusted_list_supports_multiple_ips(self, monkeypatch):
        from app.config import settings

        monkeypatch.setattr(settings, "TRUSTED_PROXY_IPS", "10.0.0.5, 10.0.0.6")
        request = _make_request("10.0.0.6", forwarded_for="1.2.3.4")

        assert client_ip_key(request) == "1.2.3.4"
