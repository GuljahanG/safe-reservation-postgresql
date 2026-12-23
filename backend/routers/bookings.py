from fastapi import APIRouter, HTTPException
from sqlalchemy import insert, select
from sqlalchemy.exc import DBAPIError

from database import engine
from models import bookings
from schemas import BookingCreate, BookingRead

router = APIRouter(prefix="/bookings", tags=["Bookings"])

# Only these two database rules mean the teacher is busy.
CONFLICTS = {
    ("23P01", "no_teacher_overlap"),
    ("23505", "uq_active_teacher_start"),
}


@router.get("", response_model=list[BookingRead])
async def list_bookings():
    query = select(bookings).order_by(bookings.c.starts_at, bookings.c.id)
    async with engine.connect() as db:
        result = await db.execute(query)
        return result.mappings().all()


async def save_booking(booking: BookingCreate):
    query = insert(bookings).returning(bookings)
    async with engine.begin() as db:
        result = await db.execute(query, booking.model_dump())
        return result.mappings().one()


@router.post(
    "", status_code=201, response_model=BookingRead,
    responses={409: {"description": "Teacher already booked"}},
)
async def create_booking(booking: BookingCreate):
    for attempt in range(2):
        try:
            return await save_booking(booking)
        except DBAPIError as error:
            code = getattr(error.orig, "sqlstate", None)
            if code == "40P01" and attempt == 0:
                continue  # Retry a deadlock once, after rollback.
            handle_error(error, code)

def handle_error(error, code):
    if code == "23503":
        raise HTTPException(422, "Unknown teacher_id or student_id") from error

    # asyncpg supplies the constraint name on the original PostgreSQL error.
    name = getattr(error.orig.__cause__, "constraint_name", None)
    if (code, name) not in CONFLICTS:
        raise error

    raise HTTPException(409, detail={
        "message": "Teacher already booked",
        "sqlstate": code,
        "constraint": name,
    }) from error