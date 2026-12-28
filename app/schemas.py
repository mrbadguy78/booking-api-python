from datetime import UTC, datetime
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    Field,
    model_validator,
)

from app.models import Reservation

MAX_ID = 2**31 - 1


def _require_iso_text(value: object) -> object:
    # Pydantic would otherwise accept Unix timestamps.
    if isinstance(value, datetime):
        return value
    if isinstance(value, str) and "-" in value[1:]:
        return value
    raise ValueError("Timestamp must be an ISO 8601 string with a UTC offset")


def _to_utc(value: datetime) -> datetime:
    try:
        return value.astimezone(UTC)
    except OverflowError as error:
        raise ValueError("Timestamp is out of range") from error


Instant = Annotated[AwareDatetime, BeforeValidator(_require_iso_text), AfterValidator(_to_utc)]
EntityId = Annotated[int, Field(strict=True, ge=1, le=MAX_ID)]


class ReservationCreate(BaseModel):
    room_id: EntityId
    user_id: EntityId
    start: Instant
    end: Instant

    @model_validator(mode="after")
    def check_interval(self) -> Self:
        if self.end <= self.start:
            raise ValueError("end must be after start")
        if (self.end - self.start).total_seconds() > 120 * 60:
            raise ValueError("reservation must not be longer than 120 minutes")
        return self


class ReservationRead(BaseModel):
    id: int
    room_id: int
    user_id: int
    start: datetime
    end: datetime
    status: str

    @classmethod
    def from_model(cls, reservation: Reservation) -> Self:
        return cls(
            id=reservation.id,
            room_id=reservation.room_id,
            user_id=reservation.user_id,
            start=reservation.start_at.astimezone(UTC),
            end=reservation.end_at.astimezone(UTC),
            status=reservation.status,
        )


class RoomRead(BaseModel):
    id: int
    name: str
    capacity: int


class Availability(BaseModel):
    available: bool
