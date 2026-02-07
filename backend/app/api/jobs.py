"""Job management endpoints."""

import uuid
from datetime import datetime
from pathlib import Path
from typing import Annotated

import aiofiles
from fastapi import APIRouter, File, HTTPException, UploadFile, BackgroundTasks

from ..core import get_settings
from ..models import (
    DeviceSpec,
    ErrorResponse,
    GenerateRequest,
    JobCreate,
    JobProgress,
    JobResult,
    JobStatus,
    SpecUpdate,
)
from ..services.job_store import JobStore
from ..services.vision import analyze_image
from ..services.geometry import trigger_generation

router = APIRouter()

# In-memory job store (replace with Redis in production)
job_store = JobStore()


@router.post(
    "/upload",
    response_model=JobCreate,
    responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}},
)
async def upload_image(
    file: Annotated[UploadFile, File(description="UI image (PNG/JPG)")],
    background_tasks: BackgroundTasks,
) -> JobCreate:
    """Upload a UI image and start analysis."""
    settings = get_settings()

    # Validate file type
    if file.content_type not in ["image/png", "image/jpeg", "image/jpg"]:
        raise HTTPException(status_code=400, detail="Only PNG and JPG images are supported")

    # Validate file size
    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {settings.max_upload_size_mb}MB",
        )

    # Generate job ID
    job_id = str(uuid.uuid4())
    job_dir = settings.upload_dir / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    # Save original file
    ext = Path(file.filename).suffix if file.filename else ".png"
    image_path = job_dir / f"original{ext}"
    async with aiofiles.open(image_path, "wb") as f:
        await f.write(content)

    # Create job record
    now = datetime.utcnow()
    job_store.create_job(
        job_id=job_id,
        image_path=str(image_path),
        created_at=now,
    )

    # Start async analysis
    background_tasks.add_task(analyze_image, job_id, str(image_path))

    return JobCreate(job_id=job_id, status=JobStatus.PENDING, created_at=now)


@router.get(
    "/job/{job_id}",
    response_model=JobProgress,
    responses={404: {"model": ErrorResponse}},
)
async def get_job_status(job_id: str) -> JobProgress:
    """Get job status and progress."""
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobProgress(
        job_id=job_id,
        status=job["status"],
        progress=job.get("progress", 0),
        current_stage=job.get("current_stage"),
        error=job.get("error"),
        created_at=job["created_at"],
        updated_at=job.get("updated_at", job["created_at"]),
    )


@router.get(
    "/job/{job_id}/spec",
    response_model=DeviceSpec,
    responses={404: {"model": ErrorResponse}},
)
async def get_device_spec(job_id: str) -> DeviceSpec:
    """Get the DeviceSpec for a job."""
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if "device_spec" not in job:
        raise HTTPException(status_code=400, detail="DeviceSpec not yet generated")

    return DeviceSpec(**job["device_spec"])


@router.post(
    "/job/{job_id}/spec",
    response_model=DeviceSpec,
    responses={404: {"model": ErrorResponse}},
)
async def update_device_spec(job_id: str, spec_update: SpecUpdate) -> DeviceSpec:
    """Update the DeviceSpec for a job."""
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job_store.update_job(
        job_id,
        device_spec=spec_update.device_spec.model_dump(),
        updated_at=datetime.utcnow(),
    )

    return spec_update.device_spec


@router.post(
    "/job/{job_id}/generate",
    response_model=JobProgress,
    responses={404: {"model": ErrorResponse}, 400: {"model": ErrorResponse}},
)
async def generate_model(
    job_id: str,
    request: GenerateRequest,
    background_tasks: BackgroundTasks,
) -> JobProgress:
    """Trigger 3D model generation."""
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if "device_spec" not in job:
        raise HTTPException(status_code=400, detail="DeviceSpec not yet generated")

    if job["status"] in [JobStatus.GENERATING, JobStatus.RENDERING]:
        raise HTTPException(status_code=400, detail="Generation already in progress")

    # Update status
    now = datetime.utcnow()
    job_store.update_job(
        job_id,
        status=JobStatus.GENERATING,
        progress=0,
        current_stage="Starting generation",
        updated_at=now,
    )

    # Start async generation
    background_tasks.add_task(
        trigger_generation,
        job_id,
        job["device_spec"],
        job["image_path"],
        request,
    )

    return JobProgress(
        job_id=job_id,
        status=JobStatus.GENERATING,
        progress=0,
        current_stage="Starting generation",
        created_at=job["created_at"],
        updated_at=now,
    )


@router.get(
    "/job/{job_id}/result",
    response_model=JobResult,
    responses={404: {"model": ErrorResponse}},
)
async def get_job_result(job_id: str) -> JobResult:
    """Get job result with download links."""
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobResult(
        job_id=job_id,
        status=job["status"],
        device_spec=DeviceSpec(**job["device_spec"]) if "device_spec" in job else None,
        outputs=job.get("outputs", {}),
        created_at=job["created_at"],
        completed_at=job.get("completed_at"),
    )
