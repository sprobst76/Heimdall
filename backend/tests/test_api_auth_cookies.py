"""Integration tests for cookie-based auth (the web frontend's login path).

Regression tests for the localStorage -> httpOnly cookie migration: tokens
must be set as httpOnly cookies on login, a subsequent request must
authenticate via that cookie alone (no Authorization header), and unsafe
(state-changing) cookie-authenticated requests must carry a matching
X-CSRF-Token header (double-submit pattern) or be rejected.
"""

import pytest


def _set_cookie_headers(resp) -> list[str]:
    return resp.headers.get_list("set-cookie")


class TestLoginSetsCookies:
    async def test_login_sets_httponly_access_and_refresh_cookies(self, client):
        await client.post("/api/v1/auth/register", json={
            "email": "cookie-login@test.de",
            "password": "testpassword123",
            "name": "Cookie Tester",
            "family_name": "Cookie Familie",
        })
        client.cookies.clear()

        resp = await client.post("/api/v1/auth/login", json={
            "email": "cookie-login@test.de",
            "password": "testpassword123",
        })
        assert resp.status_code == 200

        set_cookie = _set_cookie_headers(resp)
        access_cookie = next(c for c in set_cookie if c.startswith("access_token="))
        refresh_cookie = next(c for c in set_cookie if c.startswith("refresh_token="))
        csrf_cookie = next(c for c in set_cookie if c.startswith("csrf_token="))

        assert "HttpOnly" in access_cookie
        assert "HttpOnly" in refresh_cookie
        assert "HttpOnly" not in csrf_cookie  # must be JS-readable for double-submit
        assert "SameSite=lax" in access_cookie.lower().replace("samesite", "SameSite")


class TestCookieAuthentication:
    async def test_get_me_succeeds_via_cookie_alone(self, client):
        register_resp = await client.post("/api/v1/auth/register", json={
            "email": "cookie-auth@test.de",
            "password": "testpassword123",
            "name": "Cookie Tester 2",
            "family_name": "Cookie Familie 2",
        })
        assert register_resp.status_code == 200

        # No Authorization header — the client's cookie jar carries the
        # access_token cookie set by register().
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 200
        assert resp.json()["email"] == "cookie-auth@test.de"

    async def test_get_me_fails_without_cookie_or_header(self, client):
        await client.post("/api/v1/auth/register", json={
            "email": "cookie-none@test.de",
            "password": "testpassword123",
            "name": "Cookie Tester 3",
            "family_name": "Cookie Familie 3",
        })
        client.cookies.clear()

        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401


class TestCsrfProtection:
    async def test_mutating_request_via_cookie_without_csrf_header_is_403(self, client):
        await client.post("/api/v1/auth/register", json={
            "email": "csrf-missing@test.de",
            "password": "testpassword123",
            "name": "Original Name",
            "family_name": "CSRF Familie",
        })

        resp = await client.put("/api/v1/auth/profile", json={"name": "Neuer Name"})
        assert resp.status_code == 403

    async def test_mutating_request_via_cookie_with_valid_csrf_header_succeeds(self, client):
        await client.post("/api/v1/auth/register", json={
            "email": "csrf-valid@test.de",
            "password": "testpassword123",
            "name": "Original Name",
            "family_name": "CSRF Familie 2",
        })
        csrf_token = client.cookies.get("csrf_token")
        assert csrf_token

        resp = await client.put(
            "/api/v1/auth/profile",
            json={"name": "Neuer Name"},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Neuer Name"

    async def test_bearer_header_auth_never_needs_csrf(self, client):
        """Bearer clients (Flutter, native agents) are exempt — no ambient cookie credential."""
        reg_resp = await client.post("/api/v1/auth/register", json={
            "email": "csrf-bearer@test.de",
            "password": "testpassword123",
            "name": "Original Name",
            "family_name": "CSRF Familie 3",
        })
        access_token = reg_resp.json()["access_token"]
        client.cookies.clear()  # force header-only auth

        resp = await client.put(
            "/api/v1/auth/profile",
            json={"name": "Neuer Name"},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        assert resp.status_code == 200


class TestRefreshAndLogoutViaCookie:
    async def test_refresh_without_body_uses_cookie(self, client):
        await client.post("/api/v1/auth/register", json={
            "email": "cookie-refresh@test.de",
            "password": "testpassword123",
            "name": "Cookie Tester 4",
            "family_name": "Cookie Familie 4",
        })

        resp = await client.post("/api/v1/auth/refresh", json={})
        assert resp.status_code == 200, resp.text
        assert "access_token" in resp.json()

    async def test_logout_clears_cookies(self, client):
        await client.post("/api/v1/auth/register", json={
            "email": "cookie-logout@test.de",
            "password": "testpassword123",
            "name": "Cookie Tester 5",
            "family_name": "Cookie Familie 5",
        })

        resp = await client.post("/api/v1/auth/logout", json={})
        assert resp.status_code == 204

        set_cookie = _set_cookie_headers(resp)
        access_cookie = next(c for c in set_cookie if c.startswith("access_token="))
        # Cleared cookies are re-set with an empty value and an expiry in the past.
        assert access_cookie.startswith("access_token=\"\";") or access_cookie.startswith("access_token=;")

        # And the cookie is actually gone for the next request.
        me_resp = await client.get("/api/v1/auth/me")
        assert me_resp.status_code == 401
