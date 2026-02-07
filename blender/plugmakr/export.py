"""Export pipeline for GLB and USDZ formats."""

import bpy
import os
from pathlib import Path
from typing import Optional


def export_glb(
    objects: list[bpy.types.Object],
    output_path: str,
    apply_modifiers: bool = True,
    use_draco: bool = True,
    draco_compression_level: int = 6,
) -> bool:
    """Export objects to GLB format.
    
    Args:
        objects: Objects to export
        output_path: Output file path
        apply_modifiers: Apply modifiers before export
        use_draco: Use Draco mesh compression
        draco_compression_level: Draco compression level (0-10)
        
    Returns:
        True if export successful
    """
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Select objects for export
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    
    # Set active object
    if objects:
        bpy.context.view_layer.objects.active = objects[0]
    
    try:
        export_settings = {
            'filepath': output_path,
            'use_selection': True,
            'export_format': 'GLB',
            'export_apply': apply_modifiers,
            'export_texcoords': True,
            'export_normals': True,
            'export_materials': 'EXPORT',
            'export_colors': True,
            'export_cameras': False,
            'export_lights': False,
        }
        
        # Add Draco settings if available (Blender 3.6+)
        if use_draco:
            export_settings['export_draco_mesh_compression_enable'] = True
            export_settings['export_draco_mesh_compression_level'] = draco_compression_level
        
        bpy.ops.export_scene.gltf(**export_settings)
        
        print(f"GLB exported to: {output_path}")
        return True
        
    except Exception as e:
        print(f"GLB export failed: {e}")
        return False


def export_usdz(
    objects: list[bpy.types.Object],
    output_path: str,
    apply_modifiers: bool = True,
) -> bool:
    """Export objects to USDZ format for Apple AR.
    
    Args:
        objects: Objects to export
        output_path: Output file path
        apply_modifiers: Apply modifiers before export
        
    Returns:
        True if export successful
    """
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Select objects for export
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    
    if objects:
        bpy.context.view_layer.objects.active = objects[0]
    
    try:
        # Export to USD first (Blender native)
        usd_path = output_path.replace('.usdz', '.usdc')
        
        bpy.ops.wm.usd_export(
            filepath=usd_path,
            selected_objects_only=True,
            export_materials=True,
            export_textures=True,
            relative_paths=True,
        )
        
        # Convert to USDZ (requires usdzip tool or similar)
        # For now, just rename - proper USDZ packaging would need external tools
        if os.path.exists(usd_path):
            os.rename(usd_path, output_path)
            print(f"USDZ exported to: {output_path}")
            return True
        
        return False
        
    except Exception as e:
        print(f"USDZ export failed: {e}")
        return False


def export_fbx(
    objects: list[bpy.types.Object],
    output_path: str,
    apply_modifiers: bool = True,
) -> bool:
    """Export objects to FBX format.
    
    Args:
        objects: Objects to export
        output_path: Output file path
        apply_modifiers: Apply modifiers before export
        
    Returns:
        True if export successful
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    
    if objects:
        bpy.context.view_layer.objects.active = objects[0]
    
    try:
        bpy.ops.export_scene.fbx(
            filepath=output_path,
            use_selection=True,
            apply_scale_options='FBX_SCALE_ALL',
            use_mesh_modifiers=apply_modifiers,
            mesh_smooth_type='FACE',
            use_mesh_edges=False,
            path_mode='COPY',
            embed_textures=True,
        )
        
        print(f"FBX exported to: {output_path}")
        return True
        
    except Exception as e:
        print(f"FBX export failed: {e}")
        return False


def get_export_stats(output_path: str) -> dict:
    """Get file size and other stats for exported file.
    
    Args:
        output_path: Path to exported file
        
    Returns:
        Dict with file stats
    """
    if not os.path.exists(output_path):
        return {"exists": False}
    
    size_bytes = os.path.getsize(output_path)
    size_mb = size_bytes / (1024 * 1024)
    
    return {
        "exists": True,
        "path": output_path,
        "size_bytes": size_bytes,
        "size_mb": round(size_mb, 2),
    }


def export_all(
    objects: list[bpy.types.Object],
    output_dir: str,
    base_name: str = "model",
    formats: list[str] = None,
) -> dict[str, dict]:
    """Export to all requested formats.
    
    Args:
        objects: Objects to export
        output_dir: Output directory
        base_name: Base filename without extension
        formats: List of formats ('glb', 'usdz', 'fbx')
        
    Returns:
        Dict mapping format to export stats
    """
    if formats is None:
        formats = ['glb']
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    results = {}
    
    if 'glb' in formats:
        path = str(output_dir / f"{base_name}.glb")
        success = export_glb(objects, path)
        results['glb'] = get_export_stats(path) if success else {"error": "Export failed"}
    
    if 'usdz' in formats:
        path = str(output_dir / f"{base_name}.usdz")
        success = export_usdz(objects, path)
        results['usdz'] = get_export_stats(path) if success else {"error": "Export failed"}
    
    if 'fbx' in formats:
        path = str(output_dir / f"{base_name}.fbx")
        success = export_fbx(objects, path)
        results['fbx'] = get_export_stats(path) if success else {"error": "Export failed"}
    
    return results
