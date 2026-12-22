"""Deterministic synthetic data. Safe to run more than once."""

from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import get_engine
from app.models import Room, User

ROOMS: list[dict[str, Any]] = [
    {"id": 1, "name": "Focus Room", "capacity": 4},
    {"id": 2, "name": "Board Room", "capacity": 12},
]
USERS: list[dict[str, Any]] = [
    {"id": 1, "name": "Sample User One"},
    {"id": 2, "name": "Sample User Two"},
]


def seed(session: Session) -> None:
    for roomData in ROOMS:
        session.execute(insert(Room).values(roomData).on_conflict_do_nothing())
    for u in USERS:
        session.execute(insert(User).values(u).on_conflict_do_nothing())
    session.commit()


if __name__ == "__main__":
    with Session(get_engine()) as session:
        seed(session)
    print("Seed data is in place")
