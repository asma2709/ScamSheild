"""Reusable FastAPI dependencies: database access and JWT-protected current user."""
import logging

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.database.mongodb import DatabaseNotConfiguredError, get_db, get_users_collection
from app.services import user_service
from app.utils.security import TokenError, decode_access_token

logger = logging.getLogger("scamshield.auth")
_bearer = HTTPBearer(auto_error=False)

_UNAUTH = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated. Please log in again.",
                        headers={"WWW-Authenticate": "Bearer"})


def users_collection() -> Collection:
    """Dependency so tests can swap in an isolated collection."""
    try:
        return get_users_collection()
    except DatabaseNotConfiguredError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The database is not configured on the server.")
    except PyMongoError:
        logger.exception("Could not open the users collection")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The database is temporarily unavailable. Please try again.")


def database() -> Database:
    """Dependency returning the shared database (Phase 4). Tests override it with an in-memory database."""
    try:
        return get_db()
    except DatabaseNotConfiguredError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The database is not configured on the server.")
    except PyMongoError:
        logger.exception("Could not open the database")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The database is temporarily unavailable. Please try again.")


def get_current_user(creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
                     users: Collection = Depends(users_collection)) -> dict:
    """Require a valid Bearer JWT and return the matching user document."""
    if creds is None or creds.scheme.lower() != "bearer":
        raise _UNAUTH
    try:
        user_id = decode_access_token(creds.credentials)
    except TokenError:
        raise _UNAUTH
    try:
        user = user_service.find_by_id(users, user_id)
    except PyMongoError:
        logger.exception("Database error while loading the current user")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The database is temporarily unavailable. Please try again.")
    if user is None:
        raise _UNAUTH
    return user
