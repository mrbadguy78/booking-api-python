from datetime import datetime, timedelta, timezone

import pytest

from app.reservations import conflicts_with


def t(hour: int, minute: int = 0) -> datetime:
    return datetime(2030, 1, 15, hour, minute, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (t(9), t(12), True),
        (t(10), t(11), True),
        (t(10, 15), t(10, 45), True),
        (t(9, 30), t(10, 30), True),
        (t(10, 30), t(11, 30), True),
        (t(10), t(12), True),
        (t(9), t(11), True),
        (t(9), t(10), False),
        (t(11), t(12), False),
        (t(7), t(8), False),
        (t(13), t(14), False),
    ],
)
def test_overlap_matrix(start: datetime, end: datetime, expected: bool) -> None:
    assert conflicts_with(t(10), t(11), start, end) is expected
    assert conflicts_with(start, end, t(10), t(11)) is expected


def test_offsets_compare_as_instants() -> None:
    plus2 = timezone(timedelta(hours=2))
    start = datetime(2030, 1, 15, 11, 0, tzinfo=plus2)
    end = datetime(2030, 1, 15, 14, 0, tzinfo=plus2)
    assert conflicts_with(t(10), t(11), start, end)
