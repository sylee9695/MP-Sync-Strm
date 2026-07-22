# Docker Image Optimization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reduce the production Docker image while preserving the FastAPI API, Vue admin UI, timezone formatting, HTTPS notifications, and supported CPU architectures.

**Architecture:** Keep Node in an isolated frontend build stage and copy only Vite's `dist` output. Build the Python virtual environment in an Alpine-based `uv` stage, then copy it into a plain Python Alpine runtime so neither Node nor `uv` ships in production. Remove optional Python dependency groups that the application does not use.

**Tech Stack:** Docker multi-stage builds, Python 3.13 Alpine, uv, FastAPI/Uvicorn, Vue 3/Vite, pytest

---

### Task 1: Establish the baseline

**Files:**
- Inspect: `Dockerfile`
- Inspect: `backend/pyproject.toml`

- [x] **Step 1: Run the backend test suite**

Run: `cd backend && uv run pytest -v`
Expected: all existing tests pass before dependency changes.

- [x] **Step 2: Build the existing frontend**

Run: `cd frontend && npm run build`
Expected: Vite exits successfully and writes `frontend/dist`.

### Task 2: Optimize dependency and image layers

**Files:**
- Modify: `Dockerfile`
- Modify: `backend/pyproject.toml`
- Modify: `backend/uv.lock`

- [x] **Step 1: Remove unused optional dependency groups**

Change `uvicorn[standard]` to `uvicorn` and `python-jose[cryptography]` to `python-jose`, then run `cd backend && uv lock`.

- [x] **Step 2: Introduce an Alpine backend build stage**

Use `ghcr.io/astral-sh/uv:python3.13-alpine` to create `/app/.venv` with `uv sync --frozen --no-dev --no-install-project`.

- [x] **Step 3: Introduce a minimal Alpine runtime stage**

Use `python:3.13-alpine`, install `ca-certificates` and `tzdata`, copy the virtual environment and application assets, and launch Uvicorn through `/app/.venv/bin/python`.

### Task 3: Verify behavior and size

**Files:**
- Verify: `Dockerfile`
- Verify: `backend/pyproject.toml`
- Verify: `backend/uv.lock`

- [x] **Step 1: Run backend and frontend verification**

Run: `cd backend && uv run pytest -v`
Run: `cd frontend && npm run build`
Expected: both commands exit successfully.

- [x] **Step 2: Build the optimized image**

Run: `docker build -t mpsyncstrm:alpine-optimized .`
Expected: all three stages complete successfully.

- [x] **Step 3: Exercise the running container**

Start the image with an isolated data volume, request `/api/health` and `/`, verify timezone data and dependency imports in the container, then stop and remove it.
Expected: health returns `200` with `{"status":"ok"}`, the SPA returns `200`, and runtime checks succeed.

- [x] **Step 4: Compare image contents and size**

Run `docker image inspect`, `docker history`, and container filesystem checks.
Expected: the optimized image excludes Node, npm, uv, uvloop, watchfiles, websockets, httptools, and cryptography, and is smaller than the current image.
