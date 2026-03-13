FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    POETRY_VERSION=1.8.4

# System dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential curl && \
    rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install --no-cache-dir "poetry==${POETRY_VERSION}" && \
    poetry config virtualenvs.create false

# Copy dependency files first (for better Docker layer cache)
COPY pyproject.toml poetry.lock ./ 

# Install Python dependencies
RUN poetry install --no-root --no-interaction --no-ansi

# Copy application code
COPY app ./app
COPY sql ./sql
COPY docs ./docs

# Expose API port
EXPOSE 8000

# Default command: run FastAPI with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

