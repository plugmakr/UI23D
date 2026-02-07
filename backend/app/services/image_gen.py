"""AI Image generation service for UI creation."""

import base64
import io
import json
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx
from PIL import Image

from ..core import get_settings

logger = logging.getLogger(__name__)


async def generate_ui_image(
    prompt: str,
    style: str = "modern",
    width: int = 1024,
    height: int = 768,
) -> Optional[bytes]:
    """Generate a UI image using AI image generation.
    
    Args:
        prompt: Description of the UI to generate
        style: Visual style (modern, retro, minimal, neon, industrial)
        width: Output width
        height: Output height
        
    Returns:
        PNG image bytes or None if generation failed
    """
    settings = get_settings()
    
    # Build the full prompt with style guidance
    style_prompts = {
        "modern": "sleek, modern, minimalist UI design with subtle gradients and rounded corners",
        "retro": "vintage, retro analog style with wood textures and VU meters",
        "minimal": "ultra-minimal, clean UI with monochrome colors and precise typography",
        "neon": "cyberpunk, neon-lit interface with glowing elements and dark background",
        "industrial": "industrial, rugged hardware look with metal textures and LED indicators",
    }
    
    style_guidance = style_prompts.get(style, style_prompts["modern"])
    
    full_prompt = f"""Professional UI design for audio software plugin or electronic device interface.
    
{prompt}

Style: {style_guidance}

Requirements:
- Clean, production-ready design
- High contrast, readable controls
- Realistic knobs, sliders, buttons, and displays
- Dark background preferred
- No text labels (just visual elements)
- Flat front-facing view suitable for 3D extrusion"""

    # Try OpenAI DALL-E 3
    if settings.openai_api_key:
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                response = await client.post(
                    "https://api.openai.com/v1/images/generations",
                    headers={
                        "Authorization": f"Bearer {settings.openai_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "dall-e-3",
                        "prompt": full_prompt,
                        "n": 1,
                        "size": f"{width}x{height}" if width == height else "1024x1024",
                        "quality": "hd",
                        "response_format": "b64_json",
                    },
                )
                
                if response.status_code == 200:
                    data = response.json()
                    image_b64 = data["data"][0]["b64_json"]
                    return base64.b64decode(image_b64)
                else:
                    logger.error(f"DALL-E error: {response.status_code} {response.text}")
        except Exception as e:
            logger.exception(f"DALL-E generation failed: {e}")
    
    # Fallback: Try Gemini Imagen (if available)
    if settings.gemini_api_key:
        try:
            # Note: Gemini's image generation API may differ
            # This is a placeholder for when Imagen 3 is available via API
            logger.info("Gemini image generation not yet implemented")
        except Exception as e:
            logger.exception(f"Gemini image generation failed: {e}")
    
    return None


async def remove_background(image_bytes: bytes) -> bytes:
    """Remove background from image using AI.
    
    Args:
        image_bytes: Input image as PNG bytes
        
    Returns:
        PNG image bytes with transparent background
    """
    settings = get_settings()
    
    # Try using remove.bg API or similar
    # For now, return original image
    logger.warning("Background removal not yet implemented, returning original")
    return image_bytes


def crop_image(
    image_bytes: bytes,
    left: int,
    top: int,
    right: int,
    bottom: int,
) -> bytes:
    """Crop image to specified bounds.
    
    Args:
        image_bytes: Input image as PNG bytes
        left, top, right, bottom: Crop coordinates
        
    Returns:
        Cropped PNG image bytes
    """
    img = Image.open(io.BytesIO(image_bytes))
    cropped = img.crop((left, top, right, bottom))
    
    output = io.BytesIO()
    cropped.save(output, format="PNG")
    return output.getvalue()


def resize_image(image_bytes: bytes, width: int, height: int) -> bytes:
    """Resize image to specified dimensions.
    
    Args:
        image_bytes: Input image as PNG bytes
        width, height: Target dimensions
        
    Returns:
        Resized PNG image bytes
    """
    img = Image.open(io.BytesIO(image_bytes))
    resized = img.resize((width, height), Image.Resampling.LANCZOS)
    
    output = io.BytesIO()
    resized.save(output, format="PNG")
    return output.getvalue()


def adjust_image(
    image_bytes: bytes,
    brightness: float = 1.0,
    contrast: float = 1.0,
    saturation: float = 1.0,
) -> bytes:
    """Adjust image brightness, contrast, and saturation.
    
    Args:
        image_bytes: Input image as PNG bytes
        brightness: Brightness multiplier (1.0 = no change)
        contrast: Contrast multiplier (1.0 = no change)
        saturation: Saturation multiplier (1.0 = no change)
        
    Returns:
        Adjusted PNG image bytes
    """
    from PIL import ImageEnhance
    
    img = Image.open(io.BytesIO(image_bytes))
    
    # Apply adjustments
    if brightness != 1.0:
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(brightness)
    
    if contrast != 1.0:
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(contrast)
    
    if saturation != 1.0:
        enhancer = ImageEnhance.Color(img)
        img = enhancer.enhance(saturation)
    
    output = io.BytesIO()
    img.save(output, format="PNG")
    return output.getvalue()


async def save_generated_image(image_bytes: bytes, job_id: str) -> Path:
    """Save generated image to uploads directory.
    
    Args:
        image_bytes: PNG image bytes
        job_id: Associated job ID
        
    Returns:
        Path to saved image
    """
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    
    filename = f"{job_id}_generated.png"
    filepath = settings.upload_dir / filename
    
    with open(filepath, "wb") as f:
        f.write(image_bytes)
    
    return filepath
