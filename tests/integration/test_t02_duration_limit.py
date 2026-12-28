from datetime import UTC, datetime

from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.models import Reservation, ReservationStatus

DAY = "2030-01-15"


def at(time: str) -> str:
    return f"{DAY}T{time}:00Z"


def post(client: TestClient, start: str, end: str, user_id: int = 1) -> Response:
    return client.post(
        "/reservations",
        json={"room_id": 1, "user_id": user_id, "start": start, "end": end},
    )


def test_booking_of_exactly_120_minutes_is_accepted(client: TestClient) -> None:
    assert post(client, at("10:00"), at("12:00")).status_code == 201


def test_booking_over_120_minutes_returns_422_with_message_and_no_write(
    client: TestClient,
) -> None:
    response = post(client, at("10:00"), at("12:01"))

    assert response.status_code == 422
    assert "120 minutes" in response.text
    assert client.get("/reservations/1").status_code == 404


def test_over_limit_booking_that_also_conflicts_returns_422_not_409(client: TestClient) -> None:
    assert post(client, at("10:00"), at("11:00")).status_code == 201

    response = post(client, at("09:00"), at("12:00"), user_id=2)

    assert response.status_code == 422
    assert client.get("/reservations/2").status_code == 404


def test_valid_duration_conflicting_booking_still_returns_409(client: TestClient) -> None:
    assert post(client, at("10:00"), at("11:00")).status_code == 201

    assert post(client, at("10:30"), at("11:30"), user_id=2).status_code == 409


def test_existing_long_reservation_remains_readable_and_cancellable(
    client: TestClient, engine: Engine
) -> None:
    with Session(engine) as session:
        session.add(
            Reservation(
                room_id=1,
                user_id=1,
                start_at=datetime(2030, 1, 15, 8, tzinfo=UTC),
                end_at=datetime(2030, 1, 15, 14, tzinfo=UTC),
                status=ReservationStatus.CONFIRMED,
            )
        )
        session.commit()

    assert client.get("/reservations/1").status_code == 200
    cancelled = client.post("/reservations/1/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
