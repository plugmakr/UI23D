"""Parametric control element generators (knobs, sliders, buttons)."""

import bpy
import bmesh
import math
from typing import Optional


def create_knob(
    x_mm: float,
    y_mm: float,
    radius_mm: float = 14.0,
    height_mm: float = 12.0,
    style: str = "encoder",
    color: Optional[str] = None,
    name: str = "Knob",
) -> bpy.types.Object:
    """Create a parametric knob control.
    
    Args:
        x_mm: X position in mm from center
        y_mm: Y position in mm from center
        radius_mm: Knob radius
        height_mm: Knob height/depth
        style: 'encoder', 'pot', or 'chickenhead'
        color: Optional hex color
        name: Object name
        
    Returns:
        Blender mesh object
    """
    scale = 0.001
    x = x_mm * scale
    y = y_mm * scale
    radius = radius_mm * scale
    height = height_mm * scale
    
    # Create base cylinder
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius,
        depth=height,
        vertices=32,
        location=(x, y, height / 2),
    )
    knob = bpy.context.active_object
    knob.name = name
    
    # Get mesh for editing
    bm = bmesh.new()
    bm.from_mesh(knob.data)
    
    if style == "encoder":
        # Add top chamfer
        top_verts = [v for v in bm.verts if v.co.z > height * 0.4]
        for v in top_verts:
            # Scale in slightly at top
            dist = math.sqrt(v.co.x**2 + v.co.y**2)
            if dist > radius * 0.9 and v.co.z > height * 0.8:
                factor = 0.85
                v.co.x *= factor
                v.co.y *= factor
        
        # Add indicator notch
        # Find top center and create small inset
        notch_verts = [v for v in bm.verts if v.co.z > height * 0.9]
        for v in notch_verts:
            angle = math.atan2(v.co.y - y, v.co.x - x)
            if abs(angle) < 0.2:  # Near 0 degrees
                v.co.z -= height * 0.1
    
    elif style == "pot":
        # Add grip ridges around edge
        for v in bm.verts:
            dist = math.sqrt((v.co.x - x)**2 + (v.co.y - y)**2)
            if dist > radius * 0.85:
                angle = math.atan2(v.co.y - y, v.co.x - x)
                # Create ridges with sin pattern
                ridge = math.sin(angle * 24) * 0.0005
                v.co.x += ridge * math.cos(angle)
                v.co.y += ridge * math.sin(angle)
    
    elif style == "chickenhead":
        # Create pointer cap shape
        for v in bm.verts:
            if v.co.z > height * 0.6:
                vx = v.co.x - x
                vy = v.co.y - y
                angle = math.atan2(vy, vx)
                dist = math.sqrt(vx**2 + vy**2)
                
                # Taper toward top
                taper = 1 - (v.co.z / height) * 0.3
                v.co.x = x + vx * taper
                v.co.y = y + vy * taper
    
    # Recalculate normals
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(knob.data)
    bm.free()
    
    # Smooth shading
    bpy.ops.object.shade_smooth()
    knob.data.use_auto_smooth = True
    knob.data.auto_smooth_angle = math.radians(30)
    
    return knob


def create_slider(
    x_mm: float,
    y_mm: float,
    width_mm: float = 10.0,
    length_mm: float = 60.0,
    cap_height_mm: float = 8.0,
    style: str = "fader",
    name: str = "Slider",
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Create a parametric slider control with track and cap.
    
    Args:
        x_mm: X position in mm from center
        y_mm: Y position in mm from center
        width_mm: Slider track width
        length_mm: Slider track length
        cap_height_mm: Cap/handle height
        style: 'fader' or 'pot'
        name: Object name prefix
        
    Returns:
        Tuple of (track_object, cap_object)
    """
    scale = 0.001
    x = x_mm * scale
    y = y_mm * scale
    width = width_mm * scale
    length = length_mm * scale
    cap_height = cap_height_mm * scale
    
    # Create track (recessed slot)
    track_depth = 0.002
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=(x, y, -track_depth / 2),
    )
    track = bpy.context.active_object
    track.name = f"{name}_Track"
    track.scale = (width, length, track_depth)
    bpy.ops.object.transform_apply(scale=True)
    
    # Bevel track edges
    bpy.ops.object.modifier_add(type='BEVEL')
    track.modifiers['Bevel'].width = 0.0003
    track.modifiers['Bevel'].segments = 2
    
    # Create cap/handle
    cap_width = width * 1.5
    cap_length = length * 0.15
    
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=(x, y, cap_height / 2),
    )
    cap = bpy.context.active_object
    cap.name = f"{name}_Cap"
    cap.scale = (cap_width, cap_length, cap_height)
    bpy.ops.object.transform_apply(scale=True)
    
    # Bevel cap edges
    bpy.ops.object.modifier_add(type='BEVEL')
    cap.modifiers['Bevel'].width = 0.0005
    cap.modifiers['Bevel'].segments = 3
    
    # Add grip line on cap
    if style == "fader":
        # Create small indicator line
        bpy.ops.mesh.primitive_cube_add(
            size=1,
            location=(x, y, cap_height + 0.0001),
        )
        line = bpy.context.active_object
        line.name = f"{name}_Line"
        line.scale = (cap_width * 0.8, cap_length * 0.1, 0.0002)
        bpy.ops.object.transform_apply(scale=True)
        
        # Parent to cap
        line.parent = cap
    
    return track, cap


def create_button(
    x_mm: float,
    y_mm: float,
    radius_mm: float = 5.0,
    height_mm: float = 3.0,
    style: str = "push",
    name: str = "Button",
) -> bpy.types.Object:
    """Create a parametric button control.
    
    Args:
        x_mm: X position in mm from center
        y_mm: Y position in mm from center
        radius_mm: Button radius (or half-width for square)
        height_mm: Button protrusion height
        style: 'push', 'toggle', or 'led'
        name: Object name
        
    Returns:
        Blender mesh object
    """
    scale = 0.001
    x = x_mm * scale
    y = y_mm * scale
    radius = radius_mm * scale
    height = height_mm * scale
    
    if style == "led":
        # Small round LED indicator
        bpy.ops.mesh.primitive_uv_sphere_add(
            radius=radius * 0.5,
            segments=16,
            ring_count=8,
            location=(x, y, radius * 0.3),
        )
        button = bpy.context.active_object
        button.name = name
        
        # Flatten bottom
        bm = bmesh.new()
        bm.from_mesh(button.data)
        for v in bm.verts:
            if v.co.z < 0:
                v.co.z = 0
        bm.to_mesh(button.data)
        bm.free()
        
    elif style == "toggle":
        # Rectangular toggle switch
        bpy.ops.mesh.primitive_cube_add(
            size=1,
            location=(x, y, height / 2),
        )
        button = bpy.context.active_object
        button.name = name
        button.scale = (radius * 0.8, radius * 1.5, height)
        bpy.ops.object.transform_apply(scale=True)
        
        # Bevel
        bpy.ops.object.modifier_add(type='BEVEL')
        button.modifiers['Bevel'].width = 0.0003
        button.modifiers['Bevel'].segments = 2
        
    else:  # push
        # Round push button with domed top
        bpy.ops.mesh.primitive_cylinder_add(
            radius=radius,
            depth=height,
            vertices=24,
            location=(x, y, height / 2),
        )
        button = bpy.context.active_object
        button.name = name
        
        # Dome the top
        bm = bmesh.new()
        bm.from_mesh(button.data)
        for v in bm.verts:
            if v.co.z > height * 0.4:
                dist = math.sqrt((v.co.x - x)**2 + (v.co.y - y)**2)
                dome_factor = 1 - (dist / radius)**2
                v.co.z += dome_factor * height * 0.2
        bm.to_mesh(button.data)
        bm.free()
        
        # Bevel
        bpy.ops.object.modifier_add(type='BEVEL')
        button.modifiers['Bevel'].width = 0.0002
        button.modifiers['Bevel'].segments = 2
    
    # Smooth shading
    bpy.ops.object.shade_smooth()
    button.data.use_auto_smooth = True
    button.data.auto_smooth_angle = math.radians(30)
    
    return button


def create_display(
    x_mm: float,
    y_mm: float,
    width_mm: float = 30.0,
    height_mm: float = 15.0,
    depth_mm: float = 2.0,
    name: str = "Display",
) -> bpy.types.Object:
    """Create a small LCD/LED display element.
    
    Args:
        x_mm: X position in mm from center
        y_mm: Y position in mm from center
        width_mm: Display width
        height_mm: Display height
        depth_mm: Display depth/protrusion
        name: Object name
        
    Returns:
        Blender mesh object
    """
    scale = 0.001
    x = x_mm * scale
    y = y_mm * scale
    width = width_mm * scale
    height = height_mm * scale
    depth = depth_mm * scale
    
    # Create display housing
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=(x, y, depth / 2),
    )
    display = bpy.context.active_object
    display.name = name
    display.scale = (width, height, depth)
    bpy.ops.object.transform_apply(scale=True)
    
    # Add bezel inset on front
    bpy.ops.object.modifier_add(type='BEVEL')
    display.modifiers['Bevel'].width = 0.0002
    display.modifiers['Bevel'].segments = 1
    
    return display


def place_controls_from_spec(
    controls: list[dict],
    chassis_width_mm: float,
    chassis_height_mm: float,
) -> list[bpy.types.Object]:
    """Place all controls based on DeviceSpec controls list.
    
    Args:
        controls: List of control specs with normalized positions
        chassis_width_mm: Chassis width for denormalization
        chassis_height_mm: Chassis height for denormalization
        
    Returns:
        List of created control objects
    """
    objects = []
    
    for i, ctrl in enumerate(controls):
        ctrl_type = ctrl.get("type", "knob")
        x_norm = ctrl.get("x_norm", 0.5)
        y_norm = ctrl.get("y_norm", 0.5)
        
        # Convert normalized (0-1) to mm from center
        x_mm = (x_norm - 0.5) * chassis_width_mm
        y_mm = (0.5 - y_norm) * chassis_height_mm  # Flip Y
        
        name = f"{ctrl_type.capitalize()}_{i:02d}"
        
        if ctrl_type == "knob":
            obj = create_knob(
                x_mm=x_mm,
                y_mm=y_mm,
                radius_mm=ctrl.get("radius_mm", 14),
                height_mm=ctrl.get("height_mm", 12),
                style=ctrl.get("style", "encoder"),
                name=name,
            )
            objects.append(obj)
            
        elif ctrl_type == "slider":
            track, cap = create_slider(
                x_mm=x_mm,
                y_mm=y_mm,
                width_mm=ctrl.get("width_mm", 10),
                length_mm=ctrl.get("height_mm", 60),
                style=ctrl.get("style", "fader"),
                name=name,
            )
            objects.extend([track, cap])
            
        elif ctrl_type == "button":
            obj = create_button(
                x_mm=x_mm,
                y_mm=y_mm,
                radius_mm=ctrl.get("radius_mm", 5),
                height_mm=ctrl.get("height_mm", 3),
                style=ctrl.get("style", "push"),
                name=name,
            )
            objects.append(obj)
            
        elif ctrl_type == "switch":
            obj = create_button(
                x_mm=x_mm,
                y_mm=y_mm,
                radius_mm=ctrl.get("radius_mm", 4),
                height_mm=ctrl.get("height_mm", 4),
                style="toggle",
                name=name,
            )
            objects.append(obj)
            
        elif ctrl_type == "display":
            obj = create_display(
                x_mm=x_mm,
                y_mm=y_mm,
                width_mm=ctrl.get("width_mm", 30),
                height_mm=ctrl.get("height_mm", 15),
                name=name,
            )
            objects.append(obj)
    
    return objects
