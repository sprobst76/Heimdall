"""Tests for agent.communication.WsClient.connect().

Regression test for finding S8: the device token used to be sent as a
plaintext message right after the WebSocket opened. It must now be sent as
an X-Device-Token handshake header instead.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import pytest

from agent.communication import WsClient
from agent.config import AgentConfig


def _make_config() -> AgentConfig:
    return AgentConfig(
        server_url="http://testserver",
        device_token="test-device-token",
    )


@pytest.mark.asyncio
async def test_connect_sends_token_as_header_not_message() -> None:
    fake_ws = AsyncMock()
    fake_ws.recv.return_value = json.dumps({"type": "auth_ok", "device_id": "dev-1"})

    with patch("agent.communication.websockets.connect", AsyncMock(return_value=fake_ws)) as mock_connect:
        client = WsClient(_make_config(), on_message=AsyncMock())
        await client.connect()

    _args, kwargs = mock_connect.call_args
    assert kwargs["additional_headers"] == {"X-Device-Token": "test-device-token"}
    fake_ws.send.assert_not_called()
