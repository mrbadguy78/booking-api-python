"""Business rules for creating and cancelling reservations."""

from datetime import datetime

from sqlalchemy.orm import Session

from app import repository
from app.models import Reservation, ReservationStatus, Room, User
from app.schemas import ReservationCreate


class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


def conflicts_with(
    existing_start: datetime, existing_end: datetime, start: datetime, end: datetime
) -> bool:
    """Intervals are half-open: a booking may start when another one ends."""
    starts_inside = existing_start <= start < existing_end
    ends_inside = existing_start < end <= existing_end
    return starts_inside or ends_inside


def create_reservation(session: Session, request: ReservationCreate) -> Reservation:
    if session.get(Room, request.room_id) is None:
        raise NotFoundError("Room not found")
    if session.get(User, request.user_id) is None:
        raise NotFoundError("User not found")

    for existing in repository.confirmed_reservations(session, request.room_id):
        if conflicts_with(existing.start_at, existing.end_at, request.start, request.end):
            raise ConflictError("Room is already booked for this time")

    reservation = Reservation(
        room_id=request.room_id,
        user_id=request.user_id,
        start_at=request.start,
        end_at=request.end,
        status=ReservationStatus.CONFIRMED,
    )
    session.add(reservation)
    session.commit()
    return reservation


def get_reservation(session: Session, reservation_id: int) -> Reservation:
    reservation = session.get(Reservation, reservation_id)
    if reservation is None:
        raise NotFoundError("Reservation not found")
    return reservation


def cancel(reservation: Reservation) -> None:
    reservation.status = ReservationStatus.CANCELLED


def cancel_reservation(session: Session, reservation_id: int) -> Reservation:
    reservation = get_reservation(session, reservation_id)
    cancel(reservation)
    session.commit()
    return reservation
