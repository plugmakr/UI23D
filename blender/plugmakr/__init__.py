"""PlugMakr Blender Geometry Engine.

Parametric 3D device generator for UI-to-3D conversion.
"""

__version__ = "0.1.0"

from .chassis import create_chassis
from .controls import create_knob, create_slider, create_button
from .materials import (
    create_chassis_material,
    create_glass_material,
    create_screen_material,
)
from .screen import create_screen_assembly
from .export import export_glb, export_usdz
from .render import render_turntable, render_stills
from .validation import validate_geometry

__all__ = [
    "create_chassis",
    "create_knob",
    "create_slider",
    "create_button",
    "create_chassis_material",
    "create_glass_material",
    "create_screen_material",
    "create_screen_assembly",
    "export_glb",
    "export_usdz",
    "render_turntable",
    "render_stills",
    "validate_geometry",
]
