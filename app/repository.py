from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Reservation, ReservationStatus, Room


def list_rooms(session: Session) -> Sequence[Room]:
    return session.scalars(select(Room).order_by(Room.id)).all()


def confirmed_reservations(session: Session, room_id: int) -> Sequence[Reservation]:
    statement = select(Reservation).where(
        Reservation.room_id == room_id,
        Reservation.status == ReservationStatus.CONFIRMED,
    )
    return session.scalars(statement).all()
