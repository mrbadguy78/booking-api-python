"""HTTP layer: request handling and error mapping."""

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import repository, reservations
from app.db import get_session
from app.models import Reservation, ReservationStatus, Room
from app.schemas import (
    MAX_ID,
    Availability,
    Instant,
    ReservationCreate,
    ReservationRead,
    RoomRead,
)

app = FastAPI(title="Booking API")

SessionDep = Annotated[Session, Depends(get_session)]
PathId = Annotated[int, Path(ge=1, le=MAX_ID)]


@app.exception_handler(reservations.NotFoundError)
def handle_not_found(request: Request, error: reservations.NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(reservations.ConflictError)
def handle_conflict(request: Request, error: reservations.ConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.get("/rooms")
def get_rooms(session: SessionDep) -> list[RoomRead]:
    roomList = repository.list_rooms(session)
    return [RoomRead(id=r.id, name=r.name, capacity=r.capacity) for r in roomList]


@app.post("/reservations", status_code=201)
def create_reservation(request: ReservationCreate, session: SessionDep) -> ReservationRead:
    return ReservationRead.from_model(reservations.create_reservation(session, request))


@app.get("/reservations/{reservation_id}")
def get_reservation(reservation_id: PathId, session: SessionDep) -> ReservationRead:
    return ReservationRead.from_model(reservations.get_reservation(session, reservation_id))


@app.post("/reservations/{reservation_id}/cancel")
def cancel_reservation(reservation_id: PathId, session: SessionDep) -> ReservationRead:
    return ReservationRead.from_model(reservations.cancel_reservation(session, reservation_id))


@app.get("/rooms/{room_id}/availability")
def get_availability(
    room_id: PathId,
    start: Annotated[Instant, Query()],
    end: Annotated[Instant, Query()],
    session: SessionDep,
) -> Availability:
    if end <= start:
        raise HTTPException(status_code=422, detail="end must be after start")
    if session.get(Room, room_id) is None:
        raise HTTPException(status_code=404, detail="Room not found")

    overlapping = session.scalars(
        select(Reservation.id)
        .where(
            Reservation.room_id == room_id,
            Reservation.status == ReservationStatus.CONFIRMED,
            Reservation.start_at < end,
            Reservation.end_at > start,
        )
        .limit(1)
    ).first()
    return Availability(available=overlapping is None)
