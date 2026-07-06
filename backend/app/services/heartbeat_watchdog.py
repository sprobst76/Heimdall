"""Heartbeat watchdog — detects devices that stopped reporting in.

If a device's agent process is killed or the device loses connectivity, the
parent should be alerted rather than silently losing visibility. This is a
server-side liveness check independent of any client-side tamper flag (which
a rooted device could fake) — see the report's "kein serverseitiger
Heartbeat-Watchdog" finding.
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.user import User
from app.services.rule_push_service import notify_parent_event

logger = logging.getLogger(__name__)

# Devices heartbeat roughly every 60s (AgentConfig.heartbeat_interval); this
# leaves generous slack for transient network hiccups before alerting.
STALE_THRESHOLD = timedelta(minutes=10)

# In-memory de-dup so a device stuck offline doesn't re-alert every tick.
# Single-instance deployment (this project's actual scale) — not shared
# across replicas, which would need a DB/Redis-backed flag instead.
_alerted_device_ids: set[uuid.UUID] = set()


async def check_device_heartbeats(db: AsyncSession) -> int:
    """Alert parents for devices that have newly gone stale.

    Returns the number of alerts sent this call.
    """
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(Device).where(Device.status == "active", Device.last_seen.is_not(None))
    )
    devices = result.scalars().all()

    seen_ids = {d.id for d in devices}
    _alerted_device_ids.intersection_update(seen_ids)  # drop deleted/inactive devices

    alerts_sent = 0
    for device in devices:
        last_seen = device.last_seen
        if last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=timezone.utc)
        is_stale = now - last_seen > STALE_THRESHOLD

        if not is_stale:
            _alerted_device_ids.discard(device.id)
            continue

        if device.id in _alerted_device_ids:
            continue

        child_result = await db.execute(select(User).where(User.id == device.child_id))
        child = child_result.scalar_one_or_none()
        if child is not None:
            minutes_silent = int((now - last_seen).total_seconds() // 60)
            await notify_parent_event(
                child.family_id,
                "Gerät nicht erreichbar",
                f"{device.name or 'Unbekanntes Gerät'} meldet sich seit "
                f"{minutes_silent} Minuten nicht mehr.",
                "device",
                device.child_id,
            )
            alerts_sent += 1
        _alerted_device_ids.add(device.id)

    return alerts_sent
