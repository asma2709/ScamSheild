"""Test isolation: an in-memory mongomock collection replaces MongoDB, so no real data is touched."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
# Test-only secret, set before settings are first read. Never a real secret.
os.environ["JWT_SECRET"] = "test-secret-only-for-unit-tests-0123456789abcdef"
os.environ["MONGODB_URI"] = ""
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"

import mongomock  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.database.indexes import ensure_indexes  # noqa: E402
from app.routes.deps import database, users_collection  # noqa: E402
from main import app  # noqa: E402

get_settings.cache_clear()


@pytest.fixture()
def db():
    """A fresh in-memory database per test, with every Phase 4 collection and index."""
    d = mongomock.MongoClient()["scamshield_test"]
    ensure_indexes(d)
    return d


@pytest.fixture()
def users(db):
    return db["users"]


@pytest.fixture()
def client(db, users):
    app.dependency_overrides[users_collection] = lambda: users
    app.dependency_overrides[database] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


GOOD = {"full_name": "Priya Raman", "email": "priya@college.edu", "password": "Sturdy123", "confirm_password": "Sturdy123"}


@pytest.fixture()
def registered(client):
    assert client.post("/auth/register", json=GOOD).status_code == 201
    return GOOD


@pytest.fixture()
def token(client, registered):
    r = client.post("/auth/login", json={"email": registered["email"], "password": registered["password"]})
    return r.json()["access_token"]


OTHER = {"full_name": "Arun Kumar", "email": "arun@college.edu", "password": "Another123", "confirm_password": "Another123"}


@pytest.fixture()
def other_token(client):
    """A second, unrelated student (for ownership tests)."""
    assert client.post("/auth/register", json=OTHER).status_code == 201
    return client.post("/auth/login", json={"email": OTHER["email"], "password": OTHER["password"]}).json()["access_token"]
