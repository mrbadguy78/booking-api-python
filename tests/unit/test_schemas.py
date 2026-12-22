from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from app.schemas import ReservationCreate

VALID: dict[str, Any] = {
    "room_id": 1,
    "user_id": 1,
    "start": "2030-01-15T12:00:00+02:00",
    "end": "2030-01-15T11:00:00Z",
}


def test_timestamps_are_converted_to_utc() -> None:
    request = ReservationCreate.model_validate(VALID)

    assert request.start == datetime(2030, 1, 15, 10, tzinfo=UTC)
    assert request.start.tzinfo == UTC


@pytest.mark.parametrize(
    "change",
    [
        {"start": "2030-01-15T10:00:00"},
        {"start": "2030-01-15"},
        {"start": "not-a-time"},
        {"start": 1_900_000_000},
        {"start": "1900000000"},
        {"start": "0001-01-01T00:00:00+14:00"},
        {"end": "2030-01-15T10:00:00Z"},
        {"end": "2030-01-15T09:00:00Z"},
        {"room_id": 0},
        {"room_id": "1"},
        {"user_id": 2**31},
    ],
    ids=[
        "naive",
        "date-only",
        "text",
        "unix-number",
        "unix-text",
        "out-of-range",
        "zero-length",
        "negative",
        "zero-id",
        "text-id",
        "large-id",
    ],
)
def test_invalid_input_is_rejected(change: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        ReservationCreate.model_validate(VALID | change)
