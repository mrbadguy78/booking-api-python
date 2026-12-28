from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.schemas import ReservationCreate


def make(start: str, end: str) -> ReservationCreate:
    return ReservationCreate(room_id=1, user_id=1, start=start, end=end)


def test_duration_across_midnight_is_measured_in_elapsed_minutes() -> None:
    ok = make("2030-01-15T23:00:00Z", "2030-01-16T01:00:00Z")
    assert ok.end - ok.start == timedelta(minutes=120)
    with pytest.raises(ValidationError):
        make("2030-01-15T23:00:00Z", "2030-01-16T01:01:00Z")


def test_duration_with_different_timezone_offsets_uses_elapsed_time() -> None:
    ok = make("2030-01-15T10:00:00+02:00", "2030-01-15T08:00:00-02:00")
    assert ok.end - ok.start == timedelta(minutes=120)
    with pytest.raises(ValidationError):
        make("2030-01-15T10:00:00+02:00", "2030-01-15T08:01:00-02:00")


def test_zero_or_negative_duration_is_still_rejected() -> None:
    with pytest.raises(ValidationError):
        make("2030-01-15T10:00:00Z", "2030-01-15T10:00:00Z")
    with pytest.raises(ValidationError):
        make("2030-01-15T10:00:00Z", "2030-01-15T09:00:00Z")
