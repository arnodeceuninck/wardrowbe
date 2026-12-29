from io import BytesIO
from uuid import uuid4

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import items as items_api
from app.models.item import ClothingItem, ItemStatus
from app.models.user import User

BULK_URL = "/api/v1/items/bulk/location"


async def _add_items(
    db_session: AsyncSession, user_id, *locations: str | None, **overrides
) -> list[ClothingItem]:
    items = [
        ClothingItem(
            user_id=user_id,
            type="shirt",
            image_path=f"test/{uuid4()}.jpg",
            status=ItemStatus.ready,
            storage_location=location,
            **overrides,
        )
        for location in locations
    ]
    db_session.add_all(items)
    await db_session.commit()
    return items


async def _locations(db_session: AsyncSession, items: list[ClothingItem]) -> list[str | None]:
    db_session.expire_all()
    rows = await db_session.execute(select(ClothingItem.id, ClothingItem.storage_location))
    by_id = dict(rows.tuples().all())
    return [by_id[item_id] for item_id in items]


async def _other_user(db_session: AsyncSession) -> User:
    user = User(
        external_id=f"other-{uuid4()}", email=f"{uuid4()}@example.com", display_name="Other"
    )
    db_session.add(user)
    await db_session.commit()
    return user


async def test_create_item_stores_the_location(client: AsyncClient, auth_headers):
    image = BytesIO()
    Image.effect_noise((80, 80), 90).convert("RGB").save(image, format="JPEG")

    response = await client.post(
        "/api/v1/items",
        files={"image": ("shirt.jpg", image.getvalue(), "image/jpeg")},
        data={"type": "shirt", "storage_location": "  Winter   box ", "skip_ai": "true"},
        headers=auth_headers,
    )

    assert response.status_code == 201
    assert response.json()["storage_location"] == "Winter box"


@pytest.mark.parametrize(
    ("sent", "stored"),
    [("Closet", "Closet"), ("  Box   1 ", "Box 1"), ("", None), ("   ", None), (None, None)],
)
async def test_update_sets_or_clears_the_location(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers, sent, stored
):
    (item,) = await _add_items(db_session, test_user.id, "Attic")

    response = await client.patch(
        f"/api/v1/items/{item.id}", json={"storage_location": sent}, headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["storage_location"] == stored


async def test_update_without_a_location_keeps_it_and_does_not_mark_tags_edited(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers
):
    (item,) = await _add_items(db_session, test_user.id, "Attic")
    url = f"/api/v1/items/{item.id}"

    renamed = await client.patch(url, json={"name": "Coat"}, headers=auth_headers)
    moved = await client.patch(url, json={"storage_location": "Hall"}, headers=auth_headers)

    assert renamed.json()["storage_location"] == "Attic"
    assert moved.json()["tagged_by"] is None


async def test_a_location_longer_than_the_column_is_refused(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers
):
    (item,) = await _add_items(db_session, test_user.id, None)

    response = await client.patch(
        f"/api/v1/items/{item.id}", json={"storage_location": "x" * 101}, headers=auth_headers
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"storage_location": "Box 1"}, ["Box 1"]),
        ({"has_storage_location": "false"}, [None]),
        ({"has_storage_location": "true"}, ["Box 1", "Box 10"]),
        ({"search": "box"}, ["Box 1", "Box 10"]),
    ],
)
async def test_list_filters_by_location(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers, params, expected
):
    await _add_items(db_session, test_user.id, "Box 1", "Box 10", None)

    response = await client.get("/api/v1/items", params=params, headers=auth_headers)

    assert response.status_code == 200
    found = [item["storage_location"] for item in response.json()["items"]]
    assert sorted(found, key=str) == expected


async def test_locations_are_counted_for_this_user_without_archived_items(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers
):
    await _add_items(db_session, test_user.id, "Closet", "Attic", "Closet", None)
    await _add_items(db_session, test_user.id, "Old box", is_archived=True)
    other = await _other_user(db_session)
    await _add_items(db_session, other.id, "Not mine")

    response = await client.get("/api/v1/items/locations", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == [
        {"storage_location": "Attic", "count": 1},
        {"storage_location": "Closet", "count": 2},
    ]


@pytest.mark.parametrize(("sent", "stored"), [(" Winter  box ", "Winter box"), (None, None)])
async def test_bulk_moves_only_the_chosen_items(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers, sent, stored
):
    ids = [item.id for item in await _add_items(db_session, test_user.id, "A", "B", "C")]

    response = await client.post(
        BULK_URL,
        json={"item_ids": [str(i) for i in ids[:2]], "storage_location": sent},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["updated"] == 2
    assert await _locations(db_session, ids) == [stored, stored, "C"]


async def test_bulk_does_not_touch_another_users_item(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers
):
    other = await _other_user(db_session)
    ids = [item.id for item in await _add_items(db_session, other.id, "Theirs")]

    response = await client.post(
        BULK_URL,
        json={"item_ids": [str(ids[0])], "storage_location": "Mine"},
        headers=auth_headers,
    )

    assert response.json()["updated"] == 0
    assert response.json()["failed"] == 1
    assert await _locations(db_session, ids) == ["Theirs"]


async def test_bulk_needs_the_location_to_be_named(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers
):
    (item,) = await _add_items(db_session, test_user.id, "Attic")

    response = await client.post(BULK_URL, json={"item_ids": [str(item.id)]}, headers=auth_headers)

    assert response.status_code == 422


async def test_bulk_walk_over_a_location_filter_reaches_every_item(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers, monkeypatch
):
    """Moving items takes them out of the filter being walked, which must not skip any."""
    monkeypatch.setattr(items_api.settings, "max_bulk_action_count", 2)
    ids = [item.id for item in await _add_items(db_session, test_user.id, *["Attic"] * 5, "Hall")]
    body = {
        "select_all": True,
        "filters": {"storage_location": "Attic"},
        "storage_location": "Closet",
    }

    updated, cursor, has_more = 0, None, True
    while has_more:
        response = await client.post(
            BULK_URL, json={**body, "after_id": cursor}, headers=auth_headers
        )
        assert response.status_code == 200
        result = response.json()
        updated += result["updated"]
        cursor, has_more = result["next_cursor"], result["has_more"]

    assert updated == 5
    assert await _locations(db_session, ids) == ["Closet"] * 5 + ["Hall"]


async def test_json_export_includes_the_location(
    client: AsyncClient, db_session: AsyncSession, test_user, auth_headers
):
    await _add_items(db_session, test_user.id, "Attic")

    response = await client.post(
        "/api/v1/items/export", json={"format": "json"}, headers=auth_headers
    )

    assert response.json()["items"][0]["storage_location"] == "Attic"
