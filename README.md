# Concurrency-Safe Reservations with PostgreSQL

**Python 3.13 · FastAPI · PostgreSQL 18 · SQLAlchemy · Docker**

A backend engineering project demonstrating how to prevent double bookings under concurrent requests — from appointment schedules to hotel rooms and shared resources.

## The problem

Application-level availability checks can fail when requests arrive simultaneously. A `UNIQUE` index prevents identical start times, but not overlapping time ranges.

PostgreSQL solves this with a [GiST exclusion constraint](db/init/02-create-tables.sql) that rejects overlapping active reservations for the same resource.

![Overlapping reservations are rejected, while adjacent reservations are allowed.](docs/booking-windows.png)

## Quick start

Requires Docker Compose, Bash, OpenSSL and sed (WSL2 Ubuntu on Windows, with Docker integration enabled).

From the project directory:

```bash
bash start.sh
bash test.sh
```

Open [Swagger UI](http://127.0.0.1:8000/docs) to try the API.

## Test results

| Scenario | Result |
| --- | --- |
| Two overlapping requests | 201 + 409 |
| Two adjacent requests | 201 + 201 |
| 100 overlapping requests | 1 created, 99 conflicts |

The 100-request integration test used the optional per-resource row lock. The exclusion constraint enforces correctness independently.

[Medium link](https://medium.com/@gurbanmyradownaguljahan/concurrency-safe-reservations-with-postgresql-why-unique-is-not-enough-1cfd2ef85b30)
