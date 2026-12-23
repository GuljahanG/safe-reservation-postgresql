from sqlalchemy import column, table
from sqlalchemy import (
    BigInteger,
    DateTime,
    Integer,
    String,
    column,
    table,
)

students = table(
    "students",
    column("id"),
    column("full_name"),
    schema="baseline",
)

teachers = table(
    "teachers",
    column("id"),
    column("full_name"),
    schema="baseline",
)

bookings = table(
    "bookings",
    column("id", BigInteger),
    column("teacher_id", Integer),
    column("student_id", Integer),
    column("starts_at", DateTime(timezone=True)),
    column("ends_at", DateTime(timezone=True)),
    column("status", String(20)),
    schema="baseline",
)