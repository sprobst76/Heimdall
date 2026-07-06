"""Tests for the /portal/ws handshake authentication.

Regression test for finding S8 (parent-portal half): the JWT access token
used to be sent as a plaintext WebSocket message after connecting. It must
now be presented via the access_token cookie (browser) or an Authorization
header, never a post-connect message.
"""

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app


class TestPortalWebSocketAuth:
    def test_missing_credential_is_rejected(self):
        with TestClient(app) as tc:
            with pytest.raises(WebSocketDisconnect):
                with tc.websocket_connect("/api/v1/portal/ws"):
                    pass
