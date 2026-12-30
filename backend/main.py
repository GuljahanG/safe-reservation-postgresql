import asyncio

from asyncpg import PostgresError
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from database import engine
from models import bookings
from routers.bookings import router as bookings_router
from routers.demo import router as demo_router
from routers.students import router as students_router
from routers.teachers import router as teachers_router

app = FastAPI(title="Lesson Booking API")

app.include_router(students_router, prefix="/api/v1")
app.include_router(teachers_router, prefix="/api/v1")
app.include_router(bookings_router, prefix="/api/v1")
app.include_router(demo_router, prefix="/api/v1")

# Health check endpoint for Docker and GitHub Actions
@app.get("/health", response_class=PlainTextResponse)
async def health():
    try:
        # Limit the database check to 2 seconds
        async with asyncio.timeout(2):
            # Connect to PostgreSQL
            async with engine.connect() as db:
                # Check that the bookings table is accessible
                await db.execute(select(bookings.c.id).limit(1))

    except (OSError, PostgresError, SQLAlchemyError) as error:
        # Return HTTP 503 if the database is unavailable
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        ) from error

    return "ok"