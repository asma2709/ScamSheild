from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class RootResponse(BaseModel):
    name: str
    version: str
    message: str


class HealthResponse(BaseModel):
    status: Literal["ok"]
    message: str
    service: str
    version: str
    environment: str
    timestamp: datetime


class DatabaseHealth(BaseModel):
    status: Literal["connected", "not_configured", "error"]
    database: Optional[str] = None
    detail: Optional[str] = None
    # Phase 4 additions (only filled when connected)
    latency_ms: Optional[float] = None
    collections_ready: Optional[bool] = None
    missing_collections: Optional[list[str]] = None
    checked_at: Optional[datetime] = None
