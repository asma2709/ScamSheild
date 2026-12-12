"""Phase 4 database tests (MOCKED: in-memory mongomock, plus real PyMongo against a closed local port).

No test here talks to MongoDB Atlas or touches real student data. Live tests are in test_live_mongodb.py.
"""
from datetime import datetime

import mongomock
import pytest
from bson import ObjectId
from pydantic import ValidationError
from pymongo.errors import ServerSelectionTimeoutError

from app.config import get_settings
from app.database import collections as C
from app.database import mongodb
from app.database.indexes import ensure_indexes
from app.schemas.records import AnalysisResultCreate, SavedReportCreate, UploadedDocumentCreate
from app.services.analysis_service import AnalysisService
from app.services.document_service import DocumentService
from app.services.exceptions import DuplicateRecordError, InvalidObjectIdError, RecordNotFoundError
from app.services.opportunity_service import OpportunityService
from app.services.report_service import ReportService
from app.services.repository import UserOwnedRepository
from app.utils.db_helpers import serialize, to_object_id

SECRET_USER, SECRET_PW = "scamshielduser", "SuperSecretPw987"


def H(t):
    return {"Authorization": f"Bearer {t}"}


def me(client, token):
    return client.get("/auth/me", headers=H(token)).json()["id"]


OPP = {"opportunity_type": "internship", "opportunity_title": "  Data   Science Intern ", "company_name": "Acme Labs",
       "description": "Paid remote internship. Pay a registration fee of Rs 2000 to confirm your slot.",
       "application_url": "https://acme-labs.example.com/apply", "recruiter_email": "HR@Acme-Labs.example.com",
       "source_type": "text"}

# Clearly labelled TEST FIXTURE values used only to exercise storage. Not a prediction.
FAKE_ANALYSIS = {"risk_score": 50.0, "risk_level": "Medium", "prediction": "uncertain",
                 "suspicious_indicators": ["test-indicator"], "explanation": "test fixture, not a model output",
                 "model_version": "test-0"}


@pytest.fixture()
def env(monkeypatch):
    """Change database settings for one test, then restore them and drop the shared client."""
    def apply(**values):
        for k, v in values.items():
            monkeypatch.setenv(k, v)
        get_settings.cache_clear()
        mongodb.close_connection()
        return get_settings()
    yield apply
    monkeypatch.undo()
    get_settings.cache_clear()
    mongodb.close_connection()


class _FakeAdmin:
    def command(self, name):
        assert name == "ping"
        return {"ok": 1}


class _FakeClient:
    admin = _FakeAdmin()


# =====================================================================
# Connection management and configuration
# =====================================================================
def test_not_configured_when_uri_missing(env):
    env(MONGODB_URI="")
    status = mongodb.check_connection()
    assert status["status"] == "not_configured" and "MONGODB_URI" in status["detail"]
    with pytest.raises(mongodb.DatabaseNotConfiguredError):
        mongodb.get_client()


def test_placeholder_uri_is_not_configured(env):
    env(MONGODB_URI="mongodb+srv://<username>:<password>@<cluster-host>/")
    assert mongodb.check_connection()["status"] == "not_configured"


@pytest.mark.parametrize("uri", ["http://example.com", "localhost:27017", f"{SECRET_USER}:{SECRET_PW}@host"])
def test_invalid_uri_scheme(env, uri):
    env(MONGODB_URI=uri)
    status = mongodb.check_connection()
    assert status["status"] == "not_configured" and "mongodb://" in status["detail"]
    assert SECRET_PW not in str(status) and SECRET_USER not in str(status)


@pytest.mark.parametrize("name", ["", "bad name", "bad.name", "bad/name", "x" * 64, 'a"b', "a$b"])
def test_invalid_database_name(env, name):
    env(MONGODB_URI="mongodb://127.0.0.1:27017", DATABASE_NAME=name)
    status = mongodb.check_connection()
    assert status["status"] == "not_configured" and "DATABASE_NAME" in status["detail"]
    with pytest.raises(mongodb.DatabaseNotConfiguredError):
        mongodb.get_db()


def test_valid_database_name_accepted(env):
    s = env(MONGODB_URI="mongodb://127.0.0.1:27017", DATABASE_NAME="scamshield_ai-test")
    assert s.mongodb_config_error is None


def test_single_shared_client(env):
    env(MONGODB_URI="mongodb://127.0.0.1:27017")  # MongoClient connects lazily, so nothing is contacted
    first = mongodb.get_client()
    assert mongodb.get_client() is first and mongodb.get_database().client is first
    mongodb.close_connection()
    assert mongodb.get_client() is not first


def test_connection_failure_is_reported_without_credentials(env):
    # Real PyMongo against a closed local port: fails fast, no network or Atlas involved.
    env(MONGODB_URI=f"mongodb://{SECRET_USER}:{SECRET_PW}@127.0.0.1:9/?directConnection=true", MONGODB_TIMEOUT_MS="300")
    status = mongodb.check_connection()
    assert status["status"] == "error" and "Could not reach MongoDB" in status["detail"]
    assert SECRET_PW not in str(status) and SECRET_USER not in str(status) and "127.0.0.1" not in str(status)


def test_init_database_never_raises(env):
    env(MONGODB_URI=f"mongodb://{SECRET_USER}:{SECRET_PW}@127.0.0.1:9/?directConnection=true", MONGODB_TIMEOUT_MS="300")
    status = mongodb.init_database()
    assert status["status"] == "error" and SECRET_PW not in str(status)
    env(MONGODB_URI="")
    assert mongodb.init_database()["status"] == "not_configured"


def test_init_database_creates_indexes_when_connected(env, monkeypatch):
    env(MONGODB_URI="mongodb://127.0.0.1:27017")
    fake_db = mongomock.MongoClient()["scamshield_test"]
    monkeypatch.setattr(mongodb, "get_client", lambda: _FakeClient())
    monkeypatch.setattr(mongodb, "get_database", lambda: fake_db)
    status = mongodb.init_database()
    assert status["status"] == "connected" and status["indexes"]["problems"] == []
    assert set(C.ALL_COLLECTIONS) <= set(fake_db.list_collection_names())


def test_get_collection_rejects_unknown_name():
    with pytest.raises(ValueError):
        mongodb.get_collection("not_a_collection")


# =====================================================================
# Health endpoints
# =====================================================================
def test_health_still_works(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_health_db_not_configured(client):
    r = client.get("/health/db")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "not_configured" and body["checked_at"]


def test_health_db_connected(client, env, monkeypatch):
    env(MONGODB_URI=f"mongodb://{SECRET_USER}:{SECRET_PW}@127.0.0.1:27017")
    fake_db = mongomock.MongoClient()["scamshield_test"]
    ensure_indexes(fake_db)
    monkeypatch.setattr(mongodb, "get_client", lambda: _FakeClient())
    monkeypatch.setattr(mongodb, "get_database", lambda: fake_db)
    body = client.get("/health/db").json()
    assert body["status"] == "connected" and body["collections_ready"] is True and body["missing_collections"] == []
    assert body["database"] == get_settings().database_name and isinstance(body["latency_ms"], float)
    assert SECRET_PW not in str(body) and SECRET_USER not in str(body)


def test_health_db_reports_missing_collections(client, env, monkeypatch):
    env(MONGODB_URI="mongodb://127.0.0.1:27017")
    empty_db = mongomock.MongoClient()["empty"]
    monkeypatch.setattr(mongodb, "get_client", lambda: _FakeClient())
    monkeypatch.setattr(mongodb, "get_database", lambda: empty_db)
    body = client.get("/health/db").json()
    assert body["status"] == "connected" and body["collections_ready"] is False
    assert set(body["missing_collections"]) == set(C.ALL_COLLECTIONS)


def test_health_db_error(client, env):
    env(MONGODB_URI=f"mongodb://{SECRET_USER}:{SECRET_PW}@127.0.0.1:9/?directConnection=true", MONGODB_TIMEOUT_MS="300")
    r = client.get("/health/db")
    assert r.status_code == 200 and r.json()["status"] == "error"
    assert SECRET_PW not in r.text and SECRET_USER not in r.text


# =====================================================================
# Collections and indexes
# =====================================================================
def test_all_collections_exist(db):
    assert set(C.ALL_COLLECTIONS) <= set(db.list_collection_names())


def test_all_indexes_exist_with_correct_uniqueness(db):
    for spec in C.INDEXES:
        info = db[spec.collection].index_information()
        assert spec.name in info, spec.name
        assert bool(info[spec.name].get("unique", False)) == spec.unique, spec.name


def test_ensure_indexes_is_idempotent(db):
    before = {c: len(db[c].index_information()) for c in C.ALL_COLLECTIONS}
    report = ensure_indexes(db)
    assert report["created"] == [] and report["problems"] == []
    assert len(report["existing"]) == len(C.INDEXES)
    assert {c: len(db[c].index_information()) for c in C.ALL_COLLECTIONS} == before


def test_existing_index_with_other_name_is_not_duplicated():
    d = mongomock.MongoClient()["legacy"]
    d["users"].create_index("email", unique=True, name="email_custom_name")
    report = ensure_indexes(d)
    email_indexes = [n for n, i in d["users"].index_information().items() if [tuple(k) for k in i["key"]] == [("email", 1)]]
    assert email_indexes == ["email_custom_name"] and "users.uniq_email" in report["existing"]


def test_index_option_conflict_is_reported_not_raised():
    d = mongomock.MongoClient()["legacy"]
    d[C.SAVED_REPORTS].create_index([("user_id", 1), ("analysis_id", 1)], name="not_unique")
    report = ensure_indexes(d)
    assert any("saved_reports.not_unique" in p for p in report["problems"])


def test_index_creation_problem_is_reported_not_raised(monkeypatch):
    # e.g. existing duplicate emails block a new unique index: ensure_indexes must report it and carry on.
    from pymongo.errors import OperationFailure
    d = mongomock.MongoClient()["dupes"]
    real = mongomock.Collection.create_index

    def failing(self, keys, **kw):
        if self.name == C.USERS:
            raise OperationFailure("E11000 duplicate key", code=11000)
        return real(self, keys, **kw)
    monkeypatch.setattr(mongomock.Collection, "create_index", failing)
    report = ensure_indexes(d)
    assert any(p.startswith("users.uniq_email") and "11000" in p for p in report["problems"])
    assert "opportunities.user_id_created_at" in report["created"]  # other indexes still created


# =====================================================================
# ObjectId handling and helpers
# =====================================================================
@pytest.mark.parametrize("bad", ["abc", "", None, 123, "z" * 24, "0" * 23, "0" * 25, b"123456789012"])
def test_invalid_object_ids_rejected(bad):
    with pytest.raises(InvalidObjectIdError):
        to_object_id(bad)


def test_valid_object_id_conversion():
    oid = ObjectId()
    assert to_object_id(str(oid)) == oid and to_object_id(oid) is oid


def test_serialize_converts_ids_and_dates():
    oid, uid = ObjectId(), ObjectId()
    out = serialize({"_id": oid, "user_id": uid, "when": datetime(2026, 1, 1), "nested": {"ref": uid}, "refs": [uid]})
    assert out["id"] == str(oid) and out["user_id"] == str(uid) and "_id" not in out
    assert out["when"].tzinfo is not None and out["nested"]["ref"] == str(uid) and out["refs"] == [str(uid)]


def test_list_limit_is_clamped(db):
    repo = UserOwnedRepository(db[C.OPPORTUNITIES], "Opportunity")
    uid = ObjectId()
    for i in range(3):
        repo.insert(uid, {"n": i, "fingerprint": str(i)})
    items, total = repo.list(uid, skip=-5, limit=10_000)
    assert total == 3 and len(items) == 3


# =====================================================================
# Opportunities API (CRUD, validation, ownership)
# =====================================================================
def test_opportunity_requires_authentication(client):
    assert client.post("/opportunities", json=OPP).status_code == 401
    assert client.get("/opportunities").status_code == 401


def test_create_opportunity(client, token, db):
    r = client.post("/opportunities", json=OPP, headers=H(token))
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["opportunity_type"] == "Internship" and b["opportunity_title"] == "Data Science Intern"
    assert b["recruiter_email"] == "hr@acme-labs.example.com" and b["user_id"] == me(client, token)
    assert b["created_at"] == b["updated_at"] and b["submitted_at"] and "fingerprint" not in b
    stored = db[C.OPPORTUNITIES].find_one({"_id": ObjectId(b["id"])})
    assert isinstance(stored["user_id"], ObjectId) and stored["fingerprint"]


@pytest.mark.parametrize("change", [
    {"opportunity_type": "Freelance"}, {"opportunity_type": ""}, {"opportunity_title": "x"},
    {"description": "too short"}, {"description": None}, {"application_url": "ftp://files.example.com"},
    {"application_url": "not a url"}, {"recruiter_email": "nope"}, {"source_type": "fax"},
    {"user_id": "000000000000000000000000"}, {"risk_score": 1},
])
def test_create_opportunity_validation(client, token, change):
    assert client.post("/opportunities", json={**OPP, **change}, headers=H(token)).status_code == 422


def test_missing_required_fields(client, token):
    for field in ("opportunity_type", "opportunity_title", "description"):
        body = {k: v for k, v in OPP.items() if k != field}
        assert client.post("/opportunities", json=body, headers=H(token)).status_code == 422, field


def test_optional_fields_can_be_blank(client, token):
    r = client.post("/opportunities", json={**OPP, "company_name": " ", "application_url": "", "recruiter_email": ""}, headers=H(token))
    assert r.status_code == 201
    b = r.json()
    assert b["company_name"] is None and b["application_url"] is None and b["recruiter_email"] is None


@pytest.mark.parametrize("t", ["Job", "job", "INTERNSHIP", "Hackathon"])
def test_supported_opportunity_types(client, token, t):
    r = client.post("/opportunities", json={**OPP, "opportunity_type": t}, headers=H(token))
    assert r.status_code == 201 and r.json()["opportunity_type"] in ("Job", "Internship", "Hackathon")


def test_duplicate_opportunity_rejected(client, token):
    assert client.post("/opportunities", json=OPP, headers=H(token)).status_code == 201
    same = {**OPP, "opportunity_title": "data science   INTERN"}  # same after normalising spaces and case
    r = client.post("/opportunities", json=same, headers=H(token))
    assert r.status_code == 409 and "already" in r.json()["detail"]


def test_same_opportunity_allowed_for_different_students(client, token, other_token):
    assert client.post("/opportunities", json=OPP, headers=H(token)).status_code == 201
    assert client.post("/opportunities", json=OPP, headers=H(other_token)).status_code == 201


def test_list_get_and_filter(client, token):
    for t in ("Job", "Internship", "Hackathon"):
        client.post("/opportunities", json={**OPP, "opportunity_type": t}, headers=H(token))
    r = client.get("/opportunities", params={"limit": 2}, headers=H(token)).json()
    assert r["total"] == 3 and len(r["items"]) == 2 and r["limit"] == 2
    assert len(client.get("/opportunities", params={"skip": 2}, headers=H(token)).json()["items"]) == 1
    jobs = client.get("/opportunities", params={"opportunity_type": "Job"}, headers=H(token)).json()
    assert jobs["total"] == 1 and jobs["items"][0]["opportunity_type"] == "Job"
    assert client.get("/opportunities", params={"opportunity_type": "Gig"}, headers=H(token)).status_code == 422
    one = r["items"][0]
    assert client.get(f"/opportunities/{one['id']}", headers=H(token)).json()["id"] == one["id"]


def test_invalid_and_missing_ids(client, token):
    assert client.get("/opportunities/not-an-id", headers=H(token)).status_code == 422
    assert client.get(f"/opportunities/{ObjectId()}", headers=H(token)).status_code == 404
    assert client.patch(f"/opportunities/{ObjectId()}", json={"company_name": "X"}, headers=H(token)).status_code == 404
    assert client.delete(f"/opportunities/{ObjectId()}", headers=H(token)).status_code == 404
    assert client.delete("/opportunities/123", headers=H(token)).status_code == 422


def test_update_opportunity(client, token):
    created = client.post("/opportunities", json=OPP, headers=H(token)).json()
    r = client.patch(f"/opportunities/{created['id']}", json={"company_name": "Acme Global", "opportunity_type": "job"}, headers=H(token))
    assert r.status_code == 200
    b = r.json()
    assert b["company_name"] == "Acme Global" and b["opportunity_type"] == "Job"
    assert b["description"] == created["description"] and b["created_at"] == created["created_at"]
    assert b["updated_at"] >= created["updated_at"]


@pytest.mark.parametrize("body", [{}, {"opportunity_title": None}, {"description": None}, {"opportunity_type": "Gig"}, {"user_id": str(ObjectId())}])
def test_update_validation(client, token, body):
    created = client.post("/opportunities", json=OPP, headers=H(token)).json()
    assert client.patch(f"/opportunities/{created['id']}", json=body, headers=H(token)).status_code == 422


def test_update_into_duplicate_rejected(client, token):
    client.post("/opportunities", json=OPP, headers=H(token))
    second = client.post("/opportunities", json={**OPP, "opportunity_title": "Another Role"}, headers=H(token)).json()
    r = client.patch(f"/opportunities/{second['id']}", json={"opportunity_title": OPP["opportunity_title"]}, headers=H(token))
    assert r.status_code == 409


def test_delete_opportunity_cascades(client, token, db):
    opp = client.post("/opportunities", json=OPP, headers=H(token)).json()
    uid = me(client, token)
    analysis = AnalysisService(db).create_analysis_result(uid, AnalysisResultCreate(opportunity_id=opp["id"], **FAKE_ANALYSIS))
    ReportService(db).create(uid, SavedReportCreate(analysis_id=str(analysis["_id"]), report_title="My report"))
    DocumentService(db).create(uid, UploadedDocumentCreate(opportunity_id=opp["id"], file_name="offer.pdf",
                                                           file_type="application/pdf", file_size=2048, storage_path="u/offer.pdf"))
    r = client.delete(f"/opportunities/{opp['id']}", headers=H(token))
    assert r.status_code == 200
    assert r.json()["deleted"] == {"opportunities": 1, "analysis_results": 1, "saved_reports": 1, "uploaded_documents": 1}
    assert client.get(f"/opportunities/{opp['id']}", headers=H(token)).status_code == 404
    for name in (C.ANALYSIS_RESULTS, C.SAVED_REPORTS, C.UPLOADED_DOCUMENTS):
        assert db[name].count_documents({}) == 0


def test_students_cannot_access_each_others_opportunities(client, token, other_token, db):
    mine = client.post("/opportunities", json=OPP, headers=H(token)).json()
    url = f"/opportunities/{mine['id']}"
    assert client.get(url, headers=H(other_token)).status_code == 404
    assert client.patch(url, json={"company_name": "Hacked"}, headers=H(other_token)).status_code == 404
    assert client.delete(url, headers=H(other_token)).status_code == 404
    assert client.get("/opportunities", headers=H(other_token)).json()["total"] == 0
    still = client.get(url, headers=H(token)).json()
    assert still["company_name"] == "Acme Labs" and db[C.OPPORTUNITIES].count_documents({}) == 1


# =====================================================================
# analysis_results, saved_reports, uploaded_documents (services + read APIs)
# =====================================================================
@pytest.fixture()
def seeded(client, token, other_token, db):
    """Student A has an opportunity, a stored test analysis, a saved report and a document; student B has nothing."""
    uid = me(client, token)
    opp = client.post("/opportunities", json=OPP, headers=H(token)).json()
    analysis = AnalysisService(db).create_analysis_result(uid, AnalysisResultCreate(opportunity_id=opp["id"], **FAKE_ANALYSIS))
    report = ReportService(db).create(uid, SavedReportCreate(analysis_id=str(analysis["_id"]), report_title="  Saved   check ",
                                                             report_data={"note": "test"}))
    doc = DocumentService(db).create(uid, UploadedDocumentCreate(opportunity_id=opp["id"], file_name="shot.png", file_type="image/png",
                                                                 file_size=1024, storage_path="uploads/shot.png"))
    return {"uid": uid, "other_uid": me(client, other_token), "opp": opp, "analysis": analysis, "report": report, "doc": doc}


def test_analysis_storage_and_reference(seeded, db):
    a = seeded["analysis"]
    assert a["opportunity_id"] == ObjectId(seeded["opp"]["id"]) and a["user_id"] == ObjectId(seeded["uid"])
    assert a["analyzed_at"] and a["model_version"] == "test-0"


def test_analysis_requires_own_opportunity(seeded, db):
    svc = AnalysisService(db)
    with pytest.raises(RecordNotFoundError):
        svc.create_analysis_result(seeded["other_uid"], AnalysisResultCreate(opportunity_id=seeded["opp"]["id"], **FAKE_ANALYSIS))
    with pytest.raises(RecordNotFoundError):
        svc.create_analysis_result(seeded["uid"], AnalysisResultCreate(opportunity_id=str(ObjectId()), **FAKE_ANALYSIS))


@pytest.mark.parametrize("change", [{"opportunity_id": "bad"}, {"risk_score": 101}, {"risk_score": -1}, {"risk_level": "Extreme"},
                                    {"prediction": "maybe"}, {"model_version": ""}, {"surprise": 1}])
def test_analysis_validation(change):
    with pytest.raises(ValidationError):
        AnalysisResultCreate(**{"opportunity_id": str(ObjectId()), **FAKE_ANALYSIS, **change})


def test_report_rules(seeded, db):
    svc = ReportService(db)
    assert seeded["report"]["report_title"] == "Saved check"
    with pytest.raises(DuplicateRecordError):
        svc.create(seeded["uid"], SavedReportCreate(analysis_id=str(seeded["analysis"]["_id"]), report_title="Again"))
    with pytest.raises(RecordNotFoundError):  # B cannot save A's analysis
        svc.create(seeded["other_uid"], SavedReportCreate(analysis_id=str(seeded["analysis"]["_id"]), report_title="Steal"))
    renamed = svc.rename(seeded["uid"], seeded["report"]["_id"], "Renamed")
    assert renamed["report_title"] == "Renamed" and renamed["updated_at"] >= renamed["created_at"]
    with pytest.raises(RecordNotFoundError):
        svc.rename(seeded["other_uid"], seeded["report"]["_id"], "Hijack")
    with pytest.raises(ValidationError):
        SavedReportCreate(analysis_id="123", report_title="x")


@pytest.mark.parametrize("change", [{"file_type": "application/zip"}, {"file_size": 0}, {"file_size": 10 * 1024 * 1024 + 1},
                                    {"file_name": "../evil.png"}, {"storage_path": "/etc/passwd"}, {"storage_path": "a/../../b"},
                                    {"storage_path": "C:/x"}, {"opportunity_id": "nope"}])
def test_document_validation(change):
    base = {"file_name": "a.png", "file_type": "image/png", "file_size": 10, "storage_path": "uploads/a.png"}
    with pytest.raises(ValidationError):
        UploadedDocumentCreate(**{**base, **change})


def test_document_needs_own_opportunity(seeded, db):
    with pytest.raises(RecordNotFoundError):
        DocumentService(db).create(seeded["other_uid"], UploadedDocumentCreate(opportunity_id=seeded["opp"]["id"], file_name="a.pdf",
                                                                               file_type="application/pdf", file_size=1, storage_path="a.pdf"))
    standalone = DocumentService(db).create(seeded["other_uid"], UploadedDocumentCreate(file_name="a.pdf", file_type="application/pdf",
                                                                                        file_size=1, storage_path="a.pdf"))
    assert standalone.get("opportunity_id") is None


def test_read_apis_return_own_records(client, token, seeded):
    a_id, r_id, d_id = str(seeded["analysis"]["_id"]), str(seeded["report"]["_id"]), str(seeded["doc"]["_id"])
    analyses = client.get("/analyses", headers=H(token)).json()
    assert analyses["total"] == 1 and analyses["items"][0]["id"] == a_id
    assert client.get("/analyses", params={"opportunity_id": seeded["opp"]["id"]}, headers=H(token)).json()["total"] == 1
    assert client.get("/analyses", params={"opportunity_id": "bad"}, headers=H(token)).status_code == 422
    assert client.get(f"/analyses/{a_id}", headers=H(token)).json()["risk_level"] == "Medium"
    assert client.get("/reports", headers=H(token)).json()["items"][0]["id"] == r_id
    assert client.get(f"/reports/{r_id}", headers=H(token)).json()["analysis_id"] == a_id
    assert client.get("/documents", headers=H(token)).json()["items"][0]["file_name"] == "shot.png"
    assert client.get(f"/documents/{d_id}", headers=H(token)).json()["file_size"] == 1024


def test_read_apis_hide_other_students_records(client, token, other_token, seeded):
    a_id, r_id, d_id = str(seeded["analysis"]["_id"]), str(seeded["report"]["_id"]), str(seeded["doc"]["_id"])
    for path in ("/analyses", "/reports", "/documents"):
        assert client.get(path, headers=H(other_token)).json()["total"] == 0
        assert client.get(path).status_code == 401
    assert client.get(f"/analyses/{a_id}", headers=H(other_token)).status_code == 404
    assert client.get(f"/reports/{r_id}", headers=H(other_token)).status_code == 404
    assert client.delete(f"/reports/{r_id}", headers=H(other_token)).status_code == 404
    assert client.get(f"/documents/{d_id}", headers=H(other_token)).status_code == 404
    assert client.delete(f"/documents/{d_id}", headers=H(other_token)).status_code == 404
    assert client.get(f"/reports/{r_id}", headers=H(token)).status_code == 200  # still there for its owner


def test_delete_report_and_document(client, token, seeded):
    r_id, d_id = str(seeded["report"]["_id"]), str(seeded["doc"]["_id"])
    assert client.delete(f"/reports/{r_id}", headers=H(token)).status_code == 200
    assert client.get(f"/reports/{r_id}", headers=H(token)).status_code == 404
    assert client.delete(f"/documents/{d_id}", headers=H(token)).status_code == 200
    assert client.delete(f"/documents/{d_id}", headers=H(token)).status_code == 404


def test_no_analysis_creation_endpoint(client, token):
    assert client.post("/analyses", json=FAKE_ANALYSIS, headers=H(token)).status_code == 405


# =====================================================================
# Database failures on the new routes
# =====================================================================
def test_routes_return_503_when_database_not_configured(client, token):
    from main import app
    from app.routes.deps import database
    app.dependency_overrides.pop(database)  # real dependency; MONGODB_URI is empty in tests
    r = client.get("/opportunities", headers=H(token))
    assert r.status_code == 503 and "not configured" in r.json()["detail"]


def test_routes_return_503_on_database_error(client, token, monkeypatch):
    def boom(*_a, **_k):
        raise ServerSelectionTimeoutError(f"mongodb://{SECRET_USER}:{SECRET_PW}@cluster0.example.net timed out")
    monkeypatch.setattr(OpportunityService, "create", boom)
    r = client.post("/opportunities", json=OPP, headers=H(token))
    assert r.status_code == 503 and SECRET_PW not in r.text and "cluster0" not in r.text
