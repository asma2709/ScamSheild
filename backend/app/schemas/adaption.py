"""Pydantic schemas for Adaption AI AutoScientist integration."""
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class AdaptionTrainRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: Optional[str] = Field(default=None, min_length=1, max_length=128)
    model: Optional[str] = Field(default=None, min_length=1, max_length=200)
    training_method: Optional[Literal["instruction", "alignment"]] = None
    max_iterations: Optional[int] = Field(default=None, ge=1, le=50)
    target_win_rate: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class AdaptionRunResponse(BaseModel):
    run_id: str
    status: str
    dataset_id: Optional[str] = None
    model: Optional[str] = None
    best_win_rate: Optional[float] = None
    raw: dict[str, Any] = Field(default_factory=dict)


class AdaptionArtifactResponse(BaseModel):
    run_id: str
    saved_path: str
    size_bytes: int
    compatible_with_sklearn_pipeline: bool = False
    note: str
