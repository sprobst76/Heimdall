"""Tests for the /agent/ws handshake authentication.

Regression tests for finding S8: the device token used to be sent as a
plaintext WebSocket message after connecting (risking exposure via WS
message logs/intermediary proxies). Now it must be presented as an
X-Device-Token handshake header, checked before the connection is accepted.

Note: a "valid token succeeds" round-trip isn't covered here — Starlette's
sync TestClient drives the WebSocket in a separate thread/event loop, which
doesn't reliably share this suite's per-test async db_session (cross-loop
asyncpg/aiosqlite usage). The two rejection paths below don't depend on a
previously-created row being visible across that boundary, so they're safe.
"""

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app


class TestAgentWebSocketAuth:
    async def test_missing_header_is_rejected(self, client):
        # `client` isn't used directly, but its fixture wires up the test DB
        # override on the shared `app` for the duration of this test.
        with TestClient(app) as tc:
            with pytest.raises(WebSocketDisconnect):
                with tc.websocket_connect("/api/v1/agent/ws"):
                    pass

    async def test_invalid_token_header_is_rejected(self, client):
        with TestClient(app) as tc:
            with tc.websocket_connect(
                "/api/v1/agent/ws", headers={"X-Device-Token": "not-a-real-token"}
            ) as ws:
                data = ws.receive_json()
                assert "error" in data
                with pytest.raises(WebSocketDisconnect):
                    ws.receive_json()
