'use client';

import { useState, useCallback } from 'react';
import { ImageUpload, GLBViewer, DeviceSpecEditor, JobStatusDisplay, DownloadLinks, UIGenerator } from '@/components';
import { DeviceSpec, JobProgress, JobResult, DEFAULT_DEVICE_SPEC } from '@/types';
import { api } from '@/lib/api';

type InputMode = 'upload' | 'generate';

export default function Home() {
    const [inputMode, setInputMode] = useState<InputMode>('upload');
    const [jobId, setJobId] = useState<string | null>(null);
    const [jobProgress, setJobProgress] = useState<JobProgress | null>(null);
    const [deviceSpec, setDeviceSpec] = useState<DeviceSpec>(DEFAULT_DEVICE_SPEC);
    const [modelUrl, setModelUrl] = useState<string | null>(null);
    const [outputs, setOutputs] = useState<JobResult['outputs'] | null>(null);

    const [isUploading, setIsUploading] = useState(false);
    const [isGenerating, setIsGenerating] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Handle image upload
    const handleUpload = useCallback(async (file: File) => {
        setIsUploading(true);
        setError(null);
        setModelUrl(null);
        setOutputs(null);

        try {
            const { job_id } = await api.uploadImage(file);
            setJobId(job_id);

            // Start polling for status
            await api.pollJobStatus(job_id, async (progress) => {
                setJobProgress(progress);

                // Fetch spec when ready
                if (progress.status === 'ready_for_edit') {
                    try {
                        const spec = await api.getDeviceSpec(job_id);
                        setDeviceSpec(spec);
                    } catch (e) {
                        console.error('Failed to fetch spec:', e);
                    }
                }
            });
        } catch (e: any) {
            setError(e.message || 'Upload failed');
        } finally {
            setIsUploading(false);
        }
    }, []);

    // Handle generated image ready (from UIGenerator)
    const handleGeneratedImageReady = useCallback(async (generatedJobId: string) => {
        setJobId(generatedJobId);
        setError(null);
        setModelUrl(null);
        setOutputs(null);

        try {
            // Poll for analysis completion
            await api.pollJobStatus(generatedJobId, async (progress) => {
                setJobProgress(progress);

                if (progress.status === 'ready_for_edit') {
                    try {
                        const spec = await api.getDeviceSpec(generatedJobId);
                        setDeviceSpec(spec);
                    } catch (e) {
                        console.error('Failed to fetch spec:', e);
                    }
                }
            });
        } catch (e: any) {
            setError(e.message || 'Analysis failed');
        }
    }, []);

    // Handle spec changes
    const handleSpecChange = useCallback(async (newSpec: DeviceSpec) => {
        setDeviceSpec(newSpec);

        // Debounce API updates
        if (jobId) {
            try {
                await api.updateDeviceSpec(jobId, newSpec);
            } catch (e: any) {
                console.error('Failed to update spec:', e);
            }
        }
    }, [jobId]);

    // Handle generation trigger
    const handleGenerate = useCallback(async () => {
        if (!jobId) return;

        setIsGenerating(true);
        setError(null);

        try {
            await api.generateModel(jobId, {
                render_turntable: true,
                render_stills: true,
                scene_preset: deviceSpec.lighting_style,
            });

            // Poll for completion
            await api.pollJobStatus(jobId, async (progress) => {
                setJobProgress(progress);

                if (progress.status === 'completed') {
                    // Fetch result
                    const result = await api.getJobResult(jobId);
                    setOutputs(result.outputs);

                    if (result.outputs.glb) {
                        setModelUrl(result.outputs.glb);
                    }
                }
            });
        } catch (e: any) {
            setError(e.message || 'Generation failed');
        } finally {
            setIsGenerating(false);
        }
    }, [jobId, deviceSpec.lighting_style]);

    return (
        <main className="min-h-screen">
            {/* Header */}
            <header className="border-b border-surface-700 bg-surface-900/50 backdrop-blur-xl">
                <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-primary-500 to-purple-600 flex items-center justify-center">
                            <span className="text-xl">🎨</span>
                        </div>
                        <div>
                            <h1 className="text-xl font-bold text-white">UI23D</h1>
                            <p className="text-xs text-gray-400">UI → 3D Product Models</p>
                        </div>
                    </div>

                    <nav className="flex items-center gap-4">
                        <a href="#" className="text-sm text-gray-400 hover:text-white transition-colors">
                            Docs
                        </a>
                        <a href="#" className="text-sm text-gray-400 hover:text-white transition-colors">
                            API
                        </a>
                    </nav>
                </div>
            </header>

            {/* Main Content */}
            <div className="max-w-7xl mx-auto px-4 py-8">
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">

                    {/* Left Column - Input & Editor */}
                    <div className="lg:col-span-1 space-y-6">
                        {/* Input Mode Tabs */}
                        <div className="glass rounded-xl p-1 flex">
                            <button
                                onClick={() => setInputMode('upload')}
                                className={`flex-1 py-2.5 px-4 rounded-lg text-sm font-medium transition-all flex items-center justify-center gap-2
                                    ${inputMode === 'upload'
                                        ? 'bg-primary-600 text-white shadow-lg'
                                        : 'text-gray-400 hover:text-white'
                                    }
                                `}
                            >
                                <span>📤</span> Upload Image
                            </button>
                            <button
                                onClick={() => setInputMode('generate')}
                                className={`flex-1 py-2.5 px-4 rounded-lg text-sm font-medium transition-all flex items-center justify-center gap-2
                                    ${inputMode === 'generate'
                                        ? 'bg-gradient-to-r from-pink-600 to-purple-600 text-white shadow-lg'
                                        : 'text-gray-400 hover:text-white'
                                    }
                                `}
                            >
                                <span>✨</span> Generate UI
                            </button>
                        </div>

                        {/* Upload Mode */}
                        {inputMode === 'upload' && (
                            <section className="glass rounded-xl p-6">
                                <h2 className="text-lg font-semibold text-white mb-4">
                                    1. Upload UI Screenshot
                                </h2>
                                <ImageUpload onUpload={handleUpload} isUploading={isUploading} />
                            </section>
                        )}

                        {/* Generate Mode */}
                        {inputMode === 'generate' && (
                            <section className="glass rounded-xl p-6">
                                <h2 className="text-lg font-semibold text-white mb-4">
                                    1. Generate UI Design
                                </h2>
                                <UIGenerator
                                    onImageReady={handleGeneratedImageReady}
                                    isGenerating={isGenerating}
                                    setIsGenerating={setIsGenerating}
                                />
                            </section>
                        )}

                        {/* Job Status */}
                        {jobProgress && (
                            <JobStatusDisplay
                                progress={jobProgress}
                                onGenerate={handleGenerate}
                                isGenerating={isGenerating}
                            />
                        )}

                        {/* Error Display */}
                        {error && (
                            <div className="p-4 bg-red-900/30 border border-red-800 rounded-xl">
                                <p className="text-sm text-red-300">{error}</p>
                            </div>
                        )}

                        {/* DeviceSpec Editor */}
                        {jobProgress?.status === 'ready_for_edit' && (
                            <section className="glass rounded-xl p-6">
                                <h2 className="text-lg font-semibold text-white mb-4">
                                    2. Customize Device
                                </h2>
                                <DeviceSpecEditor
                                    spec={deviceSpec}
                                    onChange={handleSpecChange}
                                    disabled={isGenerating}
                                />
                            </section>
                        )}
                    </div>

                    {/* Right Column - 3D Preview & Downloads */}
                    <div className="lg:col-span-2 space-y-6">
                        {/* 3D Preview */}
                        <section>
                            <h2 className="text-lg font-semibold text-white mb-4">
                                3D Preview
                            </h2>
                            <GLBViewer modelUrl={modelUrl} className="h-[500px]" />
                        </section>

                        {/* Downloads */}
                        {outputs && Object.keys(outputs).length > 0 && (
                            <DownloadLinks outputs={outputs} />
                        )}

                        {/* Instructions */}
                        {!jobId && (
                            <div className="glass rounded-xl p-8 text-center">
                                <div className="text-4xl mb-4">🚀</div>
                                <h3 className="text-lg font-medium text-white mb-2">
                                    Transform Any UI into 3D
                                </h3>
                                <p className="text-sm text-gray-400 max-w-md mx-auto">
                                    Upload a screenshot of your VST plugin, app, or device interface —
                                    or use AI to generate a UI design from a text prompt.
                                    Our AI will analyze it and create a production-ready 3D product model.
                                </p>
                            </div>
                        )}
                    </div>
                </div>
            </div>

            {/* Footer */}
            <footer className="border-t border-surface-700 mt-16">
                <div className="max-w-7xl mx-auto px-4 py-6 text-center text-sm text-gray-500">
                    UI23D &copy; 2024 · Transform UI Screenshots to 3D Models
                </div>
            </footer>
        </main>
    );
}
