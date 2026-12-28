# Build context is the repository root:  podman build -f apps/api/Dockerfile .
FROM docker.io/library/python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends libmagic1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir uv==0.13.9

ENV PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    PATH=/opt/venv/bin:$PATH

WORKDIR /app
COPY alembic.ini ./
COPY apps/api/pyproject.toml apps/api/uv.lock ./apps/api/
COPY apps/api/src ./apps/api/src
COPY apps/api/migrations ./apps/api/migrations
RUN uv sync --project apps/api --frozen --no-dev

RUN useradd --system --uid 10001 app
USER app

EXPOSE 8000
CMD ["uvicorn", "enterprise_platform.main:app", "--host", "0.0.0.0", "--port", "8000"]
