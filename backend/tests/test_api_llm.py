"""Integration tests for POST /api/v1/llm/verify-proof.

Regression tests for CRITICAL finding S3 (self-approval): a child must not be
able to trigger AI verification of their own quest, and an auto-approval must
never be attributed to the child (or the requesting parent) as reviewer.
"""

from unittest.mock import AsyncMock, patch

import pytest


_TEMPLATE_BASE = {
    "name": "Zimmer aufräumen",
    "category": "haushalt",
    "reward_minutes": 30,
    "proof_type": "photo",
    "recurrence": "daily",
    "ai_verify": True,
}


async def _create_child(client, parent, name: str = "Testkind", pin: str = "1234") -> str:
    resp = await client.post(
        f"/api/v1/families/{parent['family_id']}/children/",
        headers=parent["headers"],
        json={"name": name, "age": 10, "pin": pin},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _child_headers(client, child_name: str, family_name: str, pin: str = "1234") -> dict:
    resp = await client.post(
        "/api/v1/auth/login-pin",
        json={"child_name": child_name, "family_name": family_name, "pin": pin},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _setup_pending_quest(client, parent, child_name: str = "Testkind") -> dict:
    """Create a template, assign+claim+submit-proof for a child. Returns instance + headers."""
    child_id = await _create_child(client, parent, name=child_name)
    child_headers = await _child_headers(client, child_name, parent["family_name"])

    tmpl_resp = await client.post(
        f"/api/v1/families/{parent['family_id']}/quests",
        headers=parent["headers"],
        json=_TEMPLATE_BASE,
    )
    assert tmpl_resp.status_code == 201, tmpl_resp.text
    template = tmpl_resp.json()

    assign_resp = await client.post(
        f"/api/v1/children/{child_id}/quests/assign",
        headers=parent["headers"],
        params={"template_id": template["id"]},
    )
    assert assign_resp.status_code == 201, assign_resp.text
    instance = assign_resp.json()

    claim_resp = await client.post(
        f"/api/v1/children/{child_id}/quests/{instance['id']}/claim",
        headers=child_headers,
    )
    assert claim_resp.status_code == 200, claim_resp.text

    proof_resp = await client.post(
        f"/api/v1/children/{child_id}/quests/{instance['id']}/proof",
        headers=child_headers,
        json={"proof_type": "photo", "proof_url": "fake-upload.jpg"},
    )
    assert proof_resp.status_code == 200, proof_resp.text

    return {
        "child_id": child_id,
        "child_headers": child_headers,
        "instance_id": instance["id"],
    }


class TestVerifyProofAccessControl:
    async def test_child_cannot_call_verify_proof(self, client, registered_parent):
        ctx = await _setup_pending_quest(client, registered_parent)

        resp = await client.post(
            "/api/v1/llm/verify-proof",
            headers=ctx["child_headers"],
            json={"quest_instance_id": ctx["instance_id"]},
        )
        assert resp.status_code == 403

    async def test_parent_can_call_verify_proof(self, client, registered_parent):
        ctx = await _setup_pending_quest(client, registered_parent)

        with patch(
            "app.routers.llm.verify_quest_proof",
            new=AsyncMock(return_value={
                "approved": True, "confidence": 95, "feedback": "Sieht gut aus",
            }),
        ):
            resp = await client.post(
                "/api/v1/llm/verify-proof",
                headers=registered_parent["headers"],
                json={"quest_instance_id": ctx["instance_id"]},
            )

        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["auto_approved"] is True

    async def test_auto_approve_does_not_record_child_or_parent_as_reviewer(
        self, client, registered_parent, db_session
    ):
        import uuid as _uuid

        from app.models.quest import QuestInstance

        ctx = await _setup_pending_quest(client, registered_parent)

        with patch(
            "app.routers.llm.verify_quest_proof",
            new=AsyncMock(return_value={
                "approved": True, "confidence": 95, "feedback": "Sieht gut aus",
            }),
        ):
            resp = await client.post(
                "/api/v1/llm/verify-proof",
                headers=registered_parent["headers"],
                json={"quest_instance_id": ctx["instance_id"]},
            )
        assert resp.status_code == 200, resp.text

        result = await db_session.execute(
            QuestInstance.__table__.select().where(
                QuestInstance.id == _uuid.UUID(ctx["instance_id"])
            )
        )
        row = result.mappings().one()
        assert row["reviewed_by"] is None
        assert row["status"] == "approved"
