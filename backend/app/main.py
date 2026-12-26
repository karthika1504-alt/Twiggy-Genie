"""Twiggy Genie FastAPI application entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.routes import cart, chat, dishes, orders, restaurants
from app.config import PROJECT_ROOT, get_settings
from app.db.seed import init_db, seed_database
from app.db.session import SessionLocal
from app.models import Restaurant

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize schema and idempotently seed Twiggy Genie dataset if empty."""
    try:
        init_db()
        with SessionLocal() as db:
            if db.query(Restaurant).count() == 0:
                summary = seed_database(db)
                logger.info("Auto-seeded database: %s", summary)
    except Exception as exc:
        logger.warning("Startup DB init/seed skipped due to error: %s", exc)
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Gemini-powered food ordering assistant backed by PostgreSQL.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api"
app.include_router(restaurants.router, prefix=API_PREFIX)
app.include_router(dishes.router, prefix=API_PREFIX)
app.include_router(cart.router, prefix=API_PREFIX)
app.include_router(orders.router, prefix=API_PREFIX)
app.include_router(chat.router, prefix=API_PREFIX)


@app.get("/health")
def health_check() -> dict:
    db_ok = False
    restaurant_count = 0
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            restaurant_count = db.query(Restaurant).count()
            db_ok = True
    except Exception as exc:
        logger.warning("Health DB check failed: %s", exc)

    return {
        "status": "ok" if db_ok else "degraded",
        "database_connected": db_ok,
        "restaurants_loaded": restaurant_count,
        "gemini_configured": settings.gemini_configured,
        "gemini_model": settings.gemini_model,
    }


FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
if (FRONTEND_DIST / "index.html").is_file():
    _assets_dir = FRONTEND_DIST / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")

    _dist_root = FRONTEND_DIST.resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path == "api" or full_path.startswith("api/") or full_path == "health":
            raise HTTPException(status_code=404, detail="Not Found")
        if full_path:
            candidate = (_dist_root / full_path).resolve()
            if candidate.is_relative_to(_dist_root) and candidate.is_file():
                return FileResponse(candidate)
        return FileResponse(_dist_root / "index.html")
else:
    @app.get("/", include_in_schema=False)
    def root_status() -> dict:
        return {
            "service": settings.app_name,
            "status": "ok",
            "health": "/health",
            "docs": "/docs",
        }
