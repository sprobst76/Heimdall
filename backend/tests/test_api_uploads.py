"""Integration tests for /api/v1/uploads.

Regression tests for finding S7: get_uploaded_file only checked that the
caller was authenticated, not that the file belonged to their family — any
authenticated user could read any other family's uploaded proof photos by
guessing/enumerating the UUID filename.
"""

import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

_FAKE_JPEG = b"\xff\xd8\xff\xe0" + b"0" * 32


@pytest_asyncio.fixture()
async def second_parent(client: AsyncClient, db_session: AsyncSession):
    """A second, unrelated parent/family."""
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

    return {"headers": headers, "family_id": str(user.family_id)}


async def _upload(client, parent) -> dict:
    resp = await client.post(
        "/api/v1/uploads/proof",
        headers=parent["headers"],
        files={"file": ("proof.jpg", _FAKE_JPEG, "image/jpeg")},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestUploadAndRetrieve:
    async def test_owner_can_retrieve_own_upload(self, client, registered_parent):
        uploaded = await _upload(client, registered_parent)

        resp = await client.get(
            uploaded["url"], headers=registered_parent["headers"]
        )
        assert resp.status_code == 200

    async def test_other_family_cannot_retrieve_upload(
        self, client, registered_parent, second_parent
    ):
        uploaded = await _upload(client, registered_parent)

        resp = await client.get(uploaded["url"], headers=second_parent["headers"])
        assert resp.status_code == 403

    async def test_unknown_filename_is_403_not_404(self, client, registered_parent):
        """No family prefix at all -> rejected before a filesystem lookup happens."""
        resp = await client.get(
            "/api/v1/uploads/files/not-a-real-file.jpg",
            headers=registered_parent["headers"],
        )
        assert resp.status_code == 403

    async def test_path_traversal_rejected(self, client, registered_parent):
        resp = await client.get(
            "/api/v1/uploads/files/..%2F..%2Fetc%2Fpasswd",
            headers=registered_parent["headers"],
        )
        assert resp.status_code in (400, 404)
