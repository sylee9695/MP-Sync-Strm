from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from sqlmodel import Session

from app.core.config import settings
from app.db.session import engine, init_db
from app.services.bootstrap import bootstrap_defaults


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with Session(engine) as session:
        bootstrap_defaults(session)
    yield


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
