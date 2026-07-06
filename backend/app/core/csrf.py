"""CSRF protection for cookie-authenticated requests (double-submit pattern).

Only applies when a request is actually being authenticated via the
access_token cookie (i.e. the web frontend) — checked from within
get_current_user itself, once we know the cookie (not a Bearer header) is
what's carrying the credential. Bearer-header clients (Flutter app, native
device agents) carry no ambient browser credential and aren't vulnerable to
CSRF, so they're never required to send a CSRF header. Public/unauthenticated
endpoints (login, register, refresh) never call get_current_user at all, so
they're unaffected regardless of stray cookies from an unrelated session.
"""

import hmac

from fastapi import HTTPException, Request, status

from app.core.cookies import CSRF_COOKIE

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CSRF_HEADER = "x-csrf-token"


def verify_csrf(request: Request) -> None:
    """Raise 403 if an unsafe, cookie-authenticated request lacks a valid CSRF token."""
    if request.method not in UNSAFE_METHODS:
        return

    header_token = request.headers.get(CSRF_HEADER, "")
    cookie_token = request.cookies.get(CSRF_COOKIE, "")
    if not cookie_token or not hmac.compare_digest(header_token, cookie_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing or invalid CSRF token",
        )
