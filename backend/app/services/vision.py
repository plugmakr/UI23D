"""AI Vision pipeline for UI image analysis."""

import base64
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx
from PIL import Image

from ..core import get_settings
from ..models import DeviceSpec, DeviceType, DEFAULT_DEVICE_SPEC
from .job_store import get_job_store

logger = logging.getLogger(__name__)

# System prompt for vision analysis
VISION_SYSTEM_PROMPT = """You are analyzing a UI screenshot of a software plugin, app, or device interface.

Your task is to extract a structured DeviceSpec JSON that describes the physical 3D device this UI would be displayed on.

Analyze:
1. Device type (VST plugin = desktop_plugin, hardware rack = rack_unit, guitar pedal = pedal, etc.)
2. Aspect ratio and dimensions (estimate realistic physical sizes in mm)
3. Visual style (dark/light, accent colors)
4. Control elements (knobs, sliders, buttons - estimate their positions as normalized 0-1 coordinates)
5. Material appearance (metallic, plastic, matte, glossy)

Return ONLY valid JSON matching this schema:
{
  "device_type": "desktop_plugin|rack_unit|pedal|tablet|mobile_app",
  "dimensions_mm": {"width": number, "height": number, "depth": number},
  "corner_radius_mm": number,
  "bevel_mm": number,
  "screen": {
    "inset_mm": number,
    "glass_thickness_mm": number,
    "roughness": number (0-1),
    "ior": number (1.0-2.5),
    "emissive_strength": number (0-5)
  },
  "chassis_material": {
    "base_color": "#hexcolor",
    "metallic": number (0-1),
    "roughness": number (0-1)
  },
  "controls": [
    {
      "type": "knob|slider|button|switch|display",
      "x_norm": number (0-1),
      "y_norm": number (0-1),
      "radius_mm": number (for knobs),
      "height_mm": number,
      "style": "encoder|pot|fader|push|toggle|led"
    }
  ],
  "lighting_style": "studio|cyber|dark",
  "accent_color": "#hexcolor",
  "options": {
    "rack_ears": boolean,
    "screws": boolean,
    "vents": boolean,
    "tilt_stand": boolean
  }
}

Be realistic with physical dimensions. A typical VST plugin display might be 400mm x 280mm.
Identify up to 10 major controls. Use positions relative to the UI (0,0 = top-left, 1,1 = bottom-right).
"""


def encode_image_base64(image_path: str) -> str:
    """Encode image to base64 for API."""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def get_image_dimensions(image_path: str) -> tuple[int, int]:
    """Get image width and height."""
    with Image.open(image_path) as img:
        return img.size


async def call_openai_vision(image_path: str) -> Optional[dict]:
    """Call OpenAI GPT-4o Vision API."""
    settings = get_settings()
    
    if not settings.openai_api_key:
        logger.warning("OpenAI API key not configured")
        return None
    
    image_b64 = encode_image_base64(image_path)
    ext = Path(image_path).suffix.lower()
    media_type = "image/png" if ext == ".png" else "image/jpeg"
    
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.vision_model,
                "messages": [
                    {"role": "system", "content": VISION_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Analyze this UI and generate a DeviceSpec JSON:"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{media_type};base64,{image_b64}",
                                },
                            },
                        ],
                    },
                ],
                "max_tokens": 2000,
                "temperature": 0.2,
            },
        )
        
        if response.status_code != 200:
            logger.error(f"OpenAI API error: {response.status_code} {response.text}")
            return None
        
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        
        # Extract JSON from response (handle markdown code blocks)
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        
        return json.loads(content.strip())


async def call_anthropic_vision(image_path: str) -> Optional[dict]:
    """Call Anthropic Claude Vision API."""
    settings = get_settings()
    
    if not settings.anthropic_api_key:
        logger.warning("Anthropic API key not configured")
        return None
    
    image_b64 = encode_image_base64(image_path)
    ext = Path(image_path).suffix.lower()
    media_type = "image/png" if ext == ".png" else "image/jpeg"
    
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.anthropic_api_key,
                "content-type": "application/json",
                "anthropic-version": "2023-06-01",
            },
            json={
                "model": "claude-3-5-sonnet-20241022",
                "max_tokens": 2000,
                "system": VISION_SYSTEM_PROMPT,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": media_type,
                                    "data": image_b64,
                                },
                            },
                            {
                                "type": "text",
                                "text": "Analyze this UI and generate a DeviceSpec JSON:",
                            },
                        ],
                    },
                ],
            },
        )
        
        if response.status_code != 200:
            logger.error(f"Anthropic API error: {response.status_code} {response.text}")
            return None
        
        data = response.json()
        content = data["content"][0]["text"]
        
        # Extract JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        
        return json.loads(content.strip())


async def call_gemini_vision(image_path: str) -> Optional[dict]:
    """Call Google Gemini Flash Vision API."""
    settings = get_settings()
    
    if not settings.gemini_api_key:
        logger.warning("Gemini API key not configured")
        return None
    
    image_b64 = encode_image_base64(image_path)
    ext = Path(image_path).suffix.lower()
    mime_type = "image/png" if ext == ".png" else "image/jpeg"
    
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{settings.vision_model}:generateContent",
            params={"key": settings.gemini_api_key},
            headers={"Content-Type": "application/json"},
            json={
                "contents": [
                    {
                        "parts": [
                            {"text": f"{VISION_SYSTEM_PROMPT}\n\nAnalyze this UI and generate a DeviceSpec JSON:"},
                            {
                                "inline_data": {
                                    "mime_type": mime_type,
                                    "data": image_b64,
                                }
                            },
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.2,
                    "maxOutputTokens": 2000,
                },
            },
        )
        
        if response.status_code != 200:
            logger.error(f"Gemini API error: {response.status_code} {response.text}")
            return None
        
        data = response.json()
        
        # Extract text from Gemini response
        try:
            content = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to parse Gemini response: {e}")
            return None
        
        # Extract JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        
        return json.loads(content.strip())


def generate_fallback_spec(image_path: str) -> dict:
    """Generate default spec based on image dimensions."""
    width, height = get_image_dimensions(image_path)
    aspect = width / height
    
    # Estimate physical dimensions based on typical UI sizes
    if aspect > 1.5:  # Wide - likely a rack or desktop plugin
        phys_width = 420
        phys_height = int(420 / aspect)
        device_type = "desktop_plugin"
    elif aspect < 0.7:  # Tall - likely mobile
        phys_height = 180
        phys_width = int(180 * aspect)
        device_type = "mobile_app"
    else:  # Square-ish - could be pedal or tablet
        phys_width = 300
        phys_height = int(300 / aspect)
        device_type = "tablet"
    
    spec = DEFAULT_DEVICE_SPEC.model_copy()
    spec.device_type = DeviceType(device_type)
    spec.dimensions_mm.width = phys_width
    spec.dimensions_mm.height = phys_height
    
    return spec.model_dump()


async def analyze_image(job_id: str, image_path: str) -> None:
    """Analyze UI image and generate DeviceSpec."""
    job_store = get_job_store()
    settings = get_settings()
    
    try:
        # Update status
        job_store.update_job(
            job_id,
            status="analyzing",
            progress=10,
            current_stage="Analyzing UI image",
            updated_at=datetime.utcnow(),
        )
        
        # Validate image
        try:
            width, height = get_image_dimensions(image_path)
            if width < 100 or height < 100:
                raise ValueError("Image too small (minimum 100x100)")
            if width > 8000 or height > 8000:
                raise ValueError("Image too large (maximum 8000x8000)")
        except Exception as e:
            job_store.update_job(
                job_id,
                status="failed",
                error=f"Image validation failed: {e}",
                updated_at=datetime.utcnow(),
            )
            return
        
        job_store.update_job(
            job_id,
            progress=30,
            current_stage="Calling vision API",
            updated_at=datetime.utcnow(),
        )
        
        # Try vision APIs
        spec_dict = None
        
        if settings.vision_provider == "openai":
            spec_dict = await call_openai_vision(image_path)
        elif settings.vision_provider == "anthropic":
            spec_dict = await call_anthropic_vision(image_path)
        elif settings.vision_provider == "gemini":
            spec_dict = await call_gemini_vision(image_path)
        
        # Fallback to default if API fails
        if spec_dict is None:
            logger.warning(f"Vision API failed for job {job_id}, using fallback spec")
            spec_dict = generate_fallback_spec(image_path)
        
        # Validate spec
        try:
            spec = DeviceSpec(**spec_dict)
            spec_dict = spec.model_dump()
        except Exception as e:
            logger.warning(f"Spec validation failed: {e}, using fallback")
            spec_dict = generate_fallback_spec(image_path)
        
        # Update job with spec
        job_store.update_job(
            job_id,
            status="ready_for_edit",
            progress=100,
            current_stage="Ready for editing",
            device_spec=spec_dict,
            updated_at=datetime.utcnow(),
        )
        
    except Exception as e:
        logger.exception(f"Analysis failed for job {job_id}")
        job_store.update_job(
            job_id,
            status="failed",
            error=str(e),
            updated_at=datetime.utcnow(),
        )
