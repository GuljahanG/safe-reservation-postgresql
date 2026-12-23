import asyncio

import httpx
from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select

from database import engine
from models import students, teachers
from schemas import BookingCreate

router = APIRouter(prefix="/demo", tags=["Demo"])


async def check_people(first, second):
    if first.teacher_id != second.teacher_id or first.student_id == second.student_id:
        raise HTTPException(422, "Choose two students and one teacher")

    ids = [first.student_id, second.student_id]
    teacher_query = select(teachers.c.id).where(teachers.c.id == first.teacher_id)
    student_query = select(students.c.id).where(students.c.id.in_(ids))

    async with engine.connect() as db:
        teacher = await db.scalar(teacher_query)
        found = await db.scalars(student_query)

    if teacher is None or len(found.all()) != 2:
        raise HTTPException(422, "Unknown teacher_id or student_id")


async def send_booking(client, booking):
    data = booking.model_dump(mode="json")
    response = await client.post("/api/v1/bookings", json=data)
    if response.status_code not in (201, 409):
        raise HTTPException(503, "Demo incomplete. Check GET /api/v1/bookings.")

    return {
        "student_id": booking.student_id,
        "http_status": response.status_code,
        "response": response.json(),
    }


async def send_both(app, first, second):
    # HTTPX calls the local FastAPI app directly.
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://lab") as client:
        return await asyncio.gather(
            send_booking(client, first),
            send_booking(client, second),
        )


@router.post("/concurrent-bookings")
async def run_demo(request: Request, first: BookingCreate, second: BookingCreate):
    await check_people(first, second)
    try:
        attempts = await asyncio.wait_for(send_both(request.app, first, second), timeout=10)
    except TimeoutError:
        raise HTTPException(503, "Demo timed out. Check GET /api/v1/bookings.")

    # A 201 response means the transaction committed.
    saved_ids = []
    for attempt in attempts:
        if attempt["http_status"] == 201:
            saved_ids.append(attempt["response"]["id"])

    return {"attempts": attempts, "saved_ids": sorted(saved_ids)}
