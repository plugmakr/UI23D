"""Pydantic models for DeviceSpec schema."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class DeviceType(str, Enum):
    DESKTOP_PLUGIN = "desktop_plugin"
    RACK_UNIT = "rack_unit"
    PEDAL = "pedal"
    TABLET = "tablet"
    MOBILE_APP = "mobile_app"


class ControlType(str, Enum):
    KNOB = "knob"
    SLIDER = "slider"
    BUTTON = "button"
    SWITCH = "switch"
    DISPLAY = "display"


class ControlStyle(str, Enum):
    ENCODER = "encoder"
    POT = "pot"
    FADER = "fader"
    PUSH = "push"
    TOGGLE = "toggle"
    LED = "led"


class LightingStyle(str, Enum):
    STUDIO = "studio"
    CYBER = "cyber"
    DARK = "dark"


class DimensionsMM(BaseModel):
    """Physical dimensions in millimeters."""

    width: float = Field(..., ge=50, le=1000, description="Width in mm")
    height: float = Field(..., ge=30, le=800, description="Height in mm")
    depth: float = Field(..., ge=5, le=200, description="Depth in mm")


class ScreenSpec(BaseModel):
    """Screen and glass overlay specification."""

    inset_mm: float = Field(1.5, ge=0, le=20, description="Screen inset from chassis edge")
    glass_thickness_mm: float = Field(1.2, ge=0, le=5, description="Glass overlay thickness")
    roughness: float = Field(0.06, ge=0, le=1, description="Glass roughness")
    ior: float = Field(1.5, ge=1.0, le=2.5, description="Index of refraction")
    emissive_strength: float = Field(0.5, ge=0, le=5, description="Screen emissive strength")


class ChassisMaterial(BaseModel):
    """Chassis PBR material properties."""

    base_color: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$", description="Hex color")
    metallic: float = Field(0.7, ge=0, le=1, description="Metallic factor")
    roughness: float = Field(0.35, ge=0, le=1, description="Surface roughness")


class ControlSpec(BaseModel):
    """Individual control element specification."""

    type: ControlType
    x_norm: float = Field(..., ge=0, le=1, description="Normalized X position (0-1)")
    y_norm: float = Field(..., ge=0, le=1, description="Normalized Y position (0-1)")
    radius_mm: Optional[float] = Field(None, ge=2, le=50, description="Radius for knobs")
    height_mm: Optional[float] = Field(None, ge=1, le=30, description="Height/depth of control")
    width_mm: Optional[float] = Field(None, ge=2, le=100, description="Width for sliders")
    style: Optional[ControlStyle] = None
    color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")


class DeviceOptions(BaseModel):
    """Optional device features."""

    rack_ears: bool = False
    screws: bool = True
    vents: bool = False
    tilt_stand: bool = False


class DeviceSpec(BaseModel):
    """Complete device specification for 3D generation."""

    device_type: DeviceType
    dimensions_mm: DimensionsMM
    corner_radius_mm: float = Field(8, ge=0, le=50)
    bevel_mm: float = Field(2, ge=0, le=10)
    screen: ScreenSpec = Field(default_factory=ScreenSpec)
    chassis_material: ChassisMaterial
    controls: list[ControlSpec] = Field(default_factory=list)
    lighting_style: LightingStyle = LightingStyle.STUDIO
    accent_color: str = Field("#5a7cff", pattern=r"^#[0-9a-fA-F]{6}$")
    options: DeviceOptions = Field(default_factory=DeviceOptions)

    class Config:
        use_enum_values = True


# Default spec for testing
DEFAULT_DEVICE_SPEC = DeviceSpec(
    device_type=DeviceType.DESKTOP_PLUGIN,
    dimensions_mm=DimensionsMM(width=420, height=280, depth=38),
    corner_radius_mm=8,
    bevel_mm=2,
    screen=ScreenSpec(),
    chassis_material=ChassisMaterial(base_color="#1c1c1f", metallic=0.7, roughness=0.35),
    controls=[
        ControlSpec(
            type=ControlType.KNOB,
            x_norm=0.25,
            y_norm=0.6,
            radius_mm=14,
            height_mm=12,
            style=ControlStyle.ENCODER,
        )
    ],
    lighting_style=LightingStyle.STUDIO,
    accent_color="#5a7cff",
    options=DeviceOptions(screws=True),
)
