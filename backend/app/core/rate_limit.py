"""Shared rate limiter instance.

Uses Redis-backed storage when Redis is available so rate-limit counters
survive process restarts and work across multiple instances.
Falls back to in-memory storage (development / test environments).
"""

import logging

import redis as sync_redis
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

logger = logging.getLogger(__name__)


def client_ip_key(request: Request) -> str:
    """Rate-limit key: the real client IP, not the reverse proxy's.

    get_remote_address alone returns request.client.host, which behind a
    reverse proxy (Traefik) is the proxy's own IP for every request — so all
    users share one bucket (either a global DoS lever, or the limit is
    effectively disabled, depending on ordering). X-Forwarded-For is only
    trusted when the immediate peer is a configured trusted proxy, since
    otherwise any client could spoof the header to evade or frame others.
    """
    from app.config import settings

    peer = get_remote_address(request)
    trusted = settings.TRUSTED_PROXY_IPS

    if trusted == "*" or peer in {ip.strip() for ip in trusted.split(",")}:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

    return peer


def _create_limiter() -> Limiter:
    from app.config import settings

    try:
        client = sync_redis.from_url(settings.REDIS_URL, socket_connect_timeout=1)
        client.ping()
        client.close()
        logger.info("Rate limiter: Redis storage (%s)", settings.REDIS_URL)
        return Limiter(
            key_func=client_ip_key,
            default_limits=["100/minute"],
            storage_uri=settings.REDIS_URL,
        )
    except Exception:
        logger.warning("Rate limiter: Redis unavailable, using in-memory storage")
        return Limiter(key_func=client_ip_key, default_limits=["100/minute"])


limiter = _create_limiter()
