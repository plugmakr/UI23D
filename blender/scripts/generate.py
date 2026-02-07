#!/usr/bin/env python3
"""Main CLI entry point for Blender headless generation.

Usage:
    blender --background --python generate.py -- \
        --spec device_spec.json \
        --ui-texture ui.png \
        --output-dir ./output \
        [--render-turntable] \
        [--render-stills] \
        [--export-usdz] \
        [--scene-preset studio] \
        [--validate-only]
"""

import argparse
import json
import sys
import os

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy

from plugmakr.chassis import create_chassis, add_screws, add_rack_ears, add_vents
from plugmakr.controls import place_controls_from_spec
from plugmakr.screen import create_screen_assembly
from plugmakr.materials import apply_materials_to_device
from plugmakr.export import export_all
from plugmakr.render import (
    setup_scene_preset,
    setup_render_settings,
    render_stills,
    render_turntable,
    cleanup_render_objects,
)
from plugmakr.validation import validate_geometry, print_validation_report


def clear_scene():
    """Clear default scene objects."""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    
    # Clear orphan data
    for block in bpy.data.meshes:
        if block.users == 0:
            bpy.data.meshes.remove(block)
    for block in bpy.data.materials:
        if block.users == 0:
            bpy.data.materials.remove(block)


def generate_device(spec: dict, ui_texture_path: str = None) -> list:
    """Generate complete device from DeviceSpec.
    
    Args:
        spec: DeviceSpec dictionary
        ui_texture_path: Path to UI texture image
        
    Returns:
        List of created objects
    """
    all_objects = []
    
    # Extract dimensions
    dims = spec.get("dimensions_mm", {})
    width = dims.get("width", 420)
    height = dims.get("height", 280)
    depth = dims.get("depth", 38)
    
    screen_spec = spec.get("screen", {})
    inset = screen_spec.get("inset_mm", 1.5)
    glass_thickness = screen_spec.get("glass_thickness_mm", 1.2)
    
    # Create chassis
    chassis = create_chassis(
        width_mm=width,
        height_mm=height,
        depth_mm=depth,
        corner_radius_mm=spec.get("corner_radius_mm", 8),
        bevel_mm=spec.get("bevel_mm", 2),
        screen_inset_mm=inset,
    )
    all_objects.append(chassis)
    
    # Create screen assembly
    screen_assembly = create_screen_assembly(
        width_mm=width,
        height_mm=height,
        inset_mm=inset,
        glass_thickness_mm=glass_thickness,
        ui_texture_path=ui_texture_path,
    )
    all_objects.append(screen_assembly["screen"])
    all_objects.append(screen_assembly["glass"])
    
    # Create controls
    controls = spec.get("controls", [])
    if controls:
        control_objects = place_controls_from_spec(
            controls=controls,
            chassis_width_mm=width,
            chassis_height_mm=height,
        )
        all_objects.extend(control_objects)
    else:
        control_objects = []
    
    # Add optional features
    options = spec.get("options", {})
    
    if options.get("rack_ears", False):
        ears = add_rack_ears(chassis, width, height)
        all_objects.extend(ears)
    
    if options.get("screws", True):
        # Default screw positions at corners
        screw_positions = [
            (0.05, 0.05),
            (0.95, 0.05),
            (0.05, 0.95),
            (0.95, 0.95),
        ]
        screws = add_screws(chassis, screw_positions)
        all_objects.extend(screws)
    
    if options.get("vents", False):
        vents = add_vents(chassis, (0.5, 0.85))
        all_objects.extend(vents)
    
    # Apply materials
    chassis_mat = spec.get("chassis_material", {})
    apply_materials_to_device(
        chassis=chassis,
        screen=screen_assembly["screen"],
        glass=screen_assembly["glass"],
        controls=control_objects,
        chassis_spec=chassis_mat,
        screen_spec=screen_spec,
        accent_color=spec.get("accent_color", "#5a7cff"),
        ui_texture_path=ui_texture_path,
    )
    
    return all_objects


def main():
    """Main entry point."""
    # Parse arguments after "--"
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    
    parser = argparse.ArgumentParser(description="Generate 3D device from DeviceSpec")
    parser.add_argument("--spec", required=True, help="Path to DeviceSpec JSON")
    parser.add_argument("--ui-texture", required=True, help="Path to UI texture image")
    parser.add_argument("--output-dir", required=True, help="Output directory")
    parser.add_argument("--scene-preset", default="studio", 
                        choices=["studio", "desk", "dark_studio", "neon_cyber", "rack_bay"],
                        help="Scene lighting preset")
    parser.add_argument("--render-turntable", action="store_true", help="Render turntable video")
    parser.add_argument("--render-stills", action="store_true", help="Render still images")
    parser.add_argument("--export-usdz", action="store_true", help="Export USDZ (Apple AR)")
    parser.add_argument("--validate-only", action="store_true", help="Only validate, no export")
    parser.add_argument("--resolution", default="1920x1080", help="Render resolution")
    parser.add_argument("--samples", type=int, default=64, help="Render samples")
    
    args = parser.parse_args(argv)
    
    # Load DeviceSpec
    with open(args.spec, 'r') as f:
        spec = json.load(f)
    
    print(f"\n{'='*50}")
    print("PlugMakr 3D Generator")
    print(f"{'='*50}\n")
    print(f"Device Type: {spec.get('device_type', 'unknown')}")
    print(f"Dimensions: {spec.get('dimensions_mm', {})}")
    print(f"Scene Preset: {args.scene_preset}")
    print()
    
    # Clear scene
    clear_scene()
    
    # Generate device
    print("Generating geometry...")
    objects = generate_device(spec, args.ui_texture)
    print(f"Created {len(objects)} objects")
    
    # Validate
    print("\nValidating geometry...")
    dims = spec.get("dimensions_mm", {})
    validation = validate_geometry(
        objects,
        max_polycount=100000,
        expected_dimensions={
            "width": dims.get("width", 420),
            "height": dims.get("height", 280),
            "depth": dims.get("depth", 38),
        },
    )
    print_validation_report(validation)
    
    if not validation.valid:
        print("ERROR: Geometry validation failed!")
        if args.validate_only:
            sys.exit(1)
        else:
            print("Continuing despite validation issues...")
    
    if args.validate_only:
        print("Validation complete. Exiting.")
        sys.exit(0)
    
    # Set up scene
    print(f"Setting up {args.scene_preset} scene...")
    setup_scene_preset(args.scene_preset)
    
    # Parse resolution
    res_x, res_y = map(int, args.resolution.split('x'))
    setup_render_settings(
        resolution_x=res_x,
        resolution_y=res_y,
        samples=args.samples,
    )
    
    # Export
    print("\nExporting GLB...")
    formats = ['glb']
    if args.export_usdz:
        formats.append('usdz')
    
    export_results = export_all(objects, args.output_dir, "model", formats)
    for fmt, result in export_results.items():
        if result.get("exists"):
            print(f"  {fmt.upper()}: {result['path']} ({result['size_mb']} MB)")
        else:
            print(f"  {fmt.upper()}: FAILED - {result.get('error', 'Unknown error')}")
    
    # Render stills
    if args.render_stills:
        print("\nRendering stills...")
        stills = render_stills(args.output_dir)
        print(f"  Rendered {len(stills)} still images")
    
    # Render turntable
    if args.render_turntable:
        print("\nRendering turntable...")
        video = render_turntable(
            args.output_dir,
            frames=120,
            duration_seconds=6.0,
        )
        if video:
            print(f"  Video: {video}")
        else:
            print("  Video render failed!")
    
    # Cleanup
    cleanup_render_objects()
    
    print(f"\n{'='*50}")
    print("Generation complete!")
    print(f"Outputs: {args.output_dir}")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    main()
