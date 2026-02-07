"""Health check endpoints."""

import shutil
import subprocess

from fastapi import APIRouter

from ..core import get_settings
from ..models import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check API and Blender availability."""
    settings = get_settings()

    # Check if Blender is available
    blender_available = shutil.which(settings.blender_executable) is not None

    if blender_available:
        try:
            result = subprocess.run(
                [settings.blender_executable, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            blender_available = result.returncode == 0
        except Exception:
            blender_available = False

    return HealthResponse(
        status="ok",
        version=settings.version,
        blender_available=blender_available,
    )
