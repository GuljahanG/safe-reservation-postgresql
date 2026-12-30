FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY main.py database.py models.py schemas.py ./
COPY routers/ ./routers/

ARG APP_VERSION=local
ENV APP_VERSION=${APP_VERSION} PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000

USER 10001:10001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
