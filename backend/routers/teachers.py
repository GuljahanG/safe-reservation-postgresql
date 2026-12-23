from fastapi import APIRouter
from sqlalchemy import select

from database import engine
from models import teachers
from schemas import TeacherCreate, TeacherRead


router = APIRouter(
    prefix="/teachers",
    tags=["Teachers"]
)


@router.get("", response_model=list[TeacherRead])
async def list_teachers():
    query = select(teachers).order_by(teachers.c.id)

    async with engine.connect() as connection:
        result = await connection.execute(query)
        return result.mappings().all()


@router.post("", response_model=TeacherRead, status_code=201)
async def create_teacher(teacher: TeacherCreate):
    query = (
        teachers.insert()
        .values(full_name=teacher.full_name)
        .returning(teachers.c.id, teachers.c.full_name)
    )

    async with engine.begin() as connection:
        result = await connection.execute(query)
        return result.mappings().one()