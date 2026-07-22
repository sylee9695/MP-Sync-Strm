# Repository Guidelines

## Project Structure & Module Organization

This repository contains a FastAPI backend and Vue 3/Vite admin frontend for MoviePilot webhook ingestion and STRM generation. Backend code lives in `backend/app`: routes in `app/api`, config/security in `app/core`, database setup in `app/db`, entities in `app/models`, schemas in `app/schemas`, and business logic in `app/services`. Backend tests are in `backend/tests`. Frontend code lives in `frontend/src`, with pages in `src/views`, router setup in `src/router`, API helpers in `src/api`, and shared styling in `src/styles.css`.

## Build, Test, and Development Commands

- `cd backend && uv sync`: install backend dependencies.
- `cd backend && uv run uvicorn app.main:app --reload`: run the API locally with reload.
- `cd backend && uv run pytest -v`: run backend tests.
- `cd frontend && npm install`: install frontend dependencies.
- `cd frontend && npm run dev`: start the Vite dev server.
- `cd frontend && npm run build`: build the frontend for production.
- `docker compose up -d --build`: build and run the container stack.

## Coding Style & Naming Conventions

Use 4-space indentation for Python and keep functions, variables, and test helpers in `snake_case`. Prefer typed signatures in services and API boundaries. Keep FastAPI routes thin and put reusable behavior in `backend/app/services`. Vue components use `<script setup>`, 2-space indentation in templates, PascalCase component imports, and camelCase JavaScript identifiers. Keep admin text consistent with the existing Chinese UI unless a feature requires another language.

## Testing Guidelines

Backend tests use `pytest` with `pytest-asyncio`; configuration is in `backend/pyproject.toml`. Add tests under `backend/tests` using `test_*.py` files and `test_*` functions. Prefer behavior-focused names such as `test_strm_writes_mapped_file`. Cover webhook parsing, settings changes, database effects, and filesystem output for related services. Run `uv run pytest -v` before backend submissions; run `npm run build` when frontend code changes.

## Commit & Pull Request Guidelines

Recent commits use short Conventional Commit-style subjects such as `feat: add webhook ingest flow` and `chore: improve docker runtime build`. Keep subjects imperative, scoped, and one line. Pull requests should include a concise summary, testing performed, linked issues when applicable, and screenshots or notes for visible UI changes. Call out configuration, migration, or data-path changes explicitly.

## Security & Configuration Tips

Do not commit generated runtime data from `data/`, SQLite databases, STRM output, or secrets. The app persists JWT secrets under `/data/db/secret.key` in Docker. Treat webhook tokens, admin credentials, Emby tokens, and Telegram tokens as secrets in examples and tests.
