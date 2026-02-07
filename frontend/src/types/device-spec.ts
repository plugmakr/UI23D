/**
 * DeviceSpec types matching backend Pydantic models.
 */

export type DeviceType = 'desktop_plugin' | 'rack_unit' | 'pedal' | 'tablet' | 'mobile_app';
export type ControlType = 'knob' | 'slider' | 'button' | 'switch' | 'display';
export type ControlStyle = 'encoder' | 'pot' | 'fader' | 'push' | 'toggle' | 'led';
export type LightingStyle = 'studio' | 'cyber' | 'dark';

export interface DimensionsMM {
    width: number;
    height: number;
    depth: number;
}

export interface ScreenSpec {
    inset_mm: number;
    glass_thickness_mm: number;
    roughness: number;
    ior: number;
    emissive_strength: number;
}

export interface ChassisMaterial {
    base_color: string;
    metallic: number;
    roughness: number;
}

export interface ControlSpec {
    type: ControlType;
    x_norm: number;
    y_norm: number;
    radius_mm?: number;
    height_mm?: number;
    width_mm?: number;
    style?: ControlStyle;
    color?: string;
}

export interface DeviceOptions {
    rack_ears: boolean;
    screws: boolean;
    vents: boolean;
    tilt_stand: boolean;
}

export interface DeviceSpec {
    device_type: DeviceType;
    dimensions_mm: DimensionsMM;
    corner_radius_mm: number;
    bevel_mm: number;
    screen: ScreenSpec;
    chassis_material: ChassisMaterial;
    controls: ControlSpec[];
    lighting_style: LightingStyle;
    accent_color: string;
    options: DeviceOptions;
}

// Default DeviceSpec for initialization
export const DEFAULT_DEVICE_SPEC: DeviceSpec = {
    device_type: 'desktop_plugin',
    dimensions_mm: { width: 420, height: 280, depth: 38 },
    corner_radius_mm: 8,
    bevel_mm: 2,
    screen: {
        inset_mm: 1.5,
        glass_thickness_mm: 1.2,
        roughness: 0.06,
        ior: 1.5,
        emissive_strength: 0.5,
    },
    chassis_material: {
        base_color: '#1c1c1f',
        metallic: 0.7,
        roughness: 0.35,
    },
    controls: [],
    lighting_style: 'studio',
    accent_color: '#5a7cff',
    options: {
        rack_ears: false,
        screws: true,
        vents: false,
        tilt_stand: false,
    },
};
