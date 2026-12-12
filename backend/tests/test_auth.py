from datetime import timedelta

import jwt

from app.config import get_settings
from app.utils.security import create_access_token, hash_password, verify_password
from tests.conftest import GOOD


def H(t):
    return {"Authorization": f"Bearer {t}"}


# ---------- registration ----------
def test_register_success_hashes_password(client, users):
    r = client.post("/auth/register", json=GOOD)
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "priya@college.edu" and "password" not in str(body).lower().replace("password.", "")
    assert "hashed_password" not in body["user"]
    doc = users.find_one({"email": "priya@college.edu"})
    assert doc["hashed_password"] != GOOD["password"] and doc["hashed_password"].startswith("$2")
    assert doc["preferred_language"] == "en" and doc["created_at"] and doc["updated_at"]


def test_register_duplicate_email_case_insensitive(client, registered):
    r = client.post("/auth/register", json={**GOOD, "email": "PRIYA@College.edu"})
    assert r.status_code == 409


def test_register_invalid_email(client):
    assert client.post("/auth/register", json={**GOOD, "email": "not-an-email"}).status_code == 422


def test_register_weak_password(client):
    for pw in ["short1", "onlyletters", "12345678"]:
        r = client.post("/auth/register", json={**GOOD, "password": pw, "confirm_password": pw})
        assert r.status_code == 422, pw


def test_register_password_mismatch(client):
    assert client.post("/auth/register", json={**GOOD, "confirm_password": "Different123"}).status_code == 422


def test_register_missing_name(client):
    assert client.post("/auth/register", json={**GOOD, "full_name": " "}).status_code == 422


def test_unique_email_index(users):
    from pymongo.errors import DuplicateKeyError
    import pytest
    users.insert_one({"email": "a@b.co"})
    with pytest.raises(DuplicateKeyError):
        users.insert_one({"email": "a@b.co"})


# ---------- login ----------
def test_login_success(client, registered):
    r = client.post("/auth/login", json={"email": registered["email"], "password": registered["password"]})
    assert r.status_code == 200
    b = r.json()
    assert b["token_type"] == "bearer" and b["access_token"] and b["expires_in"] == 3600
    assert b["user"]["full_name"] == "Priya Raman"


def test_login_wrong_password_and_unknown_email_look_identical(client, registered):
    a = client.post("/auth/login", json={"email": registered["email"], "password": "Wrong12345"})
    b = client.post("/auth/login", json={"email": "nobody@college.edu", "password": "Wrong12345"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_login_email_is_case_insensitive(client, registered):
    assert client.post("/auth/login", json={"email": "PRIYA@college.edu", "password": registered["password"]}).status_code == 200


# ---------- JWT ----------
def test_valid_jwt_contents(client, token):
    s = get_settings()
    p = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])
    assert p["sub"] and p["exp"] > p["iat"]


def test_me_authenticated(client, token):
    r = client.get("/auth/me", headers=H(token))
    assert r.status_code == 200
    assert r.json()["email"] == "priya@college.edu" and r.json()["preferred_language"] == "en"


def test_me_missing_token(client):
    assert client.get("/auth/me").status_code == 401


def test_me_invalid_token(client):
    assert client.get("/auth/me", headers=H("garbage.token.value")).status_code == 401


def test_me_wrong_signature(client, registered, token):
    s = get_settings()
    sub = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])["sub"]
    forged = jwt.encode({"sub": sub, "exp": 9999999999}, "another-secret-another-secret-123456", algorithm="HS256")
    assert client.get("/auth/me", headers=H(forged)).status_code == 401


def test_me_alg_none_rejected(client, token):
    s = get_settings()
    sub = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])["sub"]
    forged = jwt.encode({"sub": sub, "exp": 9999999999}, None, algorithm="none")
    assert client.get("/auth/me", headers=H(forged)).status_code == 401


def test_me_expired_token(client, token):
    s = get_settings()
    sub = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algorithm])["sub"]
    expired = create_access_token(sub, expires_delta=timedelta(minutes=-5))
    assert client.get("/auth/me", headers=H(expired)).status_code == 401


def test_me_token_for_deleted_user(client, token, users):
    users.delete_many({})
    assert client.get("/auth/me", headers=H(token)).status_code == 401


# ---------- logout ----------
def test_logout_requires_valid_token(client, token):
    assert client.post("/auth/logout").status_code == 401
    assert client.post("/auth/logout", headers=H(token)).status_code == 200


# ---------- helpers ----------
def test_password_hash_roundtrip():
    h = hash_password("Sturdy123")
    assert verify_password("Sturdy123", h) and not verify_password("sturdy123", h)
    assert not verify_password("x", "not-a-hash")


# ---------- database not configured ----------
def test_503_when_database_not_configured():
    from fastapi.testclient import TestClient
    from main import app
    app.dependency_overrides.clear()  # use the real dependency; MONGODB_URI is empty in tests
    with TestClient(app) as c:
        assert c.post("/auth/register", json=GOOD).status_code == 503
        assert c.post("/auth/login", json={"email": GOOD["email"], "password": GOOD["password"]}).status_code == 503


def test_validation_errors_do_not_echo_the_password(client):
    r = client.post("/auth/register", json={**GOOD, "password": "abc", "confirm_password": "abc"})
    assert r.status_code == 422 and "abc" not in r.text.replace("abcdef", "") and "input" not in r.text
