"""Job and API response models."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from .device_spec import DeviceSpec


class JobStatus(str, Enum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    READY_FOR_EDIT = "ready_for_edit"
    GENERATING = "generating"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"


class JobCreate(BaseModel):
    """Response after image upload."""

    job_id: str
    status: JobStatus = JobStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)


class JobProgress(BaseModel):
    """Job progress information."""

    job_id: str
    status: JobStatus
    progress: float = Field(0, ge=0, le=100, description="Progress percentage")
    current_stage: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class JobResult(BaseModel):
    """Job completion result with download links."""

    job_id: str
    status: JobStatus
    device_spec: Optional[DeviceSpec] = None
    outputs: dict[str, str] = Field(
        default_factory=dict,
        description="Map of output type to download path (glb, usdz, turntable_mp4, stills)",
    )
    created_at: datetime
    completed_at: Optional[datetime] = None


class SpecUpdate(BaseModel):
    """Request to update a job's DeviceSpec."""

    device_spec: DeviceSpec


class GenerateRequest(BaseModel):
    """Request to trigger generation."""

    render_turntable: bool = True
    render_stills: bool = True
    export_usdz: bool = False
    scene_preset: str = "studio"


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str
    detail: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    version: str
    blender_available: bool
