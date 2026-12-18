import asyncio

import pytest

from acceptance.conftest import (
    admin, alice, anon, bob, inactive_resource, resource,
    booking_payload, idem, slot,
)

pytestmark = pytest.mark.asyncio


async def test_equipment_list(admin, alice, resource):
    path = f"/resources/{resource['id']}/equipment"
    assert (await alice.get(path)).json() == []
    result = await admin.post(path, json={"kind": "board"})
    assert result.status_code == 201
    expected = {"resource_id": resource["id"], "kind": "board"}
    assert result.json() == expected
    assert (await alice.get(path)).json() == [expected]


async def test_duplicate_equipment(admin, resource):
    path = f"/resources/{resource['id']}/equipment"
    item = {"kind": "projector"}
    first = await admin.post(path, json=item)
    second = await admin.post(path, json=item)
    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "EQUIPMENT_EXISTS"
    assert (await admin.get(path)).json() == [first.json()]


async def test_inactive_room(admin, inactive_resource):
    path = f"/resources/{inactive_resource['id']}/equipment"
    response = await admin.post(path, json={"kind": "video"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "RESOURCE_INACTIVE"


async def test_only_admin_adds_equipment(alice, resource):
    path = f"/resources/{resource['id']}/equipment"
    response = await alice.post(path, json={"kind": "board"})
    assert response.status_code == 403
    assert (await alice.get(path)).json() == []


async def test_filter_by_equipment(admin, alice, resource):
    path = f"/resources/{resource['id']}/equipment"
    search = "/equipment/video/resources"
    before = (await alice.get(search)).json()["pagination"]["total"]
    await admin.post(path, json={"kind": "board"})
    assert (await alice.get(search)).json()["pagination"]["total"] == before
    await admin.post(path, json={"kind": "video"})
    result = await alice.get(search, params={"offset": before})
    assert result.json()["data"] == [resource]


async def test_other_user_cannot_read(alice, bob, booking_payload):
    created = await alice.post("/bookings", json=booking_payload, headers=idem())
    booking_id = created.json()["id"]
    assert (await bob.get(f"/bookings/{booking_id}")).status_code == 403
    listing = await bob.get("/bookings", params={"resource_id": booking_payload["resource_id"]})
    assert listing.json()["data"] == []


async def test_other_user_cannot_confirm(alice, bob, booking_payload):
    created = await alice.post("/bookings", json=booking_payload, headers=idem())
    path = f"/bookings/{created.json()['id']}"
    assert (await bob.post(path + "/confirm")).status_code == 403
    assert (await alice.get(path)).json()["status"] == "pending"


async def test_duration_bounds(alice, resource):
    for hour, minutes in [(9, 15), (10, 480)]:
        data = slot(resource["id"], hour=hour, minutes=minutes)
        response = await alice.post("/bookings", json=data, headers=idem())
        assert response.status_code == 201


async def test_upper_time_bound_excluded(alice, resource):
    data = slot(resource["id"])
    await alice.post("/bookings", json=data, headers=idem())
    params = {"resource_id": resource["id"], "to": data["starts_at"]}
    assert (await alice.get("/bookings", params=params)).json()["data"] == []
    params["to"] = data["ends_at"]
    assert (await alice.get("/bookings", params=params)).json()["pagination"]["total"] == 1


async def test_concurrent_retries(alice, booking_payload):
    key = idem()
    first, second = await asyncio.gather(
        alice.post("/bookings", json=booking_payload, headers=key),
        alice.post("/bookings", json=booking_payload, headers=key),
    )
    assert first.status_code == second.status_code == 201
    assert first.json() == second.json()
