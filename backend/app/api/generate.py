"""API endpoints for UI generation and image editing."""

import io
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..core import get_settings
from ..services.image_gen import (
    generate_ui_image,
    crop_image,
    resize_image,
    adjust_image,
    remove_background,
    save_generated_image,
)
from ..services.job_store import get_job_store
from ..services.vision import analyze_image

router = APIRouter(tags=["generate"])


class GenerateUIRequest(BaseModel):
    """Request to generate a UI image."""
    prompt: str
    style: str = "modern"  # modern, retro, minimal, neon, industrial
    width: int = 1024
    height: int = 768


class GenerateUIResponse(BaseModel):
    """Response from UI generation."""
    success: bool
    job_id: Optional[str] = None
    image_url: Optional[str] = None
    error: Optional[str] = None


class CropRequest(BaseModel):
    """Request to crop an image."""
    job_id: str
    left: int
    top: int
    right: int
    bottom: int


class ResizeRequest(BaseModel):
    """Request to resize an image."""
    job_id: str
    width: int
    height: int


class AdjustRequest(BaseModel):
    """Request to adjust image properties."""
    job_id: str
    brightness: float = 1.0
    contrast: float = 1.0
    saturation: float = 1.0


class RemoveBgRequest(BaseModel):
    """Request to remove background."""
    job_id: str


class EditResponse(BaseModel):
    """Response from image editing."""
    success: bool
    image_url: Optional[str] = None
    error: Optional[str] = None


@router.post("/generate-ui", response_model=GenerateUIResponse)
async def generate_ui(request: GenerateUIRequest):
    """Generate a UI image from a text prompt.
    
    This uses AI image generation (DALL-E 3) to create a UI design
    that can then be used as input for 3D model generation.
    """
    settings = get_settings()
    
    # Validate dimensions
    valid_sizes = [(1024, 1024), (1792, 1024), (1024, 1792)]
    size = (request.width, request.height)
    if size not in valid_sizes:
        # Default to closest valid size
        request.width = 1024
        request.height = 1024
    
    try:
        # Generate image
        image_bytes = await generate_ui_image(
            prompt=request.prompt,
            style=request.style,
            width=request.width,
            height=request.height,
        )
        
        if image_bytes is None:
            return GenerateUIResponse(
                success=False,
                error="Image generation failed. Please check API keys are configured.",
            )
        
        # Create a job for this generated image
        job_id = str(uuid.uuid4())
        job_store = get_job_store()
        
        job_store.create_job(job_id, image_path="")  # Will be set after save
        
        # Save the image
        filepath = await save_generated_image(image_bytes, job_id)
        
        # Update job with image path
        job_store.update_job(
            job_id,
            image_path=str(filepath),
            status="pending",
            updated_at=datetime.utcnow(),
        )
        
        # Automatically start analysis
        await analyze_image(job_id, str(filepath))
        
        return GenerateUIResponse(
            success=True,
            job_id=job_id,
            image_url=f"/api/job/{job_id}/image",
        )
        
    except Exception as e:
        return GenerateUIResponse(
            success=False,
            error=str(e),
        )


@router.post("/edit/crop", response_model=EditResponse)
async def edit_crop(request: CropRequest):
    """Crop an image to specified bounds."""
    job_store = get_job_store()
    job = job_store.get_job(request.job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    image_path = job.get("image_path")
    if not image_path:
        raise HTTPException(status_code=400, detail="No image associated with job")
    
    try:
        with open(image_path, "rb") as f:
            original_bytes = f.read()
        
        cropped_bytes = crop_image(
            original_bytes,
            request.left,
            request.top,
            request.right,
            request.bottom,
        )
        
        # Save cropped image
        with open(image_path, "wb") as f:
            f.write(cropped_bytes)
        
        return EditResponse(
            success=True,
            image_url=f"/api/job/{request.job_id}/image",
        )
        
    except Exception as e:
        return EditResponse(success=False, error=str(e))


@router.post("/edit/resize", response_model=EditResponse)
async def edit_resize(request: ResizeRequest):
    """Resize an image to specified dimensions."""
    job_store = get_job_store()
    job = job_store.get_job(request.job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    image_path = job.get("image_path")
    if not image_path:
        raise HTTPException(status_code=400, detail="No image associated with job")
    
    try:
        with open(image_path, "rb") as f:
            original_bytes = f.read()
        
        resized_bytes = resize_image(
            original_bytes,
            request.width,
            request.height,
        )
        
        # Save resized image
        with open(image_path, "wb") as f:
            f.write(resized_bytes)
        
        return EditResponse(
            success=True,
            image_url=f"/api/job/{request.job_id}/image",
        )
        
    except Exception as e:
        return EditResponse(success=False, error=str(e))


@router.post("/edit/adjust", response_model=EditResponse)
async def edit_adjust(request: AdjustRequest):
    """Adjust image brightness, contrast, and saturation."""
    job_store = get_job_store()
    job = job_store.get_job(request.job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    image_path = job.get("image_path")
    if not image_path:
        raise HTTPException(status_code=400, detail="No image associated with job")
    
    try:
        with open(image_path, "rb") as f:
            original_bytes = f.read()
        
        adjusted_bytes = adjust_image(
            original_bytes,
            brightness=request.brightness,
            contrast=request.contrast,
            saturation=request.saturation,
        )
        
        # Save adjusted image
        with open(image_path, "wb") as f:
            f.write(adjusted_bytes)
        
        return EditResponse(
            success=True,
            image_url=f"/api/job/{request.job_id}/image",
        )
        
    except Exception as e:
        return EditResponse(success=False, error=str(e))


@router.post("/edit/remove-bg", response_model=EditResponse)
async def edit_remove_bg(request: RemoveBgRequest):
    """Remove background from image."""
    job_store = get_job_store()
    job = job_store.get_job(request.job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    image_path = job.get("image_path")
    if not image_path:
        raise HTTPException(status_code=400, detail="No image associated with job")
    
    try:
        with open(image_path, "rb") as f:
            original_bytes = f.read()
        
        result_bytes = await remove_background(original_bytes)
        
        # Save result
        with open(image_path, "wb") as f:
            f.write(result_bytes)
        
        return EditResponse(
            success=True,
            image_url=f"/api/job/{request.job_id}/image",
        )
        
    except Exception as e:
        return EditResponse(success=False, error=str(e))


@router.post("/edit/reanalyze")
async def reanalyze_image(job_id: str):
    """Re-run AI analysis on the current image.
    
    Use this after making edits to update the DeviceSpec.
    """
    job_store = get_job_store()
    job = job_store.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    image_path = job.get("image_path")
    if not image_path:
        raise HTTPException(status_code=400, detail="No image associated with job")
    
    # Reset job status and re-analyze
    job_store.update_job(
        job_id,
        status="pending",
        progress=0,
        current_stage=None,
        updated_at=datetime.utcnow(),
    )
    
    await analyze_image(job_id, image_path)
    
    return {"success": True, "job_id": job_id}
