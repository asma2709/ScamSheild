"""Authentication endpoints: register, login, current user, logout."""
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.middleware.rate_limit import rate_limit_auth
from app.routes.deps import get_current_user, users_collection
from app.schemas.auth import LoginRequest, MessageResponse, RegisterRequest, RegisterResponse, TokenResponse, UserPublic
from app.services import user_service
from app.utils.security import DUMMY_HASH, create_access_token, hash_password, verify_password

logger = logging.getLogger("scamshield.auth")
router = APIRouter(prefix="/auth", tags=["Authentication"])

_DB_DOWN = HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The database is temporarily unavailable. Please try again.")


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit_auth)])
def register(body: RegisterRequest, users: Collection = Depends(users_collection)) -> RegisterResponse:
    try:
        if user_service.find_by_email(users, body.email):
            raise user_service.DuplicateEmailError(body.email)
        doc = user_service.create_user(users, body.full_name, body.email, hash_password(body.password))
    except user_service.DuplicateEmailError:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists. Try logging in instead.")
    except PyMongoError:
        logger.exception("Database error during registration")
        raise _DB_DOWN
    return RegisterResponse(message="Account created. You can now log in.", user=user_service.to_public(doc))


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(rate_limit_auth)])
def login(body: LoginRequest, users: Collection = Depends(users_collection)) -> TokenResponse:
    try:
        doc = user_service.find_by_email(users, body.email)
    except PyMongoError:
        logger.exception("Database error during login")
        raise _DB_DOWN
    # Always run one bcrypt check so response time does not reveal whether the email exists.
    ok = verify_password(body.password, doc["hashed_password"] if doc else DUMMY_HASH)
    if not doc or not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.", headers={"WWW-Authenticate": "Bearer"})
    try:
        token = create_access_token(str(doc["_id"]))
    except RuntimeError:
        logger.error("JWT_SECRET is not configured")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Sign-in is not configured on the server.")
    return TokenResponse(access_token=token, expires_in=get_settings().access_token_expire_minutes * 60, user=user_service.to_public(doc))


@router.get("/me", response_model=UserPublic)
def me(current: dict = Depends(get_current_user)) -> UserPublic:
    return user_service.to_public(current)


@router.post("/logout", response_model=MessageResponse)
def logout(_: dict = Depends(get_current_user)) -> MessageResponse:
    """Tokens are stateless, so the client discards its token; this endpoint verifies it and confirms.
    (A server-side token denylist is not implemented; tokens simply expire after ACCESS_TOKEN_EXPIRE_MINUTES.)"""
    return MessageResponse(message="Logged out.")
