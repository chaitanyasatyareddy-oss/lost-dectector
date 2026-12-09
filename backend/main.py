"""FastAPI entrypoint for The Lost & Found Detective."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import admin, agents, auth, items, matches, notifications, recovery, verification
from app.config import get_settings
from app.database.repository import DatabaseRepository, get_repository
from app.database.seed_data import seed_demo_data
from app.utils.security import enforce_rate_limit, get_optional_user_payload


@asynccontextmanager
async def lifespan(_app: FastAPI):
    repo = get_repository()
    seed_demo_data(repo)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI-Powered Campus Lost & Found Multi-Agent Detective Platform",
        lifespan=lifespan,
        dependencies=[Depends(enforce_rate_limit)],
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=r"^https://lost-found-detective(-[a-z0-9-]+)?\.vercel\.app$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.mount("/uploads", StaticFiles(directory=str(settings.uploads_dir)), name="uploads")

    app.include_router(auth.router)
    app.include_router(items.router)
    app.include_router(matches.router)
    app.include_router(verification.router)
    app.include_router(notifications.router)
    app.include_router(recovery.router)
    app.include_router(agents.router)
    app.include_router(admin.router)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", **settings.runtime_status}

    @app.get("/api/dashboard/summary")
    def dashboard_summary(
        viewer: dict[str, Any] | None = Depends(get_optional_user_payload),
        repo: DatabaseRepository = Depends(get_repository),
    ) -> dict[str, Any]:
        user_id = viewer["sub"] if viewer else None
        stats = repo.get_dashboard_stats(user_id=user_id)
        recent_activity = repo.list_agent_activity(limit=8)
        recent_notifications = repo.list_notifications(user_id)[:5] if user_id else []
        return {
            "stats": stats,
            "runtime": settings.runtime_status,
            "recent_agent_activity": recent_activity,
            "recent_notifications": recent_notifications,
        }

    return app


app = create_app()
