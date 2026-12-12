"""MongoDB Atlas connection management using PyMongo.

One `MongoClient` is shared by the whole process (PyMongo pools connections internally),
created lazily and only reported as "connected" after a successful `ping`.
Credentials are read from the environment only and never logged or returned.

Phase 4 additions: configuration validation, `init_database()` (start-up check + idempotent
collection/index setup), `get_db()` and `get_collection()` for the service layer, and a richer
`check_connection()` used by GET /health/db.
"""
import logging
import threading
import time
from datetime import datetime, timezone
from typing import Optional

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import ConfigurationError, OperationFailure, PyMongoError

from app.config import get_settings
from app.database.collections import ALL_COLLECTIONS
from app.database.indexes import ensure_indexes

logger = logging.getLogger("scamshield.database")

_client: Optional[MongoClient] = None
_lock = threading.Lock()


class DatabaseNotConfiguredError(RuntimeError):
    """Raised when MONGODB_URI / DATABASE_NAME are missing, placeholders or invalid."""


def get_client() -> MongoClient:
    global _client
    settings = get_settings()
    problem = settings.mongodb_config_error
    if problem:
        raise DatabaseNotConfiguredError(problem)
    if _client is None:
        with _lock:
            if _client is None:
                _client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
                                      connectTimeoutMS=settings.mongodb_timeout_ms, appname="ScamShieldAI",
                                      tz_aware=False)
    return _client


def get_database() -> Database:
    return get_client()[get_settings().database_name]


_indexes_ready = False
_all_indexes_ready = False


def get_users_collection() -> Collection:
    """Return the `users` collection (reuses the shared client) and make sure the unique email index exists."""
    global _indexes_ready
    users = get_database()["users"]
    if not _indexes_ready:
        users.create_index("email", unique=True, name="uniq_email")
        _indexes_ready = True
    return users


def get_db() -> Database:
    """Return the shared database, making sure all Phase 4 collections and indexes exist (once per process)."""
    global _all_indexes_ready
    db = get_database()
    if not _all_indexes_ready:
        ensure_indexes(db)
        _all_indexes_ready = True
    return db


def get_collection(name: str) -> Collection:
    if name not in ALL_COLLECTIONS:
        raise ValueError(f"Unknown collection: {name}")
    return get_db()[name]


def _error_status(exc: Exception) -> dict:
    """Map a PyMongo exception to a safe, readable status (no URI, host or credentials)."""
    if isinstance(exc, OperationFailure):
        logger.error("MongoDB authentication/operation failed: %s", exc.code)
        return {"status": "error", "detail": "Authentication or permission error. Check the username, password and database user roles."}
    if isinstance(exc, ConfigurationError):
        logger.error("MongoDB URI is invalid or its host could not be resolved.")
        return {"status": "error", "detail": "MONGODB_URI is invalid or its cluster hostname could not be resolved. Check the URI and your internet connection."}
    logger.error("MongoDB connection failed: %s", type(exc).__name__)
    return {"status": "error", "detail": "Could not reach MongoDB. Check network access (IP allowlist) in Atlas."}


def check_connection() -> dict:
    """Ping MongoDB and return a status dict. Never raises and never includes credentials."""
    settings = get_settings()
    checked_at = datetime.now(timezone.utc)
    problem = settings.mongodb_config_error
    if problem:
        return {"status": "not_configured", "detail": problem, "checked_at": checked_at}
    try:
        started = time.perf_counter()
        get_client().admin.command("ping")
        latency_ms = round((time.perf_counter() - started) * 1000, 1)
        db = get_database()
        present = set(db.list_collection_names())
        missing = [c for c in ALL_COLLECTIONS if c not in present]
        return {"status": "connected", "database": settings.database_name, "latency_ms": latency_ms,
                "collections_ready": not missing, "missing_collections": missing, "checked_at": checked_at}
    except PyMongoError as exc:
        return {**_error_status(exc), "checked_at": checked_at}


def init_database() -> dict:
    """Start-up hook: validate settings, ping, then create missing collections/indexes.

    Never raises, so the API (and GET /health) still starts when Atlas is down or not configured;
    database routes then return 503 and GET /health/db explains why.
    """
    global _all_indexes_ready
    settings = get_settings()
    problem = settings.mongodb_config_error
    if problem:
        logger.warning("MongoDB not configured: %s Database features will return 503.", problem)
        return {"status": "not_configured", "detail": problem}
    try:
        get_client().admin.command("ping")
        report = ensure_indexes(get_database())
        _all_indexes_ready = True
        logger.info("MongoDB connected (database '%s'); indexes created: %d, already present: %d, problems: %d",
                    settings.database_name, len(report["created"]), len(report["existing"]), len(report["problems"]))
        return {"status": "connected", "indexes": report}
    except PyMongoError as exc:
        status = _error_status(exc)
        logger.warning("MongoDB not available at start-up; will retry on first request. %s", status["detail"])
        return status


def close_connection() -> None:
    global _client, _indexes_ready, _all_indexes_ready
    if _client is not None:
        _client.close()
        _client = None
    _indexes_ready = False
    _all_indexes_ready = False
