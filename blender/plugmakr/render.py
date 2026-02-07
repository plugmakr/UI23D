"""Rendering system with turntable and still image generation."""

import bpy
import math
import os
from pathlib import Path
from typing import Optional


def setup_scene_lighting(style: str = "studio") -> None:
    """Configure scene lighting preset.
    
    Args:
        style: 'studio', 'cyber', or 'dark'
    """
    # Clear existing lights
    for obj in bpy.data.objects:
        if obj.type == 'LIGHT':
            bpy.data.objects.remove(obj, do_unlink=True)
    
    if style == "studio":
        # Three-point lighting for product shots
        
        # Key light (main)
        bpy.ops.object.light_add(type='AREA', location=(0.5, -1, 0.8))
        key = bpy.context.active_object
        key.name = "Key_Light"
        key.data.energy = 200
        key.data.size = 0.5
        key.data.color = (1, 0.98, 0.95)
        key.rotation_euler = (math.radians(45), 0, math.radians(30))
        
        # Fill light (softer, opposite side)
        bpy.ops.object.light_add(type='AREA', location=(-0.6, -0.8, 0.5))
        fill = bpy.context.active_object
        fill.name = "Fill_Light"
        fill.data.energy = 80
        fill.data.size = 0.8
        fill.data.color = (0.95, 0.98, 1)
        fill.rotation_euler = (math.radians(50), 0, math.radians(-45))
        
        # Rim light (back, for edge definition)
        bpy.ops.object.light_add(type='AREA', location=(0, 1, 0.6))
        rim = bpy.context.active_object
        rim.name = "Rim_Light"
        rim.data.energy = 120
        rim.data.size = 0.4
        rim.rotation_euler = (math.radians(-30), 0, math.radians(180))
        
    elif style == "cyber":
        # Neon cyberpunk lighting
        
        # Main cool light
        bpy.ops.object.light_add(type='AREA', location=(0.5, -1, 0.5))
        cool = bpy.context.active_object
        cool.name = "Cool_Light"
        cool.data.energy = 150
        cool.data.size = 0.6
        cool.data.color = (0.4, 0.6, 1.0)  # Blue
        cool.rotation_euler = (math.radians(45), 0, math.radians(30))
        
        # Warm accent
        bpy.ops.object.light_add(type='AREA', location=(-0.5, -0.8, 0.3))
        warm = bpy.context.active_object
        warm.name = "Warm_Light"
        warm.data.energy = 100
        warm.data.size = 0.4
        warm.data.color = (1.0, 0.3, 0.6)  # Pink/magenta
        warm.rotation_euler = (math.radians(60), 0, math.radians(-45))
        
        # Top highlight
        bpy.ops.object.light_add(type='POINT', location=(0, 0, 1.2))
        top = bpy.context.active_object
        top.name = "Top_Light"
        top.data.energy = 50
        top.data.color = (0.8, 0.9, 1.0)
        
    elif style == "dark":
        # Minimal dramatic lighting
        
        # Single strong directional
        bpy.ops.object.light_add(type='AREA', location=(0.8, -0.8, 0.6))
        main = bpy.context.active_object
        main.name = "Main_Light"
        main.data.energy = 250
        main.data.size = 0.3
        main.data.color = (1, 0.95, 0.9)
        main.rotation_euler = (math.radians(50), 0, math.radians(45))
        
        # Very subtle fill
        bpy.ops.object.light_add(type='AREA', location=(-0.5, 0, 0.4))
        fill = bpy.context.active_object
        fill.name = "Fill_Light"
        fill.data.energy = 20
        fill.data.size = 0.5


def setup_scene_preset(preset: str = "studio") -> None:
    """Configure full scene preset including background.
    
    Args:
        preset: 'studio', 'desk', 'dark_studio', 'neon_cyber', 'rack_bay'
    """
    # Set up world background
    world = bpy.context.scene.world
    if not world:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    
    node_output = nodes.new('ShaderNodeOutputWorld')
    node_output.location = (300, 0)
    
    node_bg = nodes.new('ShaderNodeBackground')
    node_bg.location = (0, 0)
    
    if preset in ["studio", "desk"]:
        # Clean gradient background
        node_bg.inputs['Color'].default_value = (0.18, 0.18, 0.2, 1)
        node_bg.inputs['Strength'].default_value = 0.5
        setup_scene_lighting("studio")
        
    elif preset == "dark_studio":
        node_bg.inputs['Color'].default_value = (0.02, 0.02, 0.03, 1)
        node_bg.inputs['Strength'].default_value = 0.2
        setup_scene_lighting("dark")
        
    elif preset == "neon_cyber":
        node_bg.inputs['Color'].default_value = (0.01, 0.02, 0.05, 1)
        node_bg.inputs['Strength'].default_value = 0.3
        setup_scene_lighting("cyber")
        
    elif preset == "rack_bay":
        node_bg.inputs['Color'].default_value = (0.05, 0.05, 0.05, 1)
        node_bg.inputs['Strength'].default_value = 0.3
        setup_scene_lighting("studio")
    
    links.new(node_bg.outputs['Background'], node_output.inputs['Surface'])


def setup_camera(
    target_location: tuple = (0, 0, 0),
    distance: float = 0.8,
    elevation: float = 25,
    azimuth: float = -30,
) -> bpy.types.Object:
    """Set up camera for rendering.
    
    Args:
        target_location: Point camera looks at
        distance: Distance from target
        elevation: Vertical angle in degrees
        azimuth: Horizontal angle in degrees
        
    Returns:
        Camera object
    """
    # Find or create camera
    camera = None
    for obj in bpy.data.objects:
        if obj.type == 'CAMERA':
            camera = obj
            break
    
    if not camera:
        bpy.ops.object.camera_add()
        camera = bpy.context.active_object
    
    camera.name = "RenderCamera"
    
    # Calculate camera position
    elev_rad = math.radians(elevation)
    azim_rad = math.radians(azimuth)
    
    x = target_location[0] + distance * math.cos(elev_rad) * math.sin(azim_rad)
    y = target_location[1] - distance * math.cos(elev_rad) * math.cos(azim_rad)
    z = target_location[2] + distance * math.sin(elev_rad)
    
    camera.location = (x, y, z)
    
    # Point at target
    direction = (
        target_location[0] - x,
        target_location[1] - y,
        target_location[2] - z,
    )
    
    # Calculate rotation
    rot_z = math.atan2(direction[0], -direction[1])
    rot_x = math.atan2(
        math.sqrt(direction[0]**2 + direction[1]**2),
        direction[2]
    )
    
    camera.rotation_euler = (rot_x, 0, rot_z)
    
    # Set as active camera
    bpy.context.scene.camera = camera
    
    return camera


def setup_render_settings(
    resolution_x: int = 1920,
    resolution_y: int = 1080,
    samples: int = 128,
    use_denoiser: bool = True,
    transparent_bg: bool = False,
) -> None:
    """Configure render settings.
    
    Args:
        resolution_x: Output width
        resolution_y: Output height
        samples: Render samples (Cycles)
        use_denoiser: Enable denoising
        transparent_bg: Transparent background
    """
    scene = bpy.context.scene
    
    # Use Cycles for quality
    scene.render.engine = 'CYCLES'
    
    # Try to use GPU if available
    prefs = bpy.context.preferences.addons.get('cycles')
    if prefs:
        prefs.preferences.compute_device_type = 'CUDA'  # or 'OPTIX', 'HIP', 'METAL'
        bpy.context.scene.cycles.device = 'GPU'
    
    # Render settings
    scene.render.resolution_x = resolution_x
    scene.render.resolution_y = resolution_y
    scene.render.resolution_percentage = 100
    
    scene.cycles.samples = samples
    scene.cycles.use_denoising = use_denoiser
    
    # Transparent background
    if transparent_bg:
        scene.render.film_transparent = True
    else:
        scene.render.film_transparent = False
    
    # Output format
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if transparent_bg else 'RGB'
    scene.render.image_settings.compression = 15


def render_still(
    output_path: str,
    camera_azimuth: float = -30,
    camera_elevation: float = 25,
    camera_distance: float = 0.8,
) -> bool:
    """Render a single still image.
    
    Args:
        output_path: Output file path
        camera_azimuth: Camera horizontal angle
        camera_elevation: Camera vertical angle
        camera_distance: Camera distance from origin
        
    Returns:
        True if render successful
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    setup_camera(
        target_location=(0, 0, 0),
        distance=camera_distance,
        elevation=camera_elevation,
        azimuth=camera_azimuth,
    )
    
    bpy.context.scene.render.filepath = output_path
    
    try:
        bpy.ops.render.render(write_still=True)
        print(f"Still rendered: {output_path}")
        return True
    except Exception as e:
        print(f"Render failed: {e}")
        return False


def render_stills(
    output_dir: str,
    angles: list[tuple[float, float]] = None,
    camera_distance: float = 0.8,
) -> list[str]:
    """Render multiple still images at different angles.
    
    Args:
        output_dir: Output directory
        angles: List of (azimuth, elevation) tuples
        camera_distance: Camera distance
        
    Returns:
        List of rendered file paths
    """
    if angles is None:
        angles = [
            (-30, 25),   # Front-left
            (30, 25),    # Front-right
            (0, 45),     # Top-front
            (0, 5),      # Front straight
        ]
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    rendered = []
    
    for i, (azimuth, elevation) in enumerate(angles):
        output_path = str(output_dir / f"still_{i:02d}.png")
        if render_still(output_path, azimuth, elevation, camera_distance):
            rendered.append(output_path)
    
    return rendered


def render_turntable(
    output_dir: str,
    frames: int = 120,
    duration_seconds: float = 6.0,
    camera_elevation: float = 20,
    camera_distance: float = 0.8,
    output_format: str = "mp4",
) -> Optional[str]:
    """Render turntable animation.
    
    Args:
        output_dir: Output directory
        frames: Total frames
        duration_seconds: Video duration
        camera_elevation: Camera vertical angle
        camera_distance: Camera distance
        output_format: 'mp4' or 'frames'
        
    Returns:
        Path to video file or frame directory
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    scene = bpy.context.scene
    
    # Set frame range
    scene.frame_start = 1
    scene.frame_end = frames
    fps = int(frames / duration_seconds)
    scene.render.fps = fps
    
    # Set up camera
    camera = setup_camera(
        target_location=(0, 0, 0),
        distance=camera_distance,
        elevation=camera_elevation,
        azimuth=0,
    )
    
    # Create empty at origin for camera to orbit around
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
    pivot = bpy.context.active_object
    pivot.name = "CameraPivot"
    
    # Parent camera to pivot
    camera.parent = pivot
    
    # Animate pivot rotation
    pivot.rotation_euler = (0, 0, 0)
    pivot.keyframe_insert(data_path="rotation_euler", frame=1)
    
    pivot.rotation_euler = (0, 0, math.radians(360))
    pivot.keyframe_insert(data_path="rotation_euler", frame=frames)
    
    # Set interpolation to linear
    if pivot.animation_data and pivot.animation_data.action:
        for fcurve in pivot.animation_data.action.fcurves:
            for kp in fcurve.keyframe_points:
                kp.interpolation = 'LINEAR'
    
    if output_format == "mp4":
        # Render to video
        scene.render.image_settings.file_format = 'FFMPEG'
        scene.render.ffmpeg.format = 'MPEG4'
        scene.render.ffmpeg.codec = 'H264'
        scene.render.ffmpeg.constant_rate_factor = 'HIGH'
        scene.render.ffmpeg.audio_codec = 'NONE'
        
        video_path = str(output_dir / "turntable.mp4")
        scene.render.filepath = video_path
        
        try:
            bpy.ops.render.render(animation=True)
            print(f"Turntable video rendered: {video_path}")
            return video_path
        except Exception as e:
            print(f"Video render failed: {e}")
            return None
    else:
        # Render to PNG frames
        frames_dir = output_dir / "frames"
        frames_dir.mkdir(exist_ok=True)
        
        scene.render.image_settings.file_format = 'PNG'
        scene.render.filepath = str(frames_dir / "frame_")
        
        try:
            bpy.ops.render.render(animation=True)
            print(f"Turntable frames rendered to: {frames_dir}")
            return str(frames_dir)
        except Exception as e:
            print(f"Frame render failed: {e}")
            return None


def cleanup_render_objects() -> None:
    """Remove temporary render objects (camera pivots, etc.)."""
    for obj in bpy.data.objects:
        if obj.name.startswith("CameraPivot"):
            bpy.data.objects.remove(obj, do_unlink=True)
