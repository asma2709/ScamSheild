"""Student profile, preferences, password change, and account deletion endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.database import collections as C
from app.routes.deps import database, get_current_user
from app.schemas.analysis import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    ProfileUpdateRequest,
    UserPreferences,
    UserProfilePublic,
)
from app.schemas.auth import MessageResponse, _check_password_strength
from app.services.user_service import _aware
from app.utils.db_helpers import to_object_id, utc_now
from app.utils.security import hash_password, verify_password

router = APIRouter(prefix="/profile", tags=["Profile"])


def _to_profile_public(doc: dict) -> UserProfilePublic:
    prefs = doc.get("preferences") or {}
    return UserProfilePublic(
        id=str(doc["_id"]),
        full_name=doc["full_name"],
        email=doc["email"],
        preferred_language=doc.get("preferred_language", "en"),
        institution=doc.get("institution", ""),
        course=doc.get("course", ""),
        year_of_study=doc.get("year_of_study", ""),
        preferences=UserPreferences(**prefs) if isinstance(prefs, dict) else UserPreferences(),
        created_at=_aware(doc["created_at"]),
        updated_at=_aware(doc["updated_at"]),
    )


@router.get("", response_model=UserProfilePublic)
def get_profile(user: dict = Depends(get_current_user)) -> UserProfilePublic:
    return _to_profile_public(user)


@router.put("", response_model=UserProfilePublic)
def update_profile(
    body: ProfileUpdateRequest,
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> UserProfilePublic:
    uid = to_object_id(user["_id"], "user_id")
    updates: dict = {"updated_at": utc_now()}
    if body.full_name is not None:
        cleaned = " ".join(body.full_name.split())
        if len(cleaned) < 2:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Name must be at least 2 characters.")
        updates["full_name"] = cleaned
    if body.preferred_language is not None:
        updates["preferred_language"] = body.preferred_language
    if body.institution is not None:
        updates["institution"] = body.institution.strip()
    if body.course is not None:
        updates["course"] = body.course.strip()
    if body.year_of_study is not None:
        updates["year_of_study"] = body.year_of_study.strip()
    if body.preferences is not None:
        updates["preferences"] = body.preferences.model_dump()

    db[C.USERS].update_one({"_id": uid}, {"$set": updates})
    updated = db[C.USERS].find_one({"_id": uid})
    return _to_profile_public(updated)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    body: ChangePasswordRequest,
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> MessageResponse:
    if not verify_password(body.current_password, user.get("hashed_password", "")):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect.")
    if body.new_password != body.confirm_password:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "New passwords do not match.")
    try:
        _check_password_strength(body.new_password)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc

    uid = to_object_id(user["_id"], "user_id")
    db[C.USERS].update_one(
        {"_id": uid},
        {"$set": {"hashed_password": hash_password(body.new_password), "updated_at": utc_now()}},
    )
    return MessageResponse(message="Password updated successfully.")


@router.delete("", response_model=MessageResponse)
def delete_account(
    body: DeleteAccountRequest,
    user: dict = Depends(get_current_user),
    db: Database = Depends(database),
) -> MessageResponse:
    if body.confirm_text != "DELETE":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, 'Type "DELETE" to confirm account removal.')
    uid = to_object_id(user["_id"], "user_id")
    db[C.SAVED_REPORTS].delete_many({"user_id": uid})
    db[C.ANALYSIS_RESULTS].delete_many({"user_id": uid})
    db[C.UPLOADED_DOCUMENTS].delete_many({"user_id": uid})
    db[C.OPPORTUNITIES].delete_many({"user_id": uid})
    db[C.USERS].delete_one({"_id": uid})
    return MessageResponse(message="Your account and all associated records have been deleted.")
