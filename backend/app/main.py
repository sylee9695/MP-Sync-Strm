import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from sqlmodel import Session

from app.core.config import settings
from app.db.session import engine, init_db
from app.services.bootstrap import bootstrap_defaults
from app.services.log_cleanup_service import cleanup_expired_logs


async def cleanup_loop() -> None:
    while True:
        await asyncio.sleep(24 * 60 * 60)
        with Session(engine) as session:
            cleanup_expired_logs(session)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with Session(engine) as session:
        bootstrap_defaults(session)
        cleanup_expired_logs(session)
    task = asyncio.create_task(cleanup_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(router, prefix=settings.api_prefix)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


static_dir = settings.static_dir
if static_dir.exists():
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        index = static_dir / "index.html"
        return FileResponse(index)
