"""Unit and route tests for Adaption AI AutoScientist integration (mocked HTTP transport)."""
from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.routes.adaption import get_adaption_service
from app.services.adaption_service import AdaptionService
from main import app


def _make_settings(**overrides) -> Settings:
    s = Settings()
    s.adaption_api_key = overrides.get("adaption_api_key", "pt_live_test_key_1234567890")
    s.adaption_model_name = overrides.get("adaption_model_name", "meta-llama/Llama-3-8b")
    s.adaption_api_base_url = overrides.get("adaption_api_base_url", "https://api.prod.adaptionlabs.ai/api/v1")
    s.adaption_dataset_id = overrides.get("adaption_dataset_id", "23b62c2a-7f3c-4976-8aa9-0a43d7f33a98")
    s.adaption_timeout_seconds = overrides.get("adaption_timeout_seconds", 10.0)
    return s


def test_adaption_endpoints_require_jwt(client):
    assert client.post("/ml/adaption/train", json={}).status_code == 401
    assert client.get("/ml/adaption/status/run_123").status_code == 401
    assert client.get("/ml/adaption/model/run_123").status_code == 401


def test_missing_api_key_returns_503(client, token):
    svc = AdaptionService(settings=_make_settings(adaption_api_key=""))
    app.dependency_overrides[get_adaption_service] = lambda: svc
    resp = client.post("/ml/adaption/train", json={}, headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 503
    assert "ADAPTION_API_KEY" in resp.json()["detail"]


def test_invalid_credentials_returns_502_without_exposing_key(client, token):
    secret_key = "pt_live_super_secret_should_never_leak"
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == f"Bearer {secret_key}"
        return httpx.Response(401, json={"detail": "Invalid API key"})

    svc = AdaptionService(
        settings=_make_settings(adaption_api_key=secret_key),
        transport=httpx.MockTransport(handler),
    )
    app.dependency_overrides[get_adaption_service] = lambda: svc
    resp = client.post("/ml/adaption/train", json={}, headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 502
    assert secret_key not in resp.text


def test_start_training_run_success(client, token):
    captured = {}
    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(201, json={
            "id": "run_abc123",
            "status": "pending",
            "dataset_id": "23b62c2a-7f3c-4976-8aa9-0a43d7f33a98",
            "model": "meta-llama/Llama-3-8b",
        })

    svc = AdaptionService(settings=_make_settings(), transport=httpx.MockTransport(handler))
    app.dependency_overrides[get_adaption_service] = lambda: svc
    resp = client.post(
        "/ml/adaption/train",
        json={"training_method": "instruction", "max_iterations": 3},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["run_id"] == "run_abc123"
    assert body["status"] == "pending"
    assert captured["method"] == "POST"
    assert captured["path"] == "/api/v1/autoscientist"
    assert captured["body"]["dataset_id"] == "23b62c2a-7f3c-4976-8aa9-0a43d7f33a98"


def test_status_polling_and_failed_run(client, token):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/run_ok"):
            return httpx.Response(200, json={"id": "run_ok", "status": "completed", "best_win_rate": 0.88})
        return httpx.Response(200, json={"id": "run_fail", "status": "failed", "error": "Training diverged"})

    svc = AdaptionService(settings=_make_settings(), transport=httpx.MockTransport(handler))
    app.dependency_overrides[get_adaption_service] = lambda: svc

    ok_resp = client.get("/ml/adaption/status/run_ok", headers={"Authorization": f"Bearer {token}"})
    assert ok_resp.status_code == 200
    assert ok_resp.json()["status"] == "completed"
    assert ok_resp.json()["best_win_rate"] == 0.88

    fail_resp = client.get("/ml/adaption/status/run_fail", headers={"Authorization": f"Bearer {token}"})
    assert fail_resp.status_code == 200
    assert fail_resp.json()["status"] == "failed"


def test_artifact_download_success(client, token, tmp_path: Path):
    fake_tar_gz = b"\x1f\x8b\x08\x00fake-adaption-checkpoint-bytes"
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/autoscientist/run_ok/download"
        return httpx.Response(200, content=fake_tar_gz)

    svc = AdaptionService(
        settings=_make_settings(),
        transport=httpx.MockTransport(handler),
        artifacts_dir=tmp_path / "adaption",
    )
    app.dependency_overrides[get_adaption_service] = lambda: svc
    resp = client.get("/ml/adaption/model/run_ok", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["run_id"] == "run_ok"
    assert data["size_bytes"] == len(fake_tar_gz)
    assert data["compatible_with_sklearn_pipeline"] is False
    assert (tmp_path / "adaption" / "run_ok.tar.gz").read_bytes() == fake_tar_gz


def test_api_timeout_returns_504(client, token):
    def handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out")

    svc = AdaptionService(settings=_make_settings(), transport=httpx.MockTransport(handler))
    app.dependency_overrides[get_adaption_service] = lambda: svc
    resp = client.get("/ml/adaption/status/run_123", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 504


def test_invalid_api_response_returns_502(client, token):
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-valid-json")

    svc = AdaptionService(settings=_make_settings(), transport=httpx.MockTransport(handler))
    app.dependency_overrides[get_adaption_service] = lambda: svc
    resp = client.get("/ml/adaption/status/run_123", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 502
