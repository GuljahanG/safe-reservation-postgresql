from fastapi import FastAPI

from routers.students import router as students_router
from routers.teachers import router as teachers_router
from routers.bookings import router as bookings_router
from routers.demo import router as demo_router

app = FastAPI(title="Lesson Booking API")

app.include_router(students_router, prefix="/api/v1")
app.include_router(teachers_router, prefix="/api/v1")
app.include_router(bookings_router, prefix="/api/v1")
app.include_router(demo_router, prefix="/api/v1")