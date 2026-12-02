"""Environment-driven settings for the Q-DruGenius FastAPI backend."""

import os
from pathlib import Path
from typing import List, Optional

from config.settings import BASE_DIR

PRODUCTION_FRONTEND_ORIGINS: List[str] = [
    "https://q-dru-genius-hzgexlv99-korrapati-sreevarshinis-projects.vercel.app",
]

LOCAL_DEV_ORIGINS: List[str] = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]

DEFAULT_CORS_ORIGINS: List[str] = PRODUCTION_FRONTEND_ORIGINS + LOCAL_DEV_ORIGINS


def _normalize_origin(origin: str) -> str:
    return origin.strip().rstrip("/")


def get_cors_origins() -> List[str]:
    """Return explicit allowed CORS origins from QDG_CORS_ORIGINS merged safely with production defaults."""
    raw = os.getenv("QDG_CORS_ORIGINS", "").strip()
    configured = (
        [_normalize_origin(item) for item in raw.split(",") if _normalize_origin(item) and _normalize_origin(item) != "*"]
        if raw
        else list(DEFAULT_CORS_ORIGINS)
    )

    merged: List[str] = []
    for origin in [*configured, *PRODUCTION_FRONTEND_ORIGINS]:
        norm = _normalize_origin(origin)
        if norm and norm != "*" and norm not in merged:
            merged.append(norm)
    return merged


def get_max_upload_bytes() -> int:
    """Maximum CSV upload size in bytes (defaults to 25 MB)."""
    mb = int(os.getenv("QDG_MAX_UPLOAD_MB", "25"))
    return max(1, mb) * 1024 * 1024


def get_history_db_path() -> Optional[Path]:
    """Optional override path for SQLite history database via QDG_HISTORY_DB_PATH."""
    raw = os.getenv("QDG_HISTORY_DB_PATH", "").strip()
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = BASE_DIR / p
    return p
