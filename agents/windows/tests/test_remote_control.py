"""Tests for agent.remote_control.

Regression tests for CRITICAL finding W1: the remote control HTTP server used
to bind 0.0.0.0 with zero authentication, letting anyone on the LAN issue
/unblock and reverse every restriction on the child's device. Fixed by:
requiring a shared secret on every request (this file), binding loopback-only
(agent.remote_control.RemoteControlServer.run), and refusing to start outside
demo mode (agent.main.HeimdallAgent, tested below).
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from aiohttp.test_utils import TestClient, TestServer

from agent.remote_control import RemoteControlServer

SECRET = "test-secret-value"


class _FakeSession:
    executable = "notepad.exe"
    window_title = "Notepad"
    app_group_id = None
    pid = 123


class _FakeMonitor:
    current_session = None


class _FakeBlocker:
    blocked_groups = {"gaming"}


class _FakeTray:
    _status = "connected"
    _group_times = {}


class _FakeAgent:
    _demo_mode = True
    _online = True
    _monitor = _FakeMonitor()
    _blocker = _FakeBlocker()
    _tray = _FakeTray()
    _config = SimpleNamespace(app_group_map={})


@pytest.fixture()
async def client():
    server = RemoteControlServer(port=0, agent=_FakeAgent(), secret=SECRET)
    async with TestClient(TestServer(server._app)) as c:
        yield c


class TestAuth:
    async def test_missing_secret_is_401(self, client):
        resp = await client.get("/status")
        assert resp.status == 401

    async def test_wrong_secret_is_401(self, client):
        resp = await client.get(
            "/status", headers={"X-Remote-Control-Secret": "wrong"}
        )
        assert resp.status == 401

    async def test_correct_secret_is_200(self, client):
        resp = await client.get(
            "/status", headers={"X-Remote-Control-Secret": SECRET}
        )
        assert resp.status == 200

    async def test_auth_applies_to_post_routes_too(self, client):
        resp = await client.post("/unblock", json={"group_id": "gaming"})
        assert resp.status == 401


class TestDemoModeGate:
    """HeimdallAgent must refuse to start the control server outside demo mode."""

    def _build_agent(self, monkeypatch, *, demo_mode: bool, remote_control: bool):
        import agent.main as main_mod

        # Stub every subsystem HeimdallAgent constructs so this test never
        # touches real OS/tray/process APIs.
        for name in ("AppBlocker", "BlockingOverlay", "TrayIcon", "ProcessMonitor"):
            monkeypatch.setattr(main_mod, name, MagicMock())
        for name in ("RestClient", "OfflineCache", "WsClient"):
            monkeypatch.setattr(main_mod, name, MagicMock())

        config = MagicMock()
        return main_mod.HeimdallAgent(
            config, demo_mode=demo_mode, remote_control=remote_control,
        )

    def test_remote_control_disabled_outside_demo_mode(self, monkeypatch):
        agent = self._build_agent(monkeypatch, demo_mode=False, remote_control=True)
        assert agent._remote is None

    def test_remote_control_enabled_in_demo_mode(self, monkeypatch):
        agent = self._build_agent(monkeypatch, demo_mode=True, remote_control=True)
        assert agent._remote is not None

    def test_remote_control_not_started_without_flag(self, monkeypatch):
        agent = self._build_agent(monkeypatch, demo_mode=True, remote_control=False)
        assert agent._remote is None
