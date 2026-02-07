"""PBR material library for device components."""

import bpy
import math
from typing import Optional


def hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    """Convert hex color string to RGB tuple (0-1 range).
    
    Args:
        hex_color: Color in #RRGGBB format
        
    Returns:
        Tuple of (r, g, b) values 0-1
    """
    hex_color = hex_color.lstrip('#')
    if len(hex_color) != 6:
        return (0.5, 0.5, 0.5)
    
    r = int(hex_color[0:2], 16) / 255
    g = int(hex_color[2:4], 16) / 255
    b = int(hex_color[4:6], 16) / 255
    
    return (r, g, b)


def create_chassis_material(
    base_color: str = "#1c1c1f",
    metallic: float = 0.7,
    roughness: float = 0.35,
    name: str = "Chassis_Material",
) -> bpy.types.Material:
    """Create PBR material for chassis body.
    
    Args:
        base_color: Hex color string
        metallic: Metallic factor (0-1)
        roughness: Surface roughness (0-1)
        name: Material name
        
    Returns:
        Blender material
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # Clear default nodes
    nodes.clear()
    
    # Output
    node_output = nodes.new('ShaderNodeOutputMaterial')
    node_output.location = (600, 0)
    
    # Principled BSDF
    node_bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    node_bsdf.location = (300, 0)
    
    # Set base properties
    rgb = hex_to_rgb(base_color)
    node_bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    node_bsdf.inputs['Metallic'].default_value = metallic
    node_bsdf.inputs['Roughness'].default_value = roughness
    
    # Add subtle edge wear using geometry info
    node_geometry = nodes.new('ShaderNodeNewGeometry')
    node_geometry.location = (-300, 200)
    
    node_color_ramp = nodes.new('ShaderNodeValToRGB')
    node_color_ramp.location = (-100, 200)
    node_color_ramp.color_ramp.elements[0].position = 0.4
    node_color_ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    node_color_ramp.color_ramp.elements[1].position = 0.6
    node_color_ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    
    # Use pointiness for edge detection (approximation)
    # Note: Proper curvature requires baking or Cycles-specific nodes
    
    # Mix edge wear into roughness
    node_mix = nodes.new('ShaderNodeMixRGB')
    node_mix.location = (0, 100)
    node_mix.inputs['Fac'].default_value = 0.2
    node_mix.inputs['Color1'].default_value = (roughness, roughness, roughness, 1)
    node_mix.inputs['Color2'].default_value = (roughness + 0.2, roughness + 0.2, roughness + 0.2, 1)
    
    # Connect
    links.new(node_bsdf.outputs['BSDF'], node_output.inputs['Surface'])
    
    return mat


def create_glass_material(
    roughness: float = 0.06,
    ior: float = 1.5,
    transmission: float = 0.95,
    tint_color: Optional[str] = None,
    name: str = "Glass_Material",
) -> bpy.types.Material:
    """Create realistic glass material with Fresnel.
    
    Args:
        roughness: Surface roughness (0-1)
        ior: Index of refraction
        transmission: Transmission factor
        tint_color: Optional tint in hex
        name: Material name
        
    Returns:
        Blender material
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # Clear default nodes
    nodes.clear()
    
    # Output
    node_output = nodes.new('ShaderNodeOutputMaterial')
    node_output.location = (600, 0)
    
    # Principled BSDF (glass mode)
    node_bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    node_bsdf.location = (300, 0)
    
    # Glass properties
    node_bsdf.inputs['Roughness'].default_value = roughness
    node_bsdf.inputs['IOR'].default_value = ior
    node_bsdf.inputs['Transmission Weight'].default_value = transmission
    
    # Tint if specified
    if tint_color:
        rgb = hex_to_rgb(tint_color)
        node_bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    else:
        node_bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
    
    # Connect
    links.new(node_bsdf.outputs['BSDF'], node_output.inputs['Surface'])
    
    # Enable backface culling for proper glass rendering
    mat.use_backface_culling = False
    
    return mat


def create_screen_material(
    texture_path: Optional[str] = None,
    emissive_strength: float = 0.5,
    roughness: float = 0.1,
    name: str = "Screen_Material",
) -> bpy.types.Material:
    """Create screen material with optional UI texture and emission.
    
    Args:
        texture_path: Path to UI texture image
        emissive_strength: Emission brightness
        roughness: Surface roughness
        name: Material name
        
    Returns:
        Blender material
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # Clear default nodes
    nodes.clear()
    
    # Output
    node_output = nodes.new('ShaderNodeOutputMaterial')
    node_output.location = (600, 0)
    
    # Principled BSDF
    node_bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    node_bsdf.location = (300, 0)
    
    if texture_path:
        # UV Map
        node_uv = nodes.new('ShaderNodeUVMap')
        node_uv.location = (-500, 0)
        node_uv.uv_map = "UVMap"
        
        # Image Texture
        node_tex = nodes.new('ShaderNodeTexImage')
        node_tex.location = (-300, 0)
        
        try:
            img = bpy.data.images.load(texture_path)
            node_tex.image = img
        except RuntimeError:
            print(f"Warning: Could not load texture {texture_path}")
        
        # Connect texture
        links.new(node_uv.outputs['UV'], node_tex.inputs['Vector'])
        links.new(node_tex.outputs['Color'], node_bsdf.inputs['Base Color'])
        
        # Emission from texture
        if emissive_strength > 0:
            links.new(node_tex.outputs['Color'], node_bsdf.inputs['Emission Color'])
            node_bsdf.inputs['Emission Strength'].default_value = emissive_strength
    else:
        # Default dark screen
        node_bsdf.inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1.0)
    
    node_bsdf.inputs['Roughness'].default_value = roughness
    node_bsdf.inputs['Specular IOR Level'].default_value = 0.5
    
    links.new(node_bsdf.outputs['BSDF'], node_output.inputs['Surface'])
    
    return mat


def create_knob_material(
    base_color: str = "#2a2a2a",
    metallic: float = 0.5,
    roughness: float = 0.4,
    name: str = "Knob_Material",
) -> bpy.types.Material:
    """Create material for control knobs.
    
    Args:
        base_color: Hex color
        metallic: Metallic factor
        roughness: Surface roughness
        name: Material name
        
    Returns:
        Blender material
    """
    return create_chassis_material(
        base_color=base_color,
        metallic=metallic,
        roughness=roughness,
        name=name,
    )


def create_accent_material(
    accent_color: str = "#5a7cff",
    emissive: bool = True,
    emissive_strength: float = 0.3,
    name: str = "Accent_Material",
) -> bpy.types.Material:
    """Create accent/highlight material for LEDs and indicators.
    
    Args:
        accent_color: Hex color
        emissive: Whether to emit light
        emissive_strength: Emission brightness
        name: Material name
        
    Returns:
        Blender material
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    nodes.clear()
    
    node_output = nodes.new('ShaderNodeOutputMaterial')
    node_output.location = (400, 0)
    
    node_bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    node_bsdf.location = (100, 0)
    
    rgb = hex_to_rgb(accent_color)
    node_bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    
    if emissive:
        node_bsdf.inputs['Emission Color'].default_value = (*rgb, 1.0)
        node_bsdf.inputs['Emission Strength'].default_value = emissive_strength
    
    node_bsdf.inputs['Roughness'].default_value = 0.2
    
    links.new(node_bsdf.outputs['BSDF'], node_output.inputs['Surface'])
    
    return mat


def apply_material(obj: bpy.types.Object, material: bpy.types.Material) -> None:
    """Apply material to object.
    
    Args:
        obj: Blender object
        material: Material to apply
    """
    if obj.data.materials:
        obj.data.materials[0] = material
    else:
        obj.data.materials.append(material)


def apply_materials_to_device(
    chassis: bpy.types.Object,
    screen: bpy.types.Object,
    glass: bpy.types.Object,
    controls: list[bpy.types.Object],
    chassis_spec: dict,
    screen_spec: dict,
    accent_color: str = "#5a7cff",
    ui_texture_path: Optional[str] = None,
) -> dict[str, bpy.types.Material]:
    """Apply all materials to a complete device assembly.
    
    Args:
        chassis: Chassis object
        screen: Screen plane object
        glass: Glass overlay object
        controls: List of control objects
        chassis_spec: Chassis material spec dict
        screen_spec: Screen spec dict
        accent_color: Accent color for LEDs
        ui_texture_path: Path to UI texture
        
    Returns:
        Dict of created materials
    """
    materials = {}
    
    # Chassis material
    mat_chassis = create_chassis_material(
        base_color=chassis_spec.get("base_color", "#1c1c1f"),
        metallic=chassis_spec.get("metallic", 0.7),
        roughness=chassis_spec.get("roughness", 0.35),
    )
    apply_material(chassis, mat_chassis)
    materials["chassis"] = mat_chassis
    
    # Screen material
    mat_screen = create_screen_material(
        texture_path=ui_texture_path,
        emissive_strength=screen_spec.get("emissive_strength", 0.5),
    )
    apply_material(screen, mat_screen)
    materials["screen"] = mat_screen
    
    # Glass material
    mat_glass = create_glass_material(
        roughness=screen_spec.get("roughness", 0.06),
        ior=screen_spec.get("ior", 1.5),
    )
    apply_material(glass, mat_glass)
    materials["glass"] = mat_glass
    
    # Knob material
    mat_knob = create_knob_material()
    materials["knob"] = mat_knob
    
    # Accent material for LEDs
    mat_accent = create_accent_material(accent_color=accent_color)
    materials["accent"] = mat_accent
    
    # Apply to controls
    for obj in controls:
        name_lower = obj.name.lower()
        if "led" in name_lower:
            apply_material(obj, mat_accent)
        elif "button" in name_lower or "knob" in name_lower:
            apply_material(obj, mat_knob)
        else:
            # Default to chassis material
            apply_material(obj, mat_chassis)
    
    return materials
