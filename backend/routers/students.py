from fastapi import APIRouter
from sqlalchemy import select

from database import engine
from models import students
from schemas import StudentCreate, StudentRead


router = APIRouter(
    prefix="/students",
    tags=["Students"]
)


@router.get("", response_model=list[StudentRead])
async def list_students():
    query = select(students).order_by(students.c.id)

    async with engine.connect() as connection:
        result = await connection.execute(query)
        return result.mappings().all()


@router.post("", response_model=StudentRead, status_code=201)
async def create_student(student: StudentCreate):
    query = (
        students.insert()
        .values(full_name=student.full_name)
        .returning(students.c.id, students.c.full_name)
    )

    async with engine.begin() as connection:
        result = await connection.execute(query)
        return result.mappings().one()