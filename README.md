# Booking API

A small HTTP API for booking rooms. It stores data in PostgreSQL.

## Quick start

You need Docker with Compose, Git, Make and a POSIX shell. Nothing else runs on the host.

```bash
make setup   # build images, apply migrations, seed data
make up      # start the API and print its address
make smoke   # exercise every endpoint of the running API
make down    # stop, keeping the development database
```

The API gets a free port on `127.0.0.1`. Set `APP_PORT=8000` to fix it:
`APP_PORT=8000 make up`. Interactive documentation is at `/docs`.

## Architecture

| Path | Responsibility |
|---|---|
| `app/main.py` | HTTP routes, request parameters, error-to-status mapping, availability query |
| `app/reservations.py` | Creation and cancellation rules |
| `app/repository.py` | Shared queries |
| `app/models.py` | SQLAlchemy models and database constraints |
| `app/schemas.py` | Request and response validation, timezone handling |
| `app/db.py`, `app/seed.py` | Database sessions and seed data |
| `migrations/` | Alembic migrations |
| `scripts/` | Smoke check and single-test runner |
| `tests/unit`, `tests/integration` | Tests without and with PostgreSQL |

## Behavior

- Timestamps are ISO 8601 strings with a UTC offset. They are compared and returned in UTC.
- Intervals are half-open. A booking can start when another one ends.
- `end` must be later than `start`.
- A cancelled reservation stays stored and no longer blocks its slot.
- Seed data: rooms `1` (capacity 4) and `2` (capacity 12), users `1` and `2`.

## API examples

Take the address that `make up` prints:

```bash
API="http://$(docker compose -p "$(make -s project-name)" port api 8000)"

curl "$API/rooms"

curl -X POST "$API/reservations" -H 'Content-Type: application/json' \
  -d '{"room_id":1,"user_id":1,"start":"2030-01-15T10:00:00Z","end":"2030-01-15T11:00:00Z"}'

curl "$API/reservations/1"

curl -X POST "$API/reservations/1/cancel"

curl "$API/rooms/1/availability?start=2030-01-15T10:00:00Z&end=2030-01-15T11:00:00Z"
```

In a query string, write a `+` offset as `%2B`.

| Endpoint | Success | Errors |
|---|---|---|
| `GET /rooms` | 200 | |
| `POST /reservations` | 201 | 404 unknown room or user, 409 conflict, 422 invalid input |
| `GET /reservations/{id}` | 200 | 404, 422 invalid ID |
| `POST /reservations/{id}/cancel` | 200, also when repeated | 404, 422 invalid ID |
| `GET /rooms/{id}/availability` | 200 `{"available": true}` | 404 unknown room, 422 invalid times |

## Limitations

- No authentication. The caller supplies the user ID. Use it locally only.
- Conflict checks are not serialized, so simultaneous requests can both succeed.

Setup details, tests and cleanup are in [ENVIRONMENT.md](ENVIRONMENT.md).
