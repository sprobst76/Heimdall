"""Integration tests for the analytics endpoints.

Endpoints under /api/v1/analytics/:
  GET /family/{family_id}/dashboard
  GET /children/{child_id}/dashboard
  GET /children/{child_id}/report

Regression tests for CRITICAL finding S1 (cross-family IDOR): a parent must
never be able to read another family's dashboard/report data by swapping the
family_id/child_id path parameter.
"""

import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


async def _create_child(client, parent, name: str = "Testkind", pin: str = "1234") -> str:
    resp = await client.post(
        f"/api/v1/families/{parent['family_id']}/children/",
        headers=parent["headers"],
        json={"name": name, "age": 10, "pin": pin},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


@pytest_asyncio.fixture()
async def second_parent(client: AsyncClient, db_session: AsyncSession):
    """A second, unrelated parent/family — mirrors conftest.registered_parent."""
    from app.core.security import decode_token
    from app.models.user import User
    from sqlalchemy import select

    suffix = uuid.uuid4().hex[:8]
    resp = await client.post("/api/v1/auth/register", json={
        "email": f"parent-{suffix}@test.de",
        "password": "testpassword123",
        "name": "Andere Eltern",
        "family_name": f"Andere Familie {suffix}",
    })
    assert resp.status_code == 200, resp.text
    tokens = resp.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    payload = decode_token(tokens["access_token"])
    user_id = uuid.UUID(payload["sub"])
    result = await db_session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()

    return {
        "headers": headers,
        "user_id": str(user.id),
        "family_id": str(user.family_id),
    }


class TestFamilyDashboardIDOR:
    async def test_own_family_dashboard_ok(self, client, registered_parent):
        resp = await client.get(
            f"/api/v1/analytics/family/{registered_parent['family_id']}/dashboard",
            headers=registered_parent["headers"],
        )
        assert resp.status_code == 200, resp.text

    async def test_other_family_dashboard_forbidden(
        self, client, registered_parent, second_parent
    ):
        resp = await client.get(
            f"/api/v1/analytics/family/{second_parent['family_id']}/dashboard",
            headers=registered_parent["headers"],
        )
        assert resp.status_code == 403


class TestChildDashboardIDOR:
    async def test_other_familys_child_dashboard_forbidden(
        self, client, registered_parent, second_parent
    ):
        other_child_id = await _create_child(client, second_parent)

        resp = await client.get(
            f"/api/v1/analytics/children/{other_child_id}/dashboard",
            headers=registered_parent["headers"],
        )
        assert resp.status_code == 403

    async def test_own_child_dashboard_ok(self, client, registered_parent):
        child_id = await _create_child(client, registered_parent)
        resp = await client.get(
            f"/api/v1/analytics/children/{child_id}/dashboard",
            headers=registered_parent["headers"],
        )
        assert resp.status_code == 200, resp.text

    async def test_unknown_child_dashboard_not_found(self, client, registered_parent):
        resp = await client.get(
            f"/api/v1/analytics/children/{uuid.uuid4()}/dashboard",
            headers=registered_parent["headers"],
        )
        assert resp.status_code == 404


class TestChildReportIDOR:
    async def test_other_familys_child_report_forbidden(
        self, client, registered_parent, second_parent
    ):
        other_child_id = await _create_child(client, second_parent)

        resp = await client.get(
            f"/api/v1/analytics/children/{other_child_id}/report",
            headers=registered_parent["headers"],
        )
        assert resp.status_code == 403

    async def test_own_child_report_ok(self, client, registered_parent):
        # get_child_analytics uses a Postgres-only date_trunc() query that
        # SQLite (the test DB) can't execute; mock it so this test exercises
        # only the router's family-scope check, not that unrelated service bug.
        from unittest.mock import AsyncMock, patch

        child_id = await _create_child(client, registered_parent)

        with patch(
            "app.routers.analytics.get_child_analytics",
            new=AsyncMock(return_value={
                "child_id": child_id,
                "child_name": "Testkind",
                "period": "week",
                "daily_summaries": [],
                "heatmap": [],
                "trends": [],
                "group_breakdown": [],
            }),
        ):
            resp = await client.get(
                f"/api/v1/analytics/children/{child_id}/report",
                headers=registered_parent["headers"],
            )
        assert resp.status_code == 200, resp.text
