"""Application settings loaded from environment variables (.env supported)."""
import os
import re
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env first, then project-root .env (existing variables are never overridden).
_BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(_BACKEND_DIR / ".env")
load_dotenv(_BACKEND_DIR.parent / ".env")


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


class Settings:
    def __init__(self) -> None:
        self.app_name: str = "ScamShield AI"
        self.app_version: str = "0.4.0"
        self.environment: str = os.getenv("ENVIRONMENT", "development")
        self.mongodb_uri: str = os.getenv("MONGODB_URI", "").strip()
        self.database_name: str = os.getenv("DATABASE_NAME", "scamshield_ai").strip()
        # Phase 4: how long PyMongo waits to find a server before failing (milliseconds).
        self.mongodb_timeout_ms: int = max(100, _int_env("MONGODB_TIMEOUT_MS", 5000))
        self.jwt_secret: str = os.getenv("JWT_SECRET", "").strip()
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256").strip()
        self.access_token_expire_minutes: int = _int_env("ACCESS_TOKEN_EXPIRE_MINUTES", 60)
        self.frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173").strip()
        # Adaption AI AutoScientist settings (optional; secrets stay in .env only)
        self.adaption_api_key: str = os.getenv("ADAPTION_API_KEY", "").strip()
        self.adaption_model_name: str = os.getenv("ADAPTION_MODEL_NAME", "").strip()
        raw_adaption_url = (
            os.getenv("ADAPTION_API_BASE_URL", "").strip()
            or os.getenv("ADAPTION_BASE_URL", "").strip()
            or "https://api.prod.adaptionlabs.ai/api/v1"
        )
        self.adaption_api_base_url: str = raw_adaption_url.rstrip("/")
        self.adaption_dataset_id: str = os.getenv("ADAPTION_DATASET_ID", "").strip()
        self.adaption_timeout_seconds: float = float(max(5, _int_env("ADAPTION_TIMEOUT_SECONDS", 30)))

    @property
    def cors_origins(self) -> list[str]:
        origins = {u.strip().rstrip("/") for u in self.frontend_url.split(",") if u.strip()}
        origins.update({"http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"})
        return sorted(origins)

    @property
    def adaption_configured(self) -> bool:
        return bool(self.adaption_api_key) and "<" not in self.adaption_api_key

    @property
    def jwt_configured(self) -> bool:
        return len(self.jwt_secret) >= 32 and "<" not in self.jwt_secret

    @property
    def mongodb_configured(self) -> bool:
        return bool(self.mongodb_uri) and "<" not in self.mongodb_uri

    @property
    def database_name_error(self) -> str | None:
        """Return a readable problem with DATABASE_NAME, or None when it is valid for MongoDB."""
        name = self.database_name
        if not name:
            return "DATABASE_NAME is empty."
        if len(name.encode("utf-8")) > 63:
            return "DATABASE_NAME must be at most 63 bytes."
        if _INVALID_DB_NAME_CHARS.search(name):
            return "DATABASE_NAME contains characters MongoDB does not allow (space, . / \\ \" $ * < > : | ?)."
        return None

    @property
    def mongodb_config_error(self) -> str | None:
        """Explain what is wrong with the MongoDB settings (never includes the URI itself), or None."""
        if not self.mongodb_configured:
            return "MONGODB_URI is not set. Copy .env.example to .env and add your Atlas URI."
        if not self.mongodb_uri.startswith(("mongodb://", "mongodb+srv://")):
            return "MONGODB_URI must start with mongodb:// or mongodb+srv://."
        return self.database_name_error


_INVALID_DB_NAME_CHARS = re.compile(r'[\s./\\"$*<>:|?]')


@lru_cache
def get_settings() -> Settings:
    return Settings()
