"""Parametric chassis generator with clean quad topology."""

import bpy
import bmesh
import math
from typing import Optional


def create_rounded_rect_profile(
    width: float,
    height: float,
    corner_radius: float,
    segments_per_corner: int = 8,
) -> list[tuple[float, float]]:
    """Create 2D rounded rectangle profile as list of (x, y) points.
    
    Args:
        width: Total width in mm
        height: Total height in mm
        corner_radius: Corner radius in mm (clamped to valid range)
        segments_per_corner: Number of segments per corner arc
        
    Returns:
        List of (x, y) coordinates
    """
    # Clamp corner radius
    max_radius = min(width, height) / 2 - 0.1
    r = max(0, min(corner_radius, max_radius))
    
    hw = width / 2
    hh = height / 2
    
    points = []
    
    if r < 0.1:
        # No rounding - simple rectangle
        return [
            (hw, hh),
            (-hw, hh),
            (-hw, -hh),
            (hw, -hh),
        ]
    
    # Generate corners (counter-clockwise starting top-right)
    corners = [
        (hw - r, hh - r, 0),           # Top-right
        (-hw + r, hh - r, math.pi/2),  # Top-left
        (-hw + r, -hh + r, math.pi),   # Bottom-left
        (hw - r, -hh + r, 3*math.pi/2), # Bottom-right
    ]
    
    for cx, cy, start_angle in corners:
        for i in range(segments_per_corner + 1):
            angle = start_angle + (math.pi / 2) * (i / segments_per_corner)
            x = cx + r * math.cos(angle)
            y = cy + r * math.sin(angle)
            points.append((x, y))
    
    return points


def create_chassis(
    width_mm: float,
    height_mm: float,
    depth_mm: float,
    corner_radius_mm: float = 8.0,
    bevel_mm: float = 2.0,
    screen_inset_mm: float = 1.5,
    name: str = "Chassis",
) -> bpy.types.Object:
    """Create a parametric chassis with rounded corners and screen inset.
    
    Creates clean quad topology suitable for subdivision and export.
    
    Args:
        width_mm: Total width in millimeters
        height_mm: Total height in millimeters
        depth_mm: Total depth/thickness in millimeters
        corner_radius_mm: Corner rounding radius
        bevel_mm: Edge bevel width
        screen_inset_mm: Inset depth for screen area
        name: Object name
        
    Returns:
        Blender mesh object
    """
    # Convert to Blender units (1 BU = 1m, so divide by 1000)
    scale = 0.001
    width = width_mm * scale
    height = height_mm * scale
    depth = depth_mm * scale
    corner_radius = corner_radius_mm * scale
    bevel = bevel_mm * scale
    screen_inset = screen_inset_mm * scale
    
    # Create mesh
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    
    # Generate profile
    profile = create_rounded_rect_profile(
        width * 1000, height * 1000, corner_radius * 1000, segments_per_corner=6
    )
    
    # Create front face vertices
    front_verts = []
    for x, y in profile:
        v = bm.verts.new((x * scale, y * scale, 0))
        front_verts.append(v)
    
    # Create back face vertices
    back_verts = []
    for x, y in profile:
        v = bm.verts.new((x * scale, y * scale, -depth))
        back_verts.append(v)
    
    bm.verts.ensure_lookup_table()
    
    # Create front face
    try:
        bm.faces.new(front_verts)
    except ValueError:
        # Face might already exist or be invalid
        pass
    
    # Create back face (reversed for correct normals)
    try:
        bm.faces.new(list(reversed(back_verts)))
    except ValueError:
        pass
    
    # Create side faces (quads connecting front to back)
    n = len(front_verts)
    for i in range(n):
        next_i = (i + 1) % n
        try:
            bm.faces.new([
                front_verts[i],
                front_verts[next_i],
                back_verts[next_i],
                back_verts[i],
            ])
        except ValueError:
            pass
    
    # Apply bevel to edges
    if bevel > 0.001:
        # Select front and back edge loops
        for edge in bm.edges:
            # Check if edge is on front or back face border
            verts_z = [v.co.z for v in edge.verts]
            if all(abs(z) < 0.001 for z in verts_z) or all(abs(z + depth) < 0.001 for z in verts_z):
                edge.select = True
        
        # Bevel selected edges
        bmesh.ops.bevel(
            bm,
            geom=[e for e in bm.edges if e.select],
            offset=bevel,
            segments=2,
            affect='EDGES',
        )
    
    # Create screen inset on front face
    if screen_inset > 0.001:
        # Find front face (z = 0)
        front_face = None
        for face in bm.faces:
            avg_z = sum(v.co.z for v in face.verts) / len(face.verts)
            if abs(avg_z) < 0.001:
                front_face = face
                break
        
        if front_face:
            # Inset the front face
            inset_result = bmesh.ops.inset_individual(
                bm,
                faces=[front_face],
                thickness=screen_inset,
                depth=0,
            )
            
            # Push the inner face back slightly for screen recess
            for face in bm.faces:
                avg_z = sum(v.co.z for v in face.verts) / len(face.verts)
                # Find the new inner face (it will be at z=0 after inset)
                if abs(avg_z) < 0.001:
                    is_inner = True
                    for v in face.verts:
                        # Check if vertex is on the outer edge
                        if abs(abs(v.co.x) - width/2) < screen_inset * 1.5:
                            is_inner = False
                        if abs(abs(v.co.y) - height/2) < screen_inset * 1.5:
                            is_inner = False
                    
                    if is_inner and len(face.verts) > 3:
                        # This is the screen area - push it back
                        for v in face.verts:
                            v.co.z = -screen_inset * 0.5
    
    # Recalculate normals
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    
    # Write to mesh
    bm.to_mesh(mesh)
    bm.free()
    
    # Create object
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    
    # Set origin to center
    obj.location = (0, 0, depth / 2)
    
    # Add smooth shading
    for poly in mesh.polygons:
        poly.use_smooth = True
    
    # Auto-smooth normals for hard edges
    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(30)
    
    return obj


def add_rack_ears(
    chassis: bpy.types.Object,
    width_mm: float,
    height_mm: float,
    ear_width_mm: float = 15.0,
) -> list[bpy.types.Object]:
    """Add rack mount ears to chassis.
    
    Args:
        chassis: The chassis object
        width_mm: Chassis width
        height_mm: Chassis height
        ear_width_mm: Width of each ear
        
    Returns:
        List of ear objects
    """
    scale = 0.001
    width = width_mm * scale
    height = height_mm * scale
    ear_width = ear_width_mm * scale
    
    ears = []
    
    for side in [-1, 1]:
        # Create ear mesh
        bpy.ops.mesh.primitive_cube_add(
            size=1,
            location=(
                side * (width / 2 + ear_width / 2),
                0,
                chassis.location.z,
            ),
        )
        ear = bpy.context.active_object
        ear.name = f"RackEar_{'R' if side > 0 else 'L'}"
        
        # Scale to proper dimensions
        ear.scale = (ear_width, height, chassis.dimensions.z)
        bpy.ops.object.transform_apply(scale=True)
        
        # Add screw holes (visual only)
        # TODO: Add actual geometry for screw holes
        
        ears.append(ear)
    
    return ears


def add_screws(
    chassis: bpy.types.Object,
    positions: list[tuple[float, float]],
    screw_radius_mm: float = 2.0,
    screw_height_mm: float = 1.5,
) -> list[bpy.types.Object]:
    """Add decorative screws to chassis corners.
    
    Args:
        chassis: The chassis object
        positions: List of (x_norm, y_norm) positions (0-1)
        screw_radius_mm: Screw head radius
        screw_height_mm: Screw head protrusion
        
    Returns:
        List of screw objects
    """
    scale = 0.001
    radius = screw_radius_mm * scale
    height = screw_height_mm * scale
    
    # Get chassis dimensions
    dims = chassis.dimensions
    
    screws = []
    
    for i, (x_norm, y_norm) in enumerate(positions):
        # Convert normalized to world position
        x = (x_norm - 0.5) * dims.x
        y = (0.5 - y_norm) * dims.y  # Flip Y for UI coordinates
        z = height / 2
        
        bpy.ops.mesh.primitive_cylinder_add(
            radius=radius,
            depth=height,
            location=(x, y, z),
        )
        screw = bpy.context.active_object
        screw.name = f"Screw_{i:02d}"
        
        # Add slight bevel
        bpy.ops.object.modifier_add(type='BEVEL')
        screw.modifiers['Bevel'].width = 0.0005
        screw.modifiers['Bevel'].segments = 2
        
        screws.append(screw)
    
    return screws


def add_vents(
    chassis: bpy.types.Object,
    position: tuple[float, float],
    vent_count: int = 5,
    vent_width_mm: float = 40.0,
    vent_height_mm: float = 2.0,
    spacing_mm: float = 3.0,
) -> list[bpy.types.Object]:
    """Add ventilation slots to chassis.
    
    Args:
        chassis: The chassis object
        position: Center (x_norm, y_norm) position
        vent_count: Number of vent slots
        vent_width_mm: Width of each slot
        vent_height_mm: Height of each slot
        spacing_mm: Vertical spacing between slots
        
    Returns:
        List of vent objects (for boolean operations)
    """
    scale = 0.001
    vent_width = vent_width_mm * scale
    vent_height = vent_height_mm * scale
    spacing = spacing_mm * scale
    
    dims = chassis.dimensions
    x_norm, y_norm = position
    
    center_x = (x_norm - 0.5) * dims.x
    center_y = (0.5 - y_norm) * dims.y
    
    total_height = vent_count * vent_height + (vent_count - 1) * spacing
    start_y = center_y + total_height / 2 - vent_height / 2
    
    vents = []
    
    for i in range(vent_count):
        y = start_y - i * (vent_height + spacing)
        
        bpy.ops.mesh.primitive_cube_add(
            size=1,
            location=(center_x, y, 0),
        )
        vent = bpy.context.active_object
        vent.name = f"Vent_{i:02d}"
        vent.scale = (vent_width, vent_height, dims.z * 1.1)
        bpy.ops.object.transform_apply(scale=True)
        
        vents.append(vent)
    
    return vents
