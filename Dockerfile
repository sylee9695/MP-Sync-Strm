FROM node:24-alpine AS frontend-build
WORKDIR /src/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:python3.13-alpine AS backend-build
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.13-alpine AS runtime
WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV MP_SYNC_STATIC_DIR=/app/static
RUN apk add --no-cache ca-certificates tzdata
COPY --from=backend-build /app/.venv ./.venv
COPY backend/app ./app
COPY --from=frontend-build /src/frontend/dist ./static
EXPOSE 8000
CMD ["/app/.venv/bin/python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
