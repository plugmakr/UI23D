"""Blender geometry generation orchestration."""

import json
import logging
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from ..core import get_settings
from ..models import GenerateRequest
from .job_store import get_job_store

logger = logging.getLogger(__name__)


async def trigger_generation(
    job_id: str,
    device_spec: dict,
    image_path: str,
    request: GenerateRequest,
) -> None:
    """Trigger Blender geometry generation."""
    job_store = get_job_store()
    settings = get_settings()
    
    try:
        # Setup output directory
        output_dir = settings.output_dir / job_id
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Write spec to temp file
        spec_path = output_dir / "device_spec.json"
        with open(spec_path, "w") as f:
            json.dump(device_spec, f, indent=2)
        
        # Copy UI texture
        texture_path = output_dir / "ui_texture.png"
        shutil.copy(image_path, texture_path)
        
        job_store.update_job(
            job_id,
            progress=10,
            current_stage="Generating 3D geometry",
            updated_at=datetime.utcnow(),
        )
        
        # Build Blender command
        script_path = Path(settings.blender_scripts_dir).resolve() / "generate.py"
        
        cmd = [
            settings.blender_executable,
            "--background",
            "--python", str(script_path),
            "--",
            "--spec", str(spec_path),
            "--ui-texture", str(texture_path),
            "--output-dir", str(output_dir),
            "--scene-preset", request.scene_preset,
        ]
        
        if request.render_turntable:
            cmd.append("--render-turntable")
        if request.render_stills:
            cmd.append("--render-stills")
        if request.export_usdz:
            cmd.append("--export-usdz")
        
        # Execute Blender
        job_store.update_job(
            job_id,
            progress=20,
            current_stage="Running Blender",
            updated_at=datetime.utcnow(),
        )
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=settings.blender_timeout_seconds,
            cwd=str(settings.blender_scripts_dir.parent),
        )
        
        if result.returncode != 0:
            logger.error(f"Blender failed: {result.stderr}")
            job_store.update_job(
                job_id,
                status="failed",
                error=f"Blender generation failed: {result.stderr[:500]}",
                updated_at=datetime.utcnow(),
            )
            return
        
        # Check outputs
        outputs = {}
        
        glb_path = output_dir / "model.glb"
        if glb_path.exists():
            outputs["glb"] = f"/api/job/{job_id}/download/model.glb"
        
        usdz_path = output_dir / "model.usdz"
        if usdz_path.exists():
            outputs["usdz"] = f"/api/job/{job_id}/download/model.usdz"
        
        turntable_path = output_dir / "turntable.mp4"
        if turntable_path.exists():
            outputs["turntable_mp4"] = f"/api/job/{job_id}/download/turntable.mp4"
        
        # Collect still images
        stills = list(output_dir.glob("still_*.png"))
        if stills:
            outputs["stills"] = [
                f"/api/job/{job_id}/download/{s.name}" for s in sorted(stills)
            ]
        
        # Update job as completed
        job_store.update_job(
            job_id,
            status="completed",
            progress=100,
            current_stage="Complete",
            outputs=outputs,
            completed_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        
        logger.info(f"Generation completed for job {job_id}")
        
    except subprocess.TimeoutExpired:
        job_store.update_job(
            job_id,
            status="failed",
            error="Generation timed out",
            updated_at=datetime.utcnow(),
        )
    except Exception as e:
        logger.exception(f"Generation failed for job {job_id}")
        job_store.update_job(
            job_id,
            status="failed",
            error=str(e),
            updated_at=datetime.utcnow(),
        )
