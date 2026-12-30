import asyncio
import os
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

import asyncpg
import httpx

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


@asynccontextmanager
async def connect(name):
    """Open one database connection and always close it."""
    db = await asyncpg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=name,
    )
    try:
        yield db
    finally:
        await db.close()


async def post(client, route, payload, expected=201):
    """Send an API request and show the response if its status is wrong."""
    response = await client.post(route, json=payload)
    if response.status_code != expected:
        raise AssertionError(
            f"POST {response.request.url.path}: expected {expected}, "
            f"got {response.status_code}. Response: {response.text}"
        )
    return response.json()


def expected_row(booking, slot):
    # Compare actual instants even if PostgreSQL returns UTC.
    return (
        booking["id"], slot["teacher_id"], slot["student_id"],
        datetime.fromisoformat(slot["starts_at"]),
        datetime.fromisoformat(slot["ends_at"]),
        "active",
    )


def check_overlap(conflict):
    detail = conflict["detail"]
    if detail["constraint"] != "no_teacher_overlap" or detail["sqlstate"] != "23P01":
        raise AssertionError(f"Unexpected reason for conflict: {detail}")


async def check_bookings(client, db):
    # Create the teacher and students through FastAPI. Use their actual IDs.
    teacher = await post(client, "teachers", {"full_name": "Test Teacher"})
    alice = await post(client, "students", {"full_name": "Alice"})
    bob = await post(client, "students", {"full_name": "Bob"})

    def lesson(student, start, end):
        return {
            "teacher_id": teacher["id"],
            "student_id": student["id"],
            "starts_at": f"2027-01-15T{start}:00+05:00",
            "ends_at": f"2027-01-15T{end}:00+05:00",
        }

    # 1. The teacher is free. Alice books the first lesson.
    alice_slot = lesson(alice, "10:00", "11:00")
    first = await post(client, "bookings", alice_slot)
    print("PASS: 10:00-11:00 created (201)")

    # 2. A different start time rules out a duplicate-start violation.
    conflict = await post(client, "bookings", lesson(bob, "10:30", "11:30"), expected=409)
    check_overlap(conflict)
    print("PASS: 10:30-11:30 rejected by no_teacher_overlap (409)")

    # 3. Bob can start exactly when Alice finishes.
    bob_slot = lesson(bob, "11:00", "12:00")
    second = await post(client, "bookings", bob_slot)
    print("PASS: 11:00-12:00 created (201)")

    # Read through a separate connection to verify what was actually committed.
    rows = await db.fetch("""
        SELECT id, teacher_id, student_id, starts_at, ends_at, status
        FROM baseline.bookings ORDER BY starts_at
    """)

    expected = [expected_row(first, alice_slot), expected_row(second, bob_slot)]
    actual = [tuple(row) for row in rows]
    if actual != expected:
        raise AssertionError(f"Expected {expected}, found {actual}")
    print("PASS: PostgreSQL saved exactly 2 bookings")


async def check_concurrent_bookings(client, db):
    """Send 100 competing requests and check the winner in PostgreSQL."""
    total = 100
    teacher = await post(client, "teachers", {"full_name": "Concurrency Teacher"})
    start = datetime.fromisoformat("2027-01-16T10:00:00+05:00")
    slots = []

    # Prepare the students first. Only the booking requests race.
    for i in range(total):
        student = await post(client, "students", {"full_name": f"Student {i + 1}"})
        # Distinct start times keep the unique-start index out of this test.
        # All 100 one-hour lessons overlap, even the first and last.
        begins = start + timedelta(seconds=i)
        slots.append({
            "teacher_id": teacher["id"],
            "student_id": student["id"],
            "starts_at": begins.isoformat(),
            "ends_at": (begins + timedelta(hours=1)).isoformat(),
        })

    # Release the tasks together once all 100 have reached the barrier.
    gate = asyncio.Barrier(total)

    async def reserve(slot):
        await gate.wait()
        return await client.post("bookings", json=slot)

    # Let all requests finish before checking results or closing the database.
    async with asyncio.timeout(60):
        results = await asyncio.gather(
            *(reserve(slot) for slot in slots), return_exceptions=True
        )

    for i, result in enumerate(results):
        if isinstance(result, BaseException):
            raise AssertionError(f"Booking request {i + 1} raised an exception") from result

    counts = Counter(response.status_code for response in results)
    if counts != {201: 1, 409: total - 1}:
        raise AssertionError(f"Expected 1 creation and 99 conflicts, got {dict(counts)}")

    # A conflict must come from the expected PostgreSQL exclusion constraint.
    for response in results:
        if response.status_code == 409:
            check_overlap(response.json())
    print("PASS: 100 concurrent requests -> 1 created (201), 99 conflicts (409)")

    # gather returns results in input order. Match the winner to its request.
    winner = next(i for i, result in enumerate(results) if result.status_code == 201)
    expected = expected_row(results[winner].json(), slots[winner])

    # The earlier tests used another teacher. Check only this teacher's rows.
    rows = await db.fetch("""
        SELECT id, teacher_id, student_id, starts_at, ends_at, status
        FROM baseline.bookings WHERE teacher_id = $1
    """, teacher["id"])
    if [tuple(row) for row in rows] != [expected]:
        raise AssertionError(f"Expected only {expected}, found {rows}")
    print("PASS: PostgreSQL saved exactly 1 booking for the new teacher")


async def run_tests(db, name):
    # A new database must have an empty bookings table.
    count = await db.fetchval("SELECT count(*) FROM baseline.bookings")
    if count != 0:
        raise AssertionError(f"Expected 0 bookings, found {count}")
    print("PASS: bookings table exists and is empty")

    # database.py reads DB_NAME during import. Only this test process is changed.
    os.environ["DB_NAME"] = name
    from database import engine
    from main import app

    try:
        if engine.url.database != name or not name.startswith("lesson_test_"):
            raise RuntimeError("FastAPI must use the temporary test database.")

        # Call FastAPI directly in this process, without contacting the running API.
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test/api/v1/", trust_env=False
        ) as client:
            await check_bookings(client, db)
            await check_concurrent_bookings(client, db)
    finally:
        # Release FastAPI's connections before dropping the temporary database.
        await engine.dispose()


async def main():
    if os.getenv("DB_NAME") != "booking_lab" or os.getenv("DB_HOST") not in {"db", "127.0.0.1"}:
        raise RuntimeError("Run this script in the local booking lab or CI.")

    # Generate a unique database name for this run only.
    name = "lesson_test_" + uuid4().hex
    setup = (SQL_DIR / "01-baseline.sql").read_text(encoding="utf-8-sig")
    tables = (SQL_DIR / "02-create-tables.sql").read_text(encoding="utf-8-sig")

    # Redirect all three ALTER DATABASE statements in memory.
    setup = setup.replace("ALTER DATABASE booking_lab", f"ALTER DATABASE {name}")
    if "booking_lab" in setup.lower() or "booking_lab" in tables.lower():
        raise RuntimeError("The SQL still references booking_lab. Stopping.")

    # Use the maintenance database to create and remove our test database.
    async with connect("postgres") as admin:
        await admin.execute(f"CREATE DATABASE {name} TEMPLATE template0")
        try:
            print(f"Created: {name}")
            async with connect(name) as db:
                await db.execute(setup)

            # Reconnect to load the database settings from 01-baseline.sql.
            async with connect(name) as db:
                await db.execute(tables)
                await run_tests(db, name)
        finally:
            # Drop only the database created above, even if a test fails.
            await admin.execute(f"DROP DATABASE {name}")
            print(f"Removed: {name}")


if __name__ == "__main__":
    asyncio.run(main())
