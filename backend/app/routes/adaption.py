"""Authenticated FastAPI routes for Adaption AI AutoScientist integration."""
from fastapi import APIRouter, Depends

from app.routes.deps import get_current_user
from app.schemas.adaption import AdaptionArtifactResponse, AdaptionRunResponse, AdaptionTrainRequest
from app.services.adaption_service import AdaptionService

router = APIRouter(prefix="/ml/adaption", tags=["ML Adaption AutoScientist"])


def get_adaption_service() -> AdaptionService:
    return AdaptionService()


@router.post("/train", response_model=AdaptionRunResponse)
async def start_adaption_training(
    body: AdaptionTrainRequest,
    _: dict = Depends(get_current_user),
    svc: AdaptionService = Depends(get_adaption_service),
) -> AdaptionRunResponse:
    """Start an AutoScientist training run on the configured Adaptive Data dataset."""
    return await svc.start_training(body)


@router.get("/status/{run_id}", response_model=AdaptionRunResponse)
async def get_adaption_status(
    run_id: str,
    _: dict = Depends(get_current_user),
    svc: AdaptionService = Depends(get_adaption_service),
) -> AdaptionRunResponse:
    """Retrieve the current status of an AutoScientist training run."""
    return await svc.get_status(run_id)


@router.get("/model/{run_id}", response_model=AdaptionArtifactResponse)
async def download_adaption_model(
    run_id: str,
    _: dict = Depends(get_current_user),
    svc: AdaptionService = Depends(get_adaption_service),
) -> AdaptionArtifactResponse:
    """Download the trained AutoScientist artifact archive when available."""
    return await svc.download_artifact(run_id)
