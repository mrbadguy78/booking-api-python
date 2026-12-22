from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

DAY = "2030-01-15"


def at(time: str, offset: str = "Z") -> str:
    return f"{DAY}T{time}:00{offset}"


def book(client: TestClient, start: str, end: str, room_id: int = 1, user_id: int = 1) -> Response:
    return client.post(
        "/reservations",
        json={"room_id": room_id, "user_id": user_id, "start": at(start), "end": at(end)},
    )


def is_available(client: TestClient, start: str, end: str, room_id: int = 1) -> bool:
    response = client.get(
        f"/rooms/{room_id}/availability", params={"start": at(start), "end": at(end)}
    )
    assert response.status_code == 200
    available = response.json()["available"]
    assert isinstance(available, bool)
    return available


def test_rooms_are_listed_with_capacities(client: TestClient) -> None:
    response = client.get("/rooms")

    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "name": "Focus Room", "capacity": 4},
        {"id": 2, "name": "Board Room", "capacity": 12},
    ]


def test_create_and_read_reservation(client: TestClient) -> None:
    created = book(client, "10:00", "11:00")

    assert created.status_code == 201
    assert created.json() == {
        "id": 1,
        "room_id": 1,
        "user_id": 1,
        "start": at("10:00"),
        "end": at("11:00"),
        "status": "confirmed",
    }
    stored = client.get("/reservations/1")
    assert stored.status_code == 200
    assert stored.json() == created.json()


@pytest.mark.parametrize(("start", "end"), [("09:30", "10:30"), ("10:30", "11:30")])
def test_partial_overlap_is_rejected(client: TestClient, start: str, end: str) -> None:
    book(client, "10:00", "11:00")

    response = book(client, start, end, user_id=2)

    assert response.status_code == 409
    assert client.get("/reservations/2").status_code == 404


@pytest.mark.parametrize(("start", "end"), [("09:00", "10:00"), ("11:00", "12:00")])
def test_adjacent_reservation_is_accepted(client: TestClient, start: str, end: str) -> None:
    book(client, "10:00", "11:00")

    assert is_available(client, start, end)
    assert book(client, start, end).status_code == 201


def test_other_room_does_not_block(client: TestClient) -> None:
    book(client, "10:00", "11:00")

    assert is_available(client, "10:00", "11:00", room_id=2)
    assert book(client, "10:00", "11:00", room_id=2).status_code == 201


def test_cancellation_keeps_record_and_releases_slot(client: TestClient) -> None:
    book(client, "10:00", "11:00")
    assert not is_available(client, "10:30", "11:30")

    first = client.post("/reservations/1/cancel")
    second = client.post("/reservations/1/cancel")

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert client.get("/reservations/1").json()["status"] == "cancelled"
    assert is_available(client, "10:00", "11:00")
    assert book(client, "10:00", "11:00").status_code == 201


def test_offsets_are_compared_as_instants(client: TestClient) -> None:
    created = client.post(
        "/reservations",
        json={
            "room_id": 1,
            "user_id": 1,
            "start": at("12:00", "+02:00"),
            "end": at("13:00", "+02:00"),
        },
    )

    assert created.json()["start"] == at("10:00")
    assert book(client, "10:30", "11:30").status_code == 409
    response = client.get(
        "/rooms/1/availability",
        params={"start": at("05:00", "-05:00"), "end": at("06:00", "-05:00")},
    )
    assert response.json() == {"available": False}


@pytest.mark.parametrize(
    "body",
    [
        {"room_id": 1, "user_id": 1, "start": at("11:00"), "end": at("11:00")},
        {"room_id": 1, "user_id": 1, "start": at("11:00"), "end": at("10:00")},
        {"room_id": 1, "user_id": 1, "start": at("10:00", ""), "end": at("11:00")},
        {"room_id": 1, "user_id": 1, "start": at("10:00")},
    ],
    ids=["zero-length", "negative", "naive", "missing-end"],
)
def test_invalid_reservation_is_rejected(client: TestClient, body: dict[str, Any]) -> None:
    assert client.post("/reservations", json=body).status_code == 422
    assert client.get("/reservations/1").status_code == 404


@pytest.mark.parametrize(
    "params",
    [
        {"start": at("11:00"), "end": at("11:00")},
        {"start": at("11:00"), "end": at("10:00")},
        {"start": at("10:00", ""), "end": at("11:00")},
        {"start": at("10:00")},
    ],
    ids=["zero-length", "negative", "naive", "missing-end"],
)
def test_invalid_availability_query_is_rejected(client: TestClient, params: dict[str, str]) -> None:
    assert client.get("/rooms/1/availability", params=params).status_code == 422


@pytest.mark.parametrize(("room_id", "user_id"), [(99, 1), (1, 99)])
def test_unknown_room_or_user(client: TestClient, room_id: int, user_id: int) -> None:
    response = book(client, "10:00", "11:00", room_id=room_id, user_id=user_id)

    assert response.status_code == 404


def test_unknown_resources(client: TestClient) -> None:
    params = {"start": at("10:00"), "end": at("11:00")}

    assert client.get("/reservations/99").status_code == 404
    assert client.post("/reservations/99/cancel").status_code == 404
    assert client.get("/rooms/99/availability", params=params).status_code == 404
