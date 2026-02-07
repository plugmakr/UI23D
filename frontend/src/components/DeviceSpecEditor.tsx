'use client';

import { DeviceSpec, DeviceType, LightingStyle } from '@/types';

interface DeviceSpecEditorProps {
    spec: DeviceSpec;
    onChange: (spec: DeviceSpec) => void;
    disabled?: boolean;
}

export function DeviceSpecEditor({ spec, onChange, disabled = false }: DeviceSpecEditorProps) {
    const update = <K extends keyof DeviceSpec>(key: K, value: DeviceSpec[K]) => {
        onChange({ ...spec, [key]: value });
    };

    const updateDimensions = (key: keyof DeviceSpec['dimensions_mm'], value: number) => {
        onChange({
            ...spec,
            dimensions_mm: { ...spec.dimensions_mm, [key]: value },
        });
    };

    const updateChassis = (key: keyof DeviceSpec['chassis_material'], value: number | string) => {
        onChange({
            ...spec,
            chassis_material: { ...spec.chassis_material, [key]: value },
        });
    };

    const updateOptions = (key: keyof DeviceSpec['options'], value: boolean) => {
        onChange({
            ...spec,
            options: { ...spec.options, [key]: value },
        });
    };

    return (
        <div className={`space-y-6 ${disabled ? 'opacity-50 pointer-events-none' : ''}`}>
            {/* Device Type */}
            <Section title="Device Type">
                <select
                    value={spec.device_type}
                    onChange={(e) => update('device_type', e.target.value as DeviceType)}
                    className="w-full bg-surface-800 border border-surface-700 rounded-lg px-3 py-2 text-sm"
                >
                    <option value="desktop_plugin">Desktop Plugin (VST/AU)</option>
                    <option value="rack_unit">Rack Unit</option>
                    <option value="pedal">Pedal / Stomp Box</option>
                    <option value="tablet">Tablet App</option>
                    <option value="mobile_app">Mobile App</option>
                </select>
            </Section>

            {/* Dimensions */}
            <Section title="Dimensions (mm)">
                <div className="grid grid-cols-3 gap-3">
                    <SliderField
                        label="Width"
                        value={spec.dimensions_mm.width}
                        min={100}
                        max={800}
                        onChange={(v) => updateDimensions('width', v)}
                    />
                    <SliderField
                        label="Height"
                        value={spec.dimensions_mm.height}
                        min={50}
                        max={600}
                        onChange={(v) => updateDimensions('height', v)}
                    />
                    <SliderField
                        label="Depth"
                        value={spec.dimensions_mm.depth}
                        min={10}
                        max={100}
                        onChange={(v) => updateDimensions('depth', v)}
                    />
                </div>
            </Section>

            {/* Shape */}
            <Section title="Shape">
                <div className="grid grid-cols-2 gap-3">
                    <SliderField
                        label="Corner Radius"
                        value={spec.corner_radius_mm}
                        min={0}
                        max={30}
                        onChange={(v) => update('corner_radius_mm', v)}
                    />
                    <SliderField
                        label="Bevel"
                        value={spec.bevel_mm}
                        min={0}
                        max={8}
                        step={0.5}
                        onChange={(v) => update('bevel_mm', v)}
                    />
                </div>
            </Section>

            {/* Material */}
            <Section title="Chassis Material">
                <div className="space-y-3">
                    <div className="flex items-center gap-3">
                        <label className="text-xs text-gray-400 w-20">Color</label>
                        <input
                            type="color"
                            value={spec.chassis_material.base_color}
                            onChange={(e) => updateChassis('base_color', e.target.value)}
                            className="w-10 h-10 rounded cursor-pointer border-0"
                        />
                        <input
                            type="text"
                            value={spec.chassis_material.base_color}
                            onChange={(e) => updateChassis('base_color', e.target.value)}
                            className="flex-1 bg-surface-800 border border-surface-700 rounded px-2 py-1 text-sm font-mono"
                        />
                    </div>
                    <SliderField
                        label="Metallic"
                        value={spec.chassis_material.metallic}
                        min={0}
                        max={1}
                        step={0.05}
                        onChange={(v) => updateChassis('metallic', v)}
                    />
                    <SliderField
                        label="Roughness"
                        value={spec.chassis_material.roughness}
                        min={0}
                        max={1}
                        step={0.05}
                        onChange={(v) => updateChassis('roughness', v)}
                    />
                </div>
            </Section>

            {/* Accent Color */}
            <Section title="Accent Color">
                <div className="flex items-center gap-3">
                    <input
                        type="color"
                        value={spec.accent_color}
                        onChange={(e) => update('accent_color', e.target.value)}
                        className="w-10 h-10 rounded cursor-pointer border-0"
                    />
                    <input
                        type="text"
                        value={spec.accent_color}
                        onChange={(e) => update('accent_color', e.target.value)}
                        className="flex-1 bg-surface-800 border border-surface-700 rounded px-2 py-1 text-sm font-mono"
                    />
                </div>
            </Section>

            {/* Lighting */}
            <Section title="Lighting Style">
                <div className="flex gap-2">
                    {(['studio', 'cyber', 'dark'] as LightingStyle[]).map((style) => (
                        <button
                            key={style}
                            onClick={() => update('lighting_style', style)}
                            className={`
                flex-1 px-3 py-2 rounded-lg text-sm font-medium transition-colors
                ${spec.lighting_style === style
                                    ? 'bg-primary-600 text-white'
                                    : 'bg-surface-800 text-gray-400 hover:bg-surface-700'
                                }
              `}
                        >
                            {style.charAt(0).toUpperCase() + style.slice(1)}
                        </button>
                    ))}
                </div>
            </Section>

            {/* Options */}
            <Section title="Options">
                <div className="grid grid-cols-2 gap-2">
                    <Toggle
                        label="Screws"
                        checked={spec.options.screws}
                        onChange={(v) => updateOptions('screws', v)}
                    />
                    <Toggle
                        label="Rack Ears"
                        checked={spec.options.rack_ears}
                        onChange={(v) => updateOptions('rack_ears', v)}
                    />
                    <Toggle
                        label="Vents"
                        checked={spec.options.vents}
                        onChange={(v) => updateOptions('vents', v)}
                    />
                    <Toggle
                        label="Tilt Stand"
                        checked={spec.options.tilt_stand}
                        onChange={(v) => updateOptions('tilt_stand', v)}
                    />
                </div>
            </Section>

            {/* Controls Count */}
            <Section title="Controls">
                <p className="text-sm text-gray-400">
                    {spec.controls.length} control{spec.controls.length !== 1 ? 's' : ''} detected
                </p>
            </Section>
        </div>
    );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
    return (
        <div>
            <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                {title}
            </h3>
            {children}
        </div>
    );
}

interface SliderFieldProps {
    label: string;
    value: number;
    min: number;
    max: number;
    step?: number;
    onChange: (value: number) => void;
}

function SliderField({ label, value, min, max, step = 1, onChange }: SliderFieldProps) {
    return (
        <div>
            <div className="flex justify-between text-xs text-gray-400 mb-1">
                <span>{label}</span>
                <span className="font-mono">{value}</span>
            </div>
            <input
                type="range"
                value={value}
                min={min}
                max={max}
                step={step}
                onChange={(e) => onChange(parseFloat(e.target.value))}
                className="w-full"
            />
        </div>
    );
}

interface ToggleProps {
    label: string;
    checked: boolean;
    onChange: (checked: boolean) => void;
}

function Toggle({ label, checked, onChange }: ToggleProps) {
    return (
        <label className="flex items-center gap-2 cursor-pointer">
            <input
                type="checkbox"
                checked={checked}
                onChange={(e) => onChange(e.target.checked)}
                className="w-4 h-4 rounded border-surface-700 bg-surface-800 text-primary-600 focus:ring-primary-500"
            />
            <span className="text-sm text-gray-300">{label}</span>
        </label>
    );
}
