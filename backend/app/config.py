"""Application configuration and runtime mode detection."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Centralized configuration for The Lost & Found Detective backend."""

    def __init__(self) -> None:
        self.app_name: str = "The Lost & Found Detective API"
        self.app_version: str = "1.0.0"
        self.app_mode: str = os.getenv("APP_MODE", "auto").lower()
        self.jwt_secret: str = os.getenv("JWT_SECRET", "dev-lost-found-detective-secret-key-change-me")
        self.jwt_algorithm: str = "HS256"
        self.jwt_expire_hours: int = 24

        cors_raw = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        )
        self.cors_origins: list[str] = [o.strip() for o in cors_raw.split(",") if o.strip()]

        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

        self.supabase_url: str = os.getenv("SUPABASE_URL", "").strip()
        self.supabase_anon_key: str = os.getenv("SUPABASE_ANON_KEY", "").strip()
        self.supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        self.supabase_storage_bucket: str = os.getenv("SUPABASE_STORAGE_BUCKET", "item-images").strip()

        self.sqlite_db_path: Path = BASE_DIR / "data" / "lost_found_detective.db"
        self.uploads_dir: Path = BASE_DIR / "uploads"
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.sqlite_db_path.parent.mkdir(parents=True, exist_ok=True)

        self.max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB
        self.allowed_mime_types: set[str] = {
            "image/jpeg",
            "image/jpg",
            "image/png",
            "image/webp",
        }

        self.smtp_host: str = os.getenv("SMTP_HOST", "").strip()
        self.smtp_port: int = int(os.getenv("SMTP_PORT", "587") or 587)
        self.smtp_user: str = os.getenv("SMTP_USER", "").strip()
        self.smtp_password: str = os.getenv("SMTP_PASSWORD", "").strip()
        self.smtp_from: str = os.getenv("SMTP_FROM", self.smtp_user or "noreply@lostfounddetective.local").strip()
        self.sms_webhook_url: str = os.getenv("SMS_WEBHOOK_URL", "").strip()

        # Orchestrator safety bounds
        self.orchestrator_max_turns: int = 10
        self.agent_timeout_seconds: float = 25.0

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def runtime_status(self) -> dict:
        use_supa = self.is_supabase_configured and self.app_mode != "local"
        return {
            "mode": "production" if (use_supa and self.is_gemini_configured) else ("supabase_hybrid" if use_supa else "demo_local"),
            "database_provider": "supabase_postgres" if use_supa else "local_sqlite",
            "auth_provider": "supabase_auth" if use_supa else "local_jwt",
            "storage_provider": "supabase_storage" if use_supa else "local_filesystem",
            "ai_provider": "google_gemini" if self.is_gemini_configured else "local_heuristic_demo",
            "gemini_configured": self.is_gemini_configured,
            "supabase_configured": use_supa,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
