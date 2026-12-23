import os

from sqlalchemy import URL
from sqlalchemy.ext.asyncio import create_async_engine


database_url = URL.create(
    "postgresql+asyncpg",
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"],
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
)

engine = create_async_engine(database_url)