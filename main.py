import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .db import create_tables, make_engine
from .errors import MSG_DATABASE_UNAVAILABLE, error_response, register_error_handlers
from .routes import router

DEFAULT_DB_PATH = "/data/app.db"
DEFAULT_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def create_app(db_path: str | None = None, static_dir: Path | None = None) -> FastAPI:
    """Build the app. Run with `uvicorn --factory app.main:create_app`.

    There is no module level app on purpose: importing this module never opens a database.
    """
    db_path = db_path or os.environ.get("DATABASE_PATH", DEFAULT_DB_PATH)
    static_dir = static_dir or DEFAULT_STATIC_DIR

    engine = make_engine(db_path)
    create_tables(engine)

    app = FastAPI(title="応募管理", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.engine = engine
    register_error_handlers(app)

    @app.get("/api/health")
    def health():
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1")).scalar_one()
                foreign_keys = conn.execute(text("PRAGMA foreign_keys")).scalar_one()
        except SQLAlchemyError:
            return error_response(503, "database_unavailable", MSG_DATABASE_UNAVAILABLE)
        return {"status": "ok", "database": "ok", "foreign_keys": foreign_keys == 1}

    app.include_router(router)

    # The built frontend. Mounted last so /api routes win.
    if (static_dir / "index.html").is_file():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

    return app
