"""LIVE MongoDB tests. Skipped unless MONGODB_TEST_URI is set.

They use a throw-away database named scamshield_test_<random> (never DATABASE_NAME) and drop it
afterwards, so real student data is never read, modified or deleted.

    MONGODB_TEST_URI="mongodb+srv://..." pytest -m live -v
"""
import os
import uuid

import pytest
from bson import ObjectId

from app.database import collections as C
from app.database.indexes import ensure_indexes
from app.schemas.opportunity import OpportunityCreate
from app.services import user_service
from app.services.exceptions import DuplicateRecordError, RecordNotFoundError
from app.services.opportunity_service import OpportunityService
from app.utils.security import hash_password, verify_password

pytestmark = pytest.mark.live
LIVE_URI = os.getenv("MONGODB_TEST_URI", "").strip()


@pytest.fixture(scope="module")
def live_db():
    if not LIVE_URI:
        pytest.skip("MONGODB_TEST_URI is not set; live MongoDB tests skipped.")
    from pymongo import MongoClient
    client = MongoClient(LIVE_URI, serverSelectionTimeoutMS=8000)
    name = f"scamshield_test_{uuid.uuid4().hex[:10]}"
    assert name != os.getenv("DATABASE_NAME", "scamshield_ai")
    client.admin.command("ping")
    db = client[name]
    yield db
    client.drop_database(name)
    client.close()


def test_live_ping_and_indexes(live_db):
    report = ensure_indexes(live_db)
    assert report["problems"] == []
    assert set(C.ALL_COLLECTIONS) <= set(live_db.list_collection_names())
    again = ensure_indexes(live_db)
    assert again["created"] == [] and len(again["existing"]) == len(C.INDEXES)


def test_live_user_registration_and_duplicate_email(live_db):
    users = live_db[C.USERS]
    doc = user_service.create_user(users, "Live Test", "live-test@example.com", hash_password("LiveTest123"))
    assert verify_password("LiveTest123", user_service.find_by_email(users, "live-test@example.com")["hashed_password"])
    with pytest.raises(user_service.DuplicateEmailError):
        user_service.create_user(users, "Again", "live-test@example.com", hash_password("LiveTest123"))
    assert user_service.find_by_id(users, str(doc["_id"]))["email"] == "live-test@example.com"


def test_live_opportunity_crud_and_ownership(live_db):
    svc = OpportunityService(live_db)
    a, b = ObjectId(), ObjectId()
    data = OpportunityCreate(opportunity_type="Job", opportunity_title="Live test role",
                             description="Live database test record, deleted with the test database.")
    created = svc.create(a, data)
    with pytest.raises(DuplicateRecordError):
        svc.create(a, data)
    with pytest.raises(RecordNotFoundError):
        svc.get(b, created["_id"])
    assert svc.list(a)[1] == 1 and svc.list(b)[1] == 0
    assert svc.delete(a, created["_id"])["opportunities"] == 1
