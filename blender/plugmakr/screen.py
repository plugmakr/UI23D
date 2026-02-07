"""Screen assembly with glass overlay and UI texture."""

import bpy
import bmesh
import math
from typing import Optional


def create_screen_plane(
    width_mm: float,
    height_mm: float,
    inset_mm: float = 1.5,
    z_offset_mm: float = -0.5,
    name: str = "Screen",
) -> bpy.types.Object:
    """Create the screen plane for UI texture.
    
    Args:
        width_mm: Screen width
        height_mm: Screen height
        inset_mm: Inset from chassis edge
        z_offset_mm: Z position (negative = recessed)
        name: Object name
        
    Returns:
        Blender mesh object with proper UVs
    """
    scale = 0.001
    width = (width_mm - 2 * inset_mm) * scale
    height = (height_mm - 2 * inset_mm) * scale
    z_offset = z_offset_mm * scale
    
    # Create plane
    bpy.ops.mesh.primitive_plane_add(
        size=1,
        location=(0, 0, z_offset),
    )
    screen = bpy.context.active_object
    screen.name = name
    screen.scale = (width, height, 1)
    bpy.ops.object.transform_apply(scale=True)
    
    # Ensure proper UV mapping (full 0-1 coverage)
    mesh = screen.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    
    uv_layer = mesh.uv_layers.active
    
    # Map corners to UV corners
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            loop = mesh.loops[loop_idx]
            vert = mesh.vertices[loop.vertex_index]
            
            # Map vertex position to UV (0-1)
            u = (vert.co.x / width) + 0.5
            v = (vert.co.y / height) + 0.5
            
            uv_layer.data[loop_idx].uv = (u, v)
    
    return screen


def create_glass_overlay(
    width_mm: float,
    height_mm: float,
    inset_mm: float = 1.5,
    thickness_mm: float = 1.2,
    corner_radius_mm: float = 4.0,
    name: str = "Glass",
) -> bpy.types.Object:
    """Create glass overlay with proper refraction geometry.
    
    Args:
        width_mm: Glass width
        height_mm: Glass height
        inset_mm: Inset from chassis edge
        thickness_mm: Glass thickness
        corner_radius_mm: Corner rounding
        name: Object name
        
    Returns:
        Blender mesh object
    """
    scale = 0.001
    width = (width_mm - 2 * inset_mm) * scale
    height = (height_mm - 2 * inset_mm) * scale
    thickness = thickness_mm * scale
    corner_radius = corner_radius_mm * scale
    
    # Create rounded rectangle using curve then convert
    bpy.ops.curve.primitive_bezier_circle_add(radius=1, location=(0, 0, thickness / 2))
    curve = bpy.context.active_object
    curve.name = f"{name}_curve"
    
    # Delete and create proper rounded rect with mesh
    bpy.ops.object.delete()
    
    # Create simple box for glass (can be enhanced with rounded corners)
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=(0, 0, thickness / 2),
    )
    glass = bpy.context.active_object
    glass.name = name
    glass.scale = (width, height, thickness)
    bpy.ops.object.transform_apply(scale=True)
    
    # Apply subtle bevel for rounded edges
    if corner_radius > 0.001:
        bpy.ops.object.modifier_add(type='BEVEL')
        glass.modifiers['Bevel'].width = min(corner_radius, width * 0.1, height * 0.1)
        glass.modifiers['Bevel'].segments = 4
        glass.modifiers['Bevel'].limit_method = 'ANGLE'
        glass.modifiers['Bevel'].angle_limit = math.radians(30)
    
    # Smooth shading for glass
    bpy.ops.object.shade_smooth()
    glass.data.use_auto_smooth = True
    glass.data.auto_smooth_angle = math.radians(60)
    
    return glass


def create_screen_assembly(
    width_mm: float,
    height_mm: float,
    inset_mm: float = 1.5,
    glass_thickness_mm: float = 1.2,
    screen_z_offset_mm: float = -0.5,
    ui_texture_path: Optional[str] = None,
) -> dict[str, bpy.types.Object]:
    """Create complete screen assembly with screen plane and glass overlay.
    
    Args:
        width_mm: Total screen area width
        height_mm: Total screen area height
        inset_mm: Inset from chassis edge
        glass_thickness_mm: Glass overlay thickness
        screen_z_offset_mm: Screen plane Z offset
        ui_texture_path: Optional path to UI texture image
        
    Returns:
        Dict with 'screen' and 'glass' objects
    """
    # Create screen plane
    screen = create_screen_plane(
        width_mm=width_mm,
        height_mm=height_mm,
        inset_mm=inset_mm,
        z_offset_mm=screen_z_offset_mm,
        name="Screen",
    )
    
    # Create glass overlay
    glass = create_glass_overlay(
        width_mm=width_mm,
        height_mm=height_mm,
        inset_mm=inset_mm,
        thickness_mm=glass_thickness_mm,
        name="Glass",
    )
    
    # Position glass above screen
    glass.location.z = glass_thickness_mm * 0.001 / 2
    
    # Load and apply UI texture if provided
    if ui_texture_path:
        apply_screen_texture(screen, ui_texture_path)
    
    return {
        "screen": screen,
        "glass": glass,
    }


def apply_screen_texture(
    screen: bpy.types.Object,
    texture_path: str,
    emissive_strength: float = 0.5,
) -> bpy.types.Material:
    """Apply UI texture to screen plane with emissive material.
    
    Args:
        screen: Screen plane object
        texture_path: Path to UI texture image
        emissive_strength: Emission strength for backlit effect
        
    Returns:
        Created material
    """
    # Create material
    mat_name = "Screen_Material"
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # Clear default nodes
    nodes.clear()
    
    # Create nodes
    node_output = nodes.new('ShaderNodeOutputMaterial')
    node_output.location = (400, 0)
    
    node_bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    node_bsdf.location = (100, 0)
    
    node_tex = nodes.new('ShaderNodeTexImage')
    node_tex.location = (-300, 0)
    
    node_uv = nodes.new('ShaderNodeUVMap')
    node_uv.location = (-500, 0)
    node_uv.uv_map = "UVMap"
    
    # Load texture
    try:
        img = bpy.data.images.load(texture_path)
        node_tex.image = img
    except RuntimeError:
        print(f"Warning: Could not load texture {texture_path}")
    
    # Connect nodes
    links.new(node_uv.outputs['UV'], node_tex.inputs['Vector'])
    links.new(node_tex.outputs['Color'], node_bsdf.inputs['Base Color'])
    
    # Set emission
    if emissive_strength > 0:
        links.new(node_tex.outputs['Color'], node_bsdf.inputs['Emission Color'])
        node_bsdf.inputs['Emission Strength'].default_value = emissive_strength
    
    # Set other material properties
    node_bsdf.inputs['Roughness'].default_value = 0.1
    node_bsdf.inputs['Specular IOR Level'].default_value = 0.0
    
    links.new(node_bsdf.outputs['BSDF'], node_output.inputs['Surface'])
    
    # Assign to object
    if screen.data.materials:
        screen.data.materials[0] = mat
    else:
        screen.data.materials.append(mat)
    
    return mat
