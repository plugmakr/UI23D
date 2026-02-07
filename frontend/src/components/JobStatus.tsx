'use client';

import { JobProgress, JobStatus } from '@/types';

interface JobStatusDisplayProps {
    progress: JobProgress | null;
    onGenerate: () => void;
    isGenerating: boolean;
}

// Detailed stage configurations with descriptions
const STATUS_CONFIG: Record<JobStatus, {
    label: string;
    color: string;
    description: string;
    icon: string;
}> = {
    pending: {
        label: 'Pending',
        color: 'bg-gray-500',
        description: 'Your job is queued and will start shortly.',
        icon: '⏳'
    },
    analyzing: {
        label: 'AI Vision Analysis',
        color: 'bg-blue-500',
        description: 'Our AI is examining your UI image to detect controls, dimensions, and layout.',
        icon: '🔍'
    },
    ready_for_edit: {
        label: 'Ready for Editing',
        color: 'bg-green-500',
        description: 'Analysis complete! Review and customize the detected parameters below.',
        icon: '✏️'
    },
    generating: {
        label: 'Generating 3D Model',
        color: 'bg-purple-500',
        description: 'Building parametric geometry in Blender...',
        icon: '🔧'
    },
    rendering: {
        label: 'Rendering',
        color: 'bg-orange-500',
        description: 'Creating high-quality renders and animations...',
        icon: '🎬'
    },
    completed: {
        label: 'Complete',
        color: 'bg-green-600',
        description: 'Your 3D model is ready! Download files below.',
        icon: '✅'
    },
    failed: {
        label: 'Failed',
        color: 'bg-red-500',
        description: 'Something went wrong. Please try again.',
        icon: '❌'
    },
};

// Detailed sub-stage descriptions for generating phase
const GENERATING_STAGES: Record<string, { step: number; description: string }> = {
    'initializing': { step: 1, description: 'Setting up Blender scene...' },
    'creating_chassis': { step: 2, description: 'Building device chassis with bevels and corners...' },
    'creating_screen': { step: 3, description: 'Adding screen plane and glass overlay...' },
    'placing_controls': { step: 4, description: 'Positioning knobs, sliders, and buttons...' },
    'applying_materials': { step: 5, description: 'Applying PBR materials and textures...' },
    'applying_ui_texture': { step: 6, description: 'Mapping your UI image to the screen...' },
    'validating': { step: 7, description: 'Running geometry quality checks...' },
    'exporting_glb': { step: 8, description: 'Exporting optimized GLB file...' },
    'exporting_usdz': { step: 9, description: 'Creating USDZ for Apple AR...' },
    'rendering_stills': { step: 10, description: 'Rendering product shots...' },
    'rendering_turntable': { step: 11, description: 'Creating 360° turntable animation...' },
    'encoding_video': { step: 12, description: 'Encoding MP4 video...' },
    'complete': { step: 13, description: 'Finalizing outputs...' },
};

export function JobStatusDisplay({ progress, onGenerate, isGenerating }: JobStatusDisplayProps) {
    if (!progress) return null;

    const config = STATUS_CONFIG[progress.status];
    const stageInfo = progress.current_stage
        ? GENERATING_STAGES[progress.current_stage]
        : null;

    return (
        <div className="glass rounded-xl p-5 space-y-4">
            {/* Status Header */}
            <div className="flex items-start gap-3">
                <div className={`w-10 h-10 rounded-lg ${config.color} flex items-center justify-center text-xl`}>
                    {config.icon}
                </div>
                <div className="flex-1">
                    <div className="flex items-center justify-between">
                        <h3 className="font-semibold text-white">{config.label}</h3>
                        {(progress.status === 'analyzing' ||
                            progress.status === 'generating' ||
                            progress.status === 'rendering') && (
                                <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full spinner" />
                            )}
                    </div>
                    <p className="text-sm text-gray-400 mt-0.5">{config.description}</p>
                </div>
            </div>

            {/* Progress Section */}
            {(progress.status === 'analyzing' ||
                progress.status === 'generating' ||
                progress.status === 'rendering') && (
                    <div className="space-y-3">
                        {/* Current Stage */}
                        {stageInfo && (
                            <div className="flex items-center gap-2 text-sm">
                                <span className="text-blue-400 font-medium">Step {stageInfo.step}:</span>
                                <span className="text-gray-300">{stageInfo.description}</span>
                            </div>
                        )}

                        {/* Progress Bar */}
                        <div className="space-y-1.5">
                            <div className="flex justify-between items-center text-xs">
                                <span className="text-gray-500 uppercase tracking-wide">Progress</span>
                                <span className="font-mono text-gray-400">{Math.round(progress.progress)}%</span>
                            </div>
                            <div className="h-2.5 bg-surface-800 rounded-full overflow-hidden">
                                <div
                                    className="h-full bg-gradient-to-r from-blue-600 via-purple-500 to-pink-500 transition-all duration-500 ease-out"
                                    style={{ width: `${progress.progress}%` }}
                                />
                            </div>
                        </div>

                        {/* Estimated Time (optional placeholder) */}
                        {progress.status === 'generating' && progress.progress > 0 && progress.progress < 100 && (
                            <p className="text-xs text-gray-500 text-center">
                                Hang tight! 3D generation typically takes 30-60 seconds.
                            </p>
                        )}
                    </div>
                )}

            {/* Error Message */}
            {progress.status === 'failed' && progress.error && (
                <div className="p-3 bg-red-900/30 border border-red-800/50 rounded-lg">
                    <div className="flex items-start gap-2">
                        <span className="text-red-400">⚠️</span>
                        <div>
                            <p className="text-sm font-medium text-red-300">Error Details</p>
                            <p className="text-sm text-red-400/80 mt-1">{progress.error}</p>
                        </div>
                    </div>
                </div>
            )}

            {/* Generate Button */}
            {progress.status === 'ready_for_edit' && (
                <button
                    onClick={onGenerate}
                    disabled={isGenerating}
                    className={`
                        w-full py-3.5 rounded-xl font-semibold text-white
                        transition-all duration-200 flex items-center justify-center gap-2
                        ${isGenerating
                            ? 'bg-gray-600 cursor-not-allowed'
                            : 'bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-500 hover:to-purple-500 hover:shadow-lg hover:shadow-purple-500/25'
                        }
                    `}
                >
                    {isGenerating ? (
                        <>
                            <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full spinner" />
                            Generating...
                        </>
                    ) : (
                        <>
                            <span>🚀</span>
                            Generate 3D Model
                        </>
                    )}
                </button>
            )}

            {/* Completed State */}
            {progress.status === 'completed' && (
                <div className="p-3 bg-green-900/20 border border-green-800/30 rounded-lg text-center">
                    <p className="text-sm text-green-400">
                        🎉 Your 3D model is ready! Scroll down to preview and download.
                    </p>
                </div>
            )}
        </div>
    );
}

interface DownloadLinksProps {
    outputs: {
        glb?: string;
        usdz?: string;
        turntable_mp4?: string;
        stills?: string[];
    };
}

export function DownloadLinks({ outputs }: DownloadLinksProps) {
    if (!outputs || Object.keys(outputs).length === 0) return null;

    return (
        <div className="glass rounded-xl p-5 space-y-4">
            <h3 className="font-semibold text-white flex items-center gap-2">
                <span>📥</span> Download Your Assets
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {outputs.glb && (
                    <DownloadButton
                        href={outputs.glb}
                        label="GLB Model"
                        sublabel="For web & Unity"
                        icon="📦"
                    />
                )}
                {outputs.usdz && (
                    <DownloadButton
                        href={outputs.usdz}
                        label="USDZ"
                        sublabel="Apple AR Ready"
                        icon="📱"
                    />
                )}
                {outputs.turntable_mp4 && (
                    <DownloadButton
                        href={outputs.turntable_mp4}
                        label="Turntable"
                        sublabel="360° MP4 Video"
                        icon="🎬"
                    />
                )}
            </div>

            {outputs.stills && outputs.stills.length > 0 && (
                <div>
                    <p className="text-xs text-gray-400 mb-2 uppercase tracking-wide">Product Shots</p>
                    <div className="grid grid-cols-4 gap-2">
                        {outputs.stills.map((url, i) => (
                            <a
                                key={i}
                                href={url}
                                download
                                className="aspect-square bg-surface-800 rounded-lg overflow-hidden hover:ring-2 ring-primary-500 transition-all group"
                            >
                                <img
                                    src={url}
                                    alt={`Still ${i + 1}`}
                                    className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                                />
                            </a>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}

interface DownloadButtonProps {
    href: string;
    label: string;
    sublabel: string;
    icon: string;
}

function DownloadButton({ href, label, sublabel, icon }: DownloadButtonProps) {
    return (
        <a
            href={href}
            download
            className="flex items-center gap-3 p-3 bg-surface-800 hover:bg-surface-700 rounded-xl transition-all hover:shadow-lg group"
        >
            <span className="text-2xl group-hover:scale-110 transition-transform">{icon}</span>
            <div>
                <span className="text-sm font-medium text-white block">{label}</span>
                <span className="text-xs text-gray-500">{sublabel}</span>
            </div>
        </a>
    );
}
