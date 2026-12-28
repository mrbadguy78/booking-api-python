from fastapi.testclient import TestClient
from httpx2 import Response

DAY = "2030-01-15"


def at(time: str, offset: str = "Z") -> str:
    return f"{DAY}T{time}:00{offset}"


def post(client: TestClient, start: str, end: str, room_id: int = 1, user_id: int = 1) -> Response:
    return client.post(
        "/reservations",
        json={"room_id": room_id, "user_id": user_id, "start": start, "end": end},
    )


def test_rejected_overlap_stores_nothing(client: TestClient) -> None:
    assert post(client, at("10:00"), at("11:00")).status_code == 201

    enclosing = post(client, at("09:30"), at("11:30"), user_id=2)
    equal = post(client, at("10:00"), at("11:00"), user_id=2)

    assert enclosing.status_code == 409
    assert equal.status_code == 409
    assert client.get("/reservations/2").status_code == 404
    assert post(client, at("11:00"), at("12:00")).status_code == 201


def test_offsets_are_instants(client: TestClient) -> None:
    first = post(client, at("12:00", "+02:00"), at("13:00", "+02:00"))
    assert first.status_code == 201

    enclosing = post(client, at("04:30", "-05:00"), at("06:30", "-05:00"), user_id=2)

    assert enclosing.status_code == 409
    assert client.get("/reservations/2").status_code == 404
    adjacent = post(client, at("06:00", "-05:00"), at("07:00", "-05:00"))
    assert adjacent.status_code == 201
