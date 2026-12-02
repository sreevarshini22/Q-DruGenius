"""Environment-driven settings for the Q-DruGenius FastAPI backend."""

import os
from pathlib import Path
from typing import List, Optional

from config.settings import BASE_DIR


def get_cors_origins() -> List[str]:
    """Return allowed CORS origins from QDG_CORS_ORIGINS or local Vite defaults."""
    raw = os.getenv(
        "QDG_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
    )
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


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
