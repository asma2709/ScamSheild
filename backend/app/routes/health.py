"""Root and health-check endpoints."""
from datetime import datetime, timezone

from fastapi import APIRouter

from app.config import get_settings
from app.database.mongodb import check_connection
from app.schemas.health import DatabaseHealth, HealthResponse, RootResponse

router = APIRouter(tags=["Health"])


@router.get("/", response_model=RootResponse)
def root() -> RootResponse:
    s = get_settings()
    return RootResponse(name=s.app_name, version=s.app_version, message="ScamShield AI backend is running. See /docs for the API reference.")


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Confirms the API process is up. Does not contact the database."""
    s = get_settings()
    return HealthResponse(status="ok", message="Backend is running", service=s.app_name, version=s.app_version,
                          environment=s.environment, timestamp=datetime.now(timezone.utc))


@router.get("/health/db", response_model=DatabaseHealth)
def health_db() -> DatabaseHealth:
    """Pings MongoDB and reports the real connection state."""
    return DatabaseHealth(**check_connection())
