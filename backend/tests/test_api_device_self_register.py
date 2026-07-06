"""Integration tests for POST /children/{child_id}/devices/self-register.

Part of CRITICAL/HIGH finding A1: the Flutter child app had no way to obtain
a device_token at all (registration was parent-only), so the native
Android agent's backend sync path was permanently dead. This endpoint lets
a child's own session register its own device.
"""

import uuid

import pytest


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


class TestSelfRegister:
    async def test_child_can_self_register_a_device(self, client, registered_parent):
        child_id = await _create_child(client, registered_parent, name="SelfRegKind1")
        child_headers = await _child_headers(client, "SelfRegKind1", registered_parent["family_name"])

        resp = await client.post(
            f"/api/v1/children/{child_id}/devices/self-register",
            headers=child_headers,
            json={
                "name": "Mein Android-Geraet",
                "type": "android",
                "device_identifier": f"local-{uuid.uuid4().hex}",
            },
        )
        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert "device_token" in data and len(data["device_token"]) > 20
        assert data["device"]["child_id"] == child_id
        assert data["device"]["status"] == "active"

    async def test_parent_cannot_call_self_register(self, client, registered_parent):
        child_id = await _create_child(client, registered_parent, name="SelfRegKind2")

        resp = await client.post(
            f"/api/v1/children/{child_id}/devices/self-register",
            headers=registered_parent["headers"],
            json={
                "name": "Mein Android-Geraet",
                "type": "android",
                "device_identifier": f"local-{uuid.uuid4().hex}",
            },
        )
        assert resp.status_code == 403

    async def test_child_cannot_self_register_for_another_child(self, client, registered_parent):
        child_a = await _create_child(client, registered_parent, name="SelfRegKindA")
        child_b = await _create_child(client, registered_parent, name="SelfRegKindB")
        headers_a = await _child_headers(client, "SelfRegKindA", registered_parent["family_name"])

        resp = await client.post(
            f"/api/v1/children/{child_b}/devices/self-register",
            headers=headers_a,
            json={
                "name": "Foreign",
                "type": "android",
                "device_identifier": f"local-{uuid.uuid4().hex}",
            },
        )
        assert resp.status_code == 403

    async def test_retry_with_same_identifier_rotates_token_not_duplicates(
        self, client, registered_parent
    ):
        """Crash-retry scenario: same device_identifier -> same device row, new token."""
        child_id = await _create_child(client, registered_parent, name="SelfRegKind3")
        child_headers = await _child_headers(client, "SelfRegKind3", registered_parent["family_name"])
        identifier = f"local-{uuid.uuid4().hex}"

        first = await client.post(
            f"/api/v1/children/{child_id}/devices/self-register",
            headers=child_headers,
            json={"name": "Geraet", "type": "android", "device_identifier": identifier},
        )
        assert first.status_code == 201, first.text
        first_device_id = first.json()["device"]["id"]
        first_token = first.json()["device_token"]

        second = await client.post(
            f"/api/v1/children/{child_id}/devices/self-register",
            headers=child_headers,
            json={"name": "Geraet", "type": "android", "device_identifier": identifier},
        )
        assert second.status_code == 201, second.text
        assert second.json()["device"]["id"] == first_device_id
        assert second.json()["device_token"] != first_token

        devices = await client.get(
            f"/api/v1/children/{child_id}/devices/",
            headers=registered_parent["headers"],
        )
        assert len([d for d in devices.json() if d["device_identifier"] == identifier]) == 1

    async def test_device_identifier_conflict_with_another_child_is_409(
        self, client, registered_parent
    ):
        child_a = await _create_child(client, registered_parent, name="SelfRegKindC")
        child_b = await _create_child(client, registered_parent, name="SelfRegKindD")
        headers_a = await _child_headers(client, "SelfRegKindC", registered_parent["family_name"])
        headers_b = await _child_headers(client, "SelfRegKindD", registered_parent["family_name"])
        identifier = f"local-{uuid.uuid4().hex}"

        first = await client.post(
            f"/api/v1/children/{child_a}/devices/self-register",
            headers=headers_a,
            json={"name": "Geraet A", "type": "android", "device_identifier": identifier},
        )
        assert first.status_code == 201, first.text

        conflict = await client.post(
            f"/api/v1/children/{child_b}/devices/self-register",
            headers=headers_b,
            json={"name": "Geraet B", "type": "android", "device_identifier": identifier},
        )
        assert conflict.status_code == 409

    async def test_self_registered_device_visible_to_parent(self, client, registered_parent):
        child_id = await _create_child(client, registered_parent, name="SelfRegKind4")
        child_headers = await _child_headers(client, "SelfRegKind4", registered_parent["family_name"])

        await client.post(
            f"/api/v1/children/{child_id}/devices/self-register",
            headers=child_headers,
            json={
                "name": "Mein Android-Geraet",
                "type": "android",
                "device_identifier": f"local-{uuid.uuid4().hex}",
            },
        )

        resp = await client.get(
            f"/api/v1/children/{child_id}/devices/",
            headers=registered_parent["headers"],
        )
        assert resp.status_code == 200
        assert any(d["name"] == "Mein Android-Geraet" for d in resp.json())
