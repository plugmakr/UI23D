"""Geometry validation and quality gates."""

import bpy
import bmesh
import math
from typing import Optional
from dataclasses import dataclass


@dataclass
class ValidationResult:
    """Result of geometry validation."""
    
    valid: bool
    issues: list[str]
    warnings: list[str]
    polycount: int
    has_ngons: bool
    has_non_manifold: bool
    uv_coverage: float


def check_manifold(obj: bpy.types.Object) -> tuple[bool, int]:
    """Check if mesh is manifold (watertight).
    
    Args:
        obj: Mesh object to check
        
    Returns:
        Tuple of (is_manifold, non_manifold_edge_count)
    """
    if obj.type != 'MESH':
        return True, 0
    
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    
    non_manifold_count = 0
    for edge in bm.edges:
        if not edge.is_manifold:
            non_manifold_count += 1
    
    bm.free()
    
    return non_manifold_count == 0, non_manifold_count


def check_ngons(obj: bpy.types.Object) -> tuple[bool, int]:
    """Check for n-gons (faces with more than 4 vertices).
    
    Args:
        obj: Mesh object to check
        
    Returns:
        Tuple of (has_only_quads_tris, ngon_count)
    """
    if obj.type != 'MESH':
        return True, 0
    
    ngon_count = 0
    for poly in obj.data.polygons:
        if len(poly.vertices) > 4:
            ngon_count += 1
    
    return ngon_count == 0, ngon_count


def count_polygons(obj: bpy.types.Object) -> int:
    """Count total polygons in mesh.
    
    Args:
        obj: Mesh object
        
    Returns:
        Polygon count
    """
    if obj.type != 'MESH':
        return 0
    return len(obj.data.polygons)


def check_uv_coverage(obj: bpy.types.Object) -> float:
    """Check UV coverage (0-1 range usage).
    
    Args:
        obj: Mesh object
        
    Returns:
        Coverage ratio (0-1)
    """
    if obj.type != 'MESH':
        return 1.0
    
    mesh = obj.data
    if not mesh.uv_layers:
        return 0.0
    
    uv_layer = mesh.uv_layers.active
    if not uv_layer:
        return 0.0
    
    # Check if UVs are within 0-1 range
    in_range = 0
    total = 0
    
    for loop in mesh.loops:
        uv = uv_layer.data[loop.index].uv
        total += 1
        if 0 <= uv[0] <= 1 and 0 <= uv[1] <= 1:
            in_range += 1
    
    if total == 0:
        return 1.0
    
    return in_range / total


def check_dimensions(
    obj: bpy.types.Object,
    expected_width_mm: float,
    expected_height_mm: float,
    expected_depth_mm: float,
    tolerance_percent: float = 5.0,
) -> tuple[bool, dict]:
    """Check if object dimensions match expected spec.
    
    Args:
        obj: Mesh object
        expected_width_mm: Expected width in mm
        expected_height_mm: Expected height in mm
        expected_depth_mm: Expected depth in mm
        tolerance_percent: Allowed deviation percentage
        
    Returns:
        Tuple of (within_tolerance, dimension_report)
    """
    # Get actual dimensions (Blender units = meters)
    dims = obj.dimensions
    actual_width_mm = dims.x * 1000
    actual_height_mm = dims.y * 1000
    actual_depth_mm = dims.z * 1000
    
    tolerance = tolerance_percent / 100
    
    width_ok = abs(actual_width_mm - expected_width_mm) <= expected_width_mm * tolerance
    height_ok = abs(actual_height_mm - expected_height_mm) <= expected_height_mm * tolerance
    depth_ok = abs(actual_depth_mm - expected_depth_mm) <= expected_depth_mm * tolerance
    
    report = {
        "actual": {
            "width_mm": round(actual_width_mm, 2),
            "height_mm": round(actual_height_mm, 2),
            "depth_mm": round(actual_depth_mm, 2),
        },
        "expected": {
            "width_mm": expected_width_mm,
            "height_mm": expected_height_mm,
            "depth_mm": expected_depth_mm,
        },
        "within_tolerance": width_ok and height_ok and depth_ok,
    }
    
    return width_ok and height_ok and depth_ok, report


def validate_geometry(
    objects: list[bpy.types.Object],
    max_polycount: int = 100000,
    allow_ngons: bool = False,
    require_manifold: bool = True,
    min_uv_coverage: float = 0.9,
    expected_dimensions: Optional[dict] = None,
) -> ValidationResult:
    """Validate all geometry against quality gates.
    
    Args:
        objects: List of mesh objects to validate
        max_polycount: Maximum allowed total polygons
        allow_ngons: Whether to allow n-gons
        require_manifold: Whether to require manifold geometry
        min_uv_coverage: Minimum UV coverage ratio
        expected_dimensions: Optional dict with width_mm, height_mm, depth_mm
        
    Returns:
        ValidationResult with issues and warnings
    """
    issues = []
    warnings = []
    total_polycount = 0
    has_ngons = False
    has_non_manifold = False
    min_coverage = 1.0
    
    for obj in objects:
        if obj.type != 'MESH':
            continue
        
        # Polycount
        polycount = count_polygons(obj)
        total_polycount += polycount
        
        # N-gons
        no_ngons, ngon_count = check_ngons(obj)
        if not no_ngons:
            has_ngons = True
            if not allow_ngons:
                issues.append(f"{obj.name}: {ngon_count} n-gons detected")
            else:
                warnings.append(f"{obj.name}: {ngon_count} n-gons present")
        
        # Manifold
        is_manifold, non_manifold_count = check_manifold(obj)
        if not is_manifold:
            has_non_manifold = True
            if require_manifold:
                issues.append(f"{obj.name}: {non_manifold_count} non-manifold edges")
            else:
                warnings.append(f"{obj.name}: {non_manifold_count} non-manifold edges")
        
        # UV coverage
        coverage = check_uv_coverage(obj)
        min_coverage = min(min_coverage, coverage)
        if coverage < min_uv_coverage:
            warnings.append(f"{obj.name}: UV coverage {coverage:.1%} below threshold")
    
    # Total polycount check
    if total_polycount > max_polycount:
        issues.append(f"Total polycount {total_polycount} exceeds limit {max_polycount}")
    
    # Dimension check
    if expected_dimensions:
        # Find main chassis object
        chassis = None
        for obj in objects:
            if "chassis" in obj.name.lower():
                chassis = obj
                break
        
        if chassis:
            dims_ok, dims_report = check_dimensions(
                chassis,
                expected_dimensions.get("width", 100),
                expected_dimensions.get("height", 100),
                expected_dimensions.get("depth", 20),
            )
            if not dims_ok:
                issues.append(f"Chassis dimensions deviation: {dims_report}")
    
    valid = len(issues) == 0
    
    return ValidationResult(
        valid=valid,
        issues=issues,
        warnings=warnings,
        polycount=total_polycount,
        has_ngons=has_ngons,
        has_non_manifold=has_non_manifold,
        uv_coverage=min_coverage,
    )


def print_validation_report(result: ValidationResult) -> None:
    """Print validation report to console.
    
    Args:
        result: ValidationResult to print
    """
    print("\n" + "=" * 50)
    print("GEOMETRY VALIDATION REPORT")
    print("=" * 50)
    
    status = "✓ PASSED" if result.valid else "✗ FAILED"
    print(f"\nStatus: {status}")
    print(f"Total Polygons: {result.polycount:,}")
    print(f"Has N-gons: {result.has_ngons}")
    print(f"Has Non-manifold: {result.has_non_manifold}")
    print(f"UV Coverage: {result.uv_coverage:.1%}")
    
    if result.issues:
        print(f"\nIssues ({len(result.issues)}):")
        for issue in result.issues:
            print(f"  ✗ {issue}")
    
    if result.warnings:
        print(f"\nWarnings ({len(result.warnings)}):")
        for warning in result.warnings:
            print(f"  ⚠ {warning}")
    
    print("=" * 50 + "\n")
