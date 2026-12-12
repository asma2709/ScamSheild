"""Async client for Adaption AI AutoScientist REST API (/api/v1/autoscientist)."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any, Optional

import httpx

from app.config import Settings, get_settings
from app.schemas.adaption import AdaptionArtifactResponse, AdaptionRunResponse, AdaptionTrainRequest
from app.services.exceptions import ServiceError

logger = logging.getLogger("scamshield.adaption")

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
DEFAULT_ARTIFACTS_DIR = Path(__file__).resolve().parents[3] / "ml" / "saved_models" / "adaption"


class AdaptionConfigError(ServiceError):
    status_code = 503


class AdaptionAuthError(ServiceError):
    status_code = 502


class AdaptionNotFoundError(ServiceError):
    status_code = 404


class AdaptionUpstreamError(ServiceError):
    status_code = 502


class AdaptionTimeoutError(ServiceError):
    status_code = 504


def _normalize_api_base(url: str) -> str:
    base = url.strip().rstrip("/")
    if not base:
        return "https://api.prod.adaptionlabs.ai/api/v1"
    if not base.endswith("/api/v1"):
        return f"{base}/api/v1"
    return base


def _validate_identifier(value: str, field: str = "run_id") -> str:
    cleaned = value.strip()
    if not _SAFE_ID_RE.match(cleaned):
        raise ServiceError(f"Invalid {field} format.")
    return cleaned


class AdaptionService:
    """Handles authenticated requests to Adaption Labs AutoScientist API."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
        artifacts_dir: Path = DEFAULT_ARTIFACTS_DIR,
    ) -> None:
        self.settings = settings or get_settings()
        self.transport = transport
        self.artifacts_dir = artifacts_dir

    def _require_configured(self) -> None:
        if not self.settings.adaption_configured:
            raise AdaptionConfigError("Adaption API is not configured on the server (missing ADAPTION_API_KEY).")

    def _client(self) -> httpx.AsyncClient:
        self._require_configured()
        return httpx.AsyncClient(
            base_url=_normalize_api_base(self.settings.adaption_api_base_url),
            headers={
                "Authorization": f"Bearer {self.settings.adaption_api_key}",
                "Accept": "application/json",
            },
            timeout=self.settings.adaption_timeout_seconds,
            transport=self.transport,
        )

    @staticmethod
    def _parse_json(resp: httpx.Response) -> dict[str, Any]:
        try:
            data = resp.json()
        except ValueError as exc:
            raise AdaptionUpstreamError("Adaption API returned non-JSON response.") from exc
        if not isinstance(data, dict):
            raise AdaptionUpstreamError("Adaption API returned an unexpected JSON structure.")
        return data

    @staticmethod
    def _raise_for_upstream(resp: httpx.Response, context: str) -> None:
        if resp.status_code in (401, 403):
            logger.warning("Adaption API rejected credentials during %s (HTTP %d)", context, resp.status_code)
            raise AdaptionAuthError("Adaption API authentication failed. Check ADAPTION_API_KEY.")
        if resp.status_code == 404:
            raise AdaptionNotFoundError(f"Adaption resource not found during {context}.")
        if resp.status_code >= 400:
            logger.warning("Adaption API error during %s: HTTP %d", context, resp.status_code)
            raise AdaptionUpstreamError(f"Adaption API returned HTTP {resp.status_code} during {context}.")

    @staticmethod
    def _to_run_response(data: dict[str, Any], fallback_dataset_id: Optional[str] = None) -> AdaptionRunResponse:
        run_id = data.get("id") or data.get("run_id") or data.get("experiment_id")
        status_val = data.get("status") or data.get("state")
        if not isinstance(run_id, str) or not run_id or not isinstance(status_val, str) or not status_val:
            raise AdaptionUpstreamError("Adaption API response is missing required run 'id' or 'status' fields.")
        return AdaptionRunResponse(
            run_id=run_id,
            status=status_val,
            dataset_id=data.get("dataset_id") or fallback_dataset_id,
            model=data.get("model"),
            best_win_rate=data.get("best_win_rate"),
            raw=data,
        )

    async def start_training(self, req: AdaptionTrainRequest) -> AdaptionRunResponse:
        """Start an AutoScientist training run for the configured/provided dataset_id (training data only)."""
        dataset_id = _validate_identifier(req.dataset_id or self.settings.adaption_dataset_id, "dataset_id")
        payload: dict[str, Any] = {"dataset_id": dataset_id}
        model_name = req.model or self.settings.adaption_model_name or None
        if model_name:
            payload["model"] = model_name
        if req.training_method:
            payload["training_method"] = req.training_method
        if req.max_iterations is not None:
            payload["max_iterations"] = req.max_iterations
        if req.target_win_rate is not None:
            payload["target_win_rate"] = req.target_win_rate

        logger.info("Starting Adaption AutoScientist run for dataset_id=%s", dataset_id)
        try:
            async with self._client() as client:
                resp = await client.post("/autoscientist", json=payload)
        except httpx.TimeoutException as exc:
            raise AdaptionTimeoutError("Adaption API timed out while starting AutoScientist run.") from exc
        except httpx.RequestError as exc:
            raise AdaptionUpstreamError("Could not reach Adaption API.") from exc

        self._raise_for_upstream(resp, "start_training")
        data = self._parse_json(resp)
        return self._to_run_response(data, fallback_dataset_id=dataset_id)

    async def get_status(self, run_id: str) -> AdaptionRunResponse:
        """Poll AutoScientist run status by run_id."""
        safe_id = _validate_identifier(run_id, "run_id")
        try:
            async with self._client() as client:
                resp = await client.get(f"/autoscientist/{safe_id}")
        except httpx.TimeoutException as exc:
            raise AdaptionTimeoutError("Adaption API timed out while checking run status.") from exc
        except httpx.RequestError as exc:
            raise AdaptionUpstreamError("Could not reach Adaption API.") from exc

        self._raise_for_upstream(resp, "get_status")
        data = self._parse_json(resp)
        return self._to_run_response(data)

    async def download_artifact(self, run_id: str) -> AdaptionArtifactResponse:
        """Download trained AutoScientist artifact archive to ml/saved_models/adaption/."""
        safe_id = _validate_identifier(run_id, "run_id")
        logger.info("Downloading Adaption AutoScientist artifact for run_id=%s", safe_id)
        try:
            async with self._client() as client:
                resp = await client.get(f"/autoscientist/{safe_id}/download")
        except httpx.TimeoutException as exc:
            raise AdaptionTimeoutError("Adaption API timed out while downloading artifact.") from exc
        except httpx.RequestError as exc:
            raise AdaptionUpstreamError("Could not reach Adaption API.") from exc

        self._raise_for_upstream(resp, "download_artifact")
        if not resp.content:
            raise AdaptionUpstreamError("Adaption API returned an empty artifact response.")

        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        out_path = self.artifacts_dir / f"{safe_id}.tar.gz"
        out_path.write_bytes(resp.content)

        return AdaptionArtifactResponse(
            run_id=safe_id,
            saved_path=str(out_path),
            size_bytes=len(resp.content),
            compatible_with_sklearn_pipeline=False,
            note=(
                "Downloaded AutoScientist artifact archive (.tar.gz). "
                "This is an LLM/checkpoint artifact and is NOT drop-in compatible with ScamShield's "
                "scikit-learn TF-IDF + LinearSVC (.joblib) inference pipeline without an LLM runtime."
            ),
        )
