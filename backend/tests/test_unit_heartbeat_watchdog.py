"""Unit tests for app.services.heartbeat_watchdog.

Regression tests for the missing server-side liveness/tamper detection: a
device that stops heartbeating (agent killed, network cut) must trigger a
parent alert, exactly once per stale episode.
"""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import select

from app.models.device import Device
from app.models.user import User
from app.services import heartbeat_watchdog


@pytest.fixture(autouse=True)
def _reset_alerted_ids():
    """The module-level de-dup set must not leak state between tests."""
    heartbeat_watchdog._alerted_device_ids.clear()
    yield
    heartbeat_watchdog._alerted_device_ids.clear()


async def _create_family_child_device(db_session, *, last_seen, status="active"):
    from app.models.family import Family

    family = Family(name=f"Watchdog Familie {uuid.uuid4().hex[:6]}")
    db_session.add(family)
    await db_session.flush()

    child = User(family_id=family.id, name="Watchdog Kind", role="child")
    db_session.add(child)
    await db_session.flush()

    device = Device(
        child_id=child.id,
        name="Watchdog Geraet",
        type="android",
        device_identifier=f"wd-{uuid.uuid4().hex}",
        status=status,
        last_seen=last_seen,
    )
    db_session.add(device)
    await db_session.flush()
    return device


class TestCheckDeviceHeartbeats:
    async def test_fresh_device_is_not_alerted(self, db_session):
        await _create_family_child_device(
            db_session, last_seen=datetime.now(timezone.utc)
        )

        with patch.object(
            heartbeat_watchdog, "notify_parent_event", new=AsyncMock()
        ) as mock_notify:
            count = await heartbeat_watchdog.check_device_heartbeats(db_session)

        assert count == 0
        mock_notify.assert_not_called()

    async def test_stale_device_triggers_one_alert(self, db_session):
        stale_time = datetime.now(timezone.utc) - timedelta(minutes=15)
        await _create_family_child_device(db_session, last_seen=stale_time)

        with patch.object(
            heartbeat_watchdog, "notify_parent_event", new=AsyncMock()
        ) as mock_notify:
            count = await heartbeat_watchdog.check_device_heartbeats(db_session)

        assert count == 1
        mock_notify.assert_called_once()
        args = mock_notify.call_args.args
        assert args[3] == "device"  # category

    async def test_stale_device_is_not_re_alerted_on_next_check(self, db_session):
        stale_time = datetime.now(timezone.utc) - timedelta(minutes=15)
        await _create_family_child_device(db_session, last_seen=stale_time)

        with patch.object(
            heartbeat_watchdog, "notify_parent_event", new=AsyncMock()
        ) as mock_notify:
            await heartbeat_watchdog.check_device_heartbeats(db_session)
            count_second = await heartbeat_watchdog.check_device_heartbeats(db_session)

        assert count_second == 0
        mock_notify.assert_called_once()

    async def test_device_coming_back_online_resets_alert_state(self, db_session):
        stale_time = datetime.now(timezone.utc) - timedelta(minutes=15)
        device = await _create_family_child_device(db_session, last_seen=stale_time)

        with patch.object(heartbeat_watchdog, "notify_parent_event", new=AsyncMock()):
            await heartbeat_watchdog.check_device_heartbeats(db_session)

        assert device.id in heartbeat_watchdog._alerted_device_ids

        # Device sends a fresh heartbeat.
        device.last_seen = datetime.now(timezone.utc)
        await db_session.flush()

        with patch.object(
            heartbeat_watchdog, "notify_parent_event", new=AsyncMock()
        ) as mock_notify:
            count = await heartbeat_watchdog.check_device_heartbeats(db_session)

        assert count == 0
        assert device.id not in heartbeat_watchdog._alerted_device_ids

        # And if it goes stale again, it must alert again.
        device.last_seen = datetime.now(timezone.utc) - timedelta(minutes=20)
        await db_session.flush()

        with patch.object(
            heartbeat_watchdog, "notify_parent_event", new=AsyncMock()
        ) as mock_notify:
            count = await heartbeat_watchdog.check_device_heartbeats(db_session)

        assert count == 1
        mock_notify.assert_called_once()

    async def test_inactive_device_is_ignored(self, db_session):
        stale_time = datetime.now(timezone.utc) - timedelta(minutes=15)
        await _create_family_child_device(
            db_session, last_seen=stale_time, status="blocked"
        )

        with patch.object(
            heartbeat_watchdog, "notify_parent_event", new=AsyncMock()
        ) as mock_notify:
            count = await heartbeat_watchdog.check_device_heartbeats(db_session)

        assert count == 0
        mock_notify.assert_not_called()

    async def test_device_without_last_seen_is_ignored(self, db_session):
        await _create_family_child_device(db_session, last_seen=None)

        with patch.object(
            heartbeat_watchdog, "notify_parent_event", new=AsyncMock()
        ) as mock_notify:
            count = await heartbeat_watchdog.check_device_heartbeats(db_session)

        assert count == 0
        mock_notify.assert_not_called()
