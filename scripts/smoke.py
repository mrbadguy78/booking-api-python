"""Exercise every endpoint of a running, seeded API."""

import sys

import httpx2

SLOT = {"start": "1990-01-01T10:00:00Z", "end": "1990-01-01T11:00:00Z"}


def expect(response: httpx2.Response, status: int) -> None:
    request = response.request
    if response.status_code != status:
        sys.exit(
            f"smoke failed: {request.method} {request.url} returned "
            f"{response.status_code}, expected {status}: {response.text}"
        )
    print(f"ok {status} {request.method} {request.url.path}")


def check(condition: bool, message: str) -> None:
    if not condition:
        sys.exit(f"smoke failed: {message}")


def main() -> None:
    with httpx2.Client(base_url="http://127.0.0.1:8000", timeout=10) as client:
        rooms = client.get("/rooms")
        expect(rooms, 200)
        check(len(rooms.json()) >= 2, "seed data is missing, run `make seed`")

        availability = "/rooms/1/availability"
        created = client.post("/reservations", json={"room_id": 1, "user_id": 1, **SLOT})
        expect(created, 201)
        path = f"/reservations/{created.json()['id']}"
        try:
            stored = client.get(path)
            expect(stored, 200)
            check(stored.json() == created.json(), "stored record differs")

            busy = client.get(availability, params=SLOT)
            expect(busy, 200)
            check(busy.json() == {"available": False}, "room should be occupied")
        finally:
            cancelled = client.post(f"{path}/cancel")
            expect(cancelled, 200)

        check(cancelled.json()["status"] == "cancelled", "record was not cancelled")
        free = client.get(availability, params=SLOT)
        expect(free, 200)
        check(free.json() == {"available": True}, "room should be free")


if __name__ == "__main__":
    main()
