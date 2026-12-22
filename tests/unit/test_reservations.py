from datetime import UTC, datetime

import pytest

from app.models import Reservation, ReservationStatus
from app.reservations import cancel, conflicts_with


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2030, 1, 15, hour, minute, tzinfo=UTC)


@pytest.mark.parametrize(
    ("start", "end"),
    [(at(9, 30), at(10, 30)), (at(10, 30), at(11, 30)), (at(10), at(11))],
    ids=["overlaps-start", "overlaps-end", "identical"],
)
def test_overlap_conflicts(start: datetime, end: datetime) -> None:
    assert conflicts_with(at(10), at(11), start, end)


@pytest.mark.parametrize(
    ("start", "end"),
    [(at(9), at(10)), (at(11), at(12)), (at(13), at(14))],
    ids=["ends-at-start", "starts-at-end", "separate"],
)
def test_adjacent_or_separate_does_not_conflict(start: datetime, end: datetime) -> None:
    assert not conflicts_with(at(10), at(11), start, end)


def test_cancel() -> None:
    reservation = Reservation(status=ReservationStatus.CONFIRMED)

    cancel(reservation)
    cancel(reservation)

    assert reservation.status == ReservationStatus.CANCELLED
