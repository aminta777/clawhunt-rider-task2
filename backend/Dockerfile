FROM python:3.12-slim

# Build context is the repo root (see docker-compose.yml).
WORKDIR /code

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app

ENV DATABASE_URL=""
ENV REDIS_URL=""

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
