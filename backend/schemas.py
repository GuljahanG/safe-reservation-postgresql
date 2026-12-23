from pydantic import BaseModel, ConfigDict, Field
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)
from typing import Self

class StudentCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    full_name: str = Field(
        min_length=1,
        max_length=150
    )


class StudentRead(BaseModel):
    id: int
    full_name: str


class TeacherCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    full_name: str = Field(
        min_length=1,
        max_length=150
    )


class TeacherRead(BaseModel):
    id: int
    full_name: str


class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    teacher_id: int = Field(strict=True, gt=0, le=2_147_483_647)
    student_id: int = Field(strict=True, gt=0, le=2_147_483_647)
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode="after")
    def check_interval(self) -> Self:
        if self.ends_at <= self.starts_at:
            raise ValueError(
                "ends_at must be later than starts_at"
            )

        return self


class BookingRead(BookingCreate):
    id: int
    status: str