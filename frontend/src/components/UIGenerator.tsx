'use client';

import { useState, useRef, useCallback } from 'react';

interface UIGeneratorProps {
    onImageReady: (jobId: string) => void;
    isGenerating: boolean;
    setIsGenerating: (v: boolean) => void;
}

const STYLE_OPTIONS = [
    { value: 'modern', label: 'Modern', icon: '✨', desc: 'Sleek gradients & rounded corners' },
    { value: 'retro', label: 'Retro', icon: '📻', desc: 'Vintage analog with wood & VU meters' },
    { value: 'minimal', label: 'Minimal', icon: '⬜', desc: 'Ultra-clean monochrome' },
    { value: 'neon', label: 'Neon Cyber', icon: '🌆', desc: 'Cyberpunk with glowing elements' },
    { value: 'industrial', label: 'Industrial', icon: '🔧', desc: 'Rugged metal & LEDs' },
];

const PRESET_PROMPTS = [
    { label: 'Synth Plugin', prompt: 'Professional synthesizer VST plugin with oscillator section, filter controls, ADSR envelopes, and modulation matrix' },
    { label: 'Compressor', prompt: 'Hardware-style compressor plugin with large VU meters, threshold, ratio, attack, release knobs' },
    { label: 'Equalizer', prompt: 'Parametric EQ plugin with frequency spectrum display and multiple band controls' },
    { label: 'Delay/Reverb', prompt: 'Delay and reverb plugin with time, feedback, mix controls and visual waveform display' },
    { label: 'Drum Machine', prompt: 'Drum machine interface with 16-step sequencer, pad grid, and sample selection' },
    { label: 'Audio Meter', prompt: 'Professional audio level meter with peak hold, RMS display, and loudness metering' },
];

export function UIGenerator({ onImageReady, isGenerating, setIsGenerating }: UIGeneratorProps) {
    const [prompt, setPrompt] = useState('');
    const [style, setStyle] = useState('modern');
    const [generatedImage, setGeneratedImage] = useState<string | null>(null);
    const [currentJobId, setCurrentJobId] = useState<string | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [editMode, setEditMode] = useState<'none' | 'crop' | 'adjust'>('none');

    // Adjustment values
    const [brightness, setBrightness] = useState(1.0);
    const [contrast, setContrast] = useState(1.0);
    const [saturation, setSaturation] = useState(1.0);

    const handleGenerate = useCallback(async () => {
        if (!prompt.trim()) {
            setError('Please enter a description');
            return;
        }

        setIsGenerating(true);
        setError(null);
        setGeneratedImage(null);

        try {
            const response = await fetch('/api/generate-ui', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    prompt: prompt.trim(),
                    style,
                    width: 1024,
                    height: 1024,
                }),
            });

            const data = await response.json();

            if (data.success && data.job_id) {
                setCurrentJobId(data.job_id);
                setGeneratedImage(data.image_url);
                // The backend auto-analyzes, so we can proceed
            } else {
                setError(data.error || 'Generation failed');
            }
        } catch (e: any) {
            setError(e.message || 'Network error');
        } finally {
            setIsGenerating(false);
        }
    }, [prompt, style, setIsGenerating]);

    const handleUseImage = useCallback(() => {
        if (currentJobId) {
            onImageReady(currentJobId);
        }
    }, [currentJobId, onImageReady]);

    const handleAdjust = useCallback(async () => {
        if (!currentJobId) return;

        try {
            await fetch('/api/edit/adjust', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    job_id: currentJobId,
                    brightness,
                    contrast,
                    saturation,
                }),
            });

            // Refresh image
            setGeneratedImage(`/api/job/${currentJobId}/image?t=${Date.now()}`);
        } catch (e) {
            console.error('Adjust failed:', e);
        }
    }, [currentJobId, brightness, contrast, saturation]);

    const handleReanalyze = useCallback(async () => {
        if (!currentJobId) return;

        setIsGenerating(true);
        try {
            await fetch(`/api/edit/reanalyze?job_id=${currentJobId}`, {
                method: 'POST',
            });
            // Wait for analysis then proceed
            onImageReady(currentJobId);
        } catch (e) {
            console.error('Reanalyze failed:', e);
        } finally {
            setIsGenerating(false);
        }
    }, [currentJobId, onImageReady, setIsGenerating]);

    return (
        <div className="space-y-6">
            {/* Prompt Input */}
            <div className="space-y-3">
                <label className="text-sm font-medium text-white">
                    Describe Your UI
                </label>
                <textarea
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    placeholder="e.g., Professional synthesizer plugin with 3 oscillators, filter section, and dual LFOs..."
                    rows={3}
                    className="w-full bg-surface-800 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-primary-500 focus:ring-1 focus:ring-primary-500 resize-none"
                    disabled={isGenerating}
                />
            </div>

            {/* Preset Prompts */}
            <div className="space-y-2">
                <label className="text-xs text-gray-400 uppercase tracking-wide">
                    Quick Presets
                </label>
                <div className="flex flex-wrap gap-2">
                    {PRESET_PROMPTS.map((preset) => (
                        <button
                            key={preset.label}
                            onClick={() => setPrompt(preset.prompt)}
                            className="px-3 py-1.5 text-xs bg-surface-800 hover:bg-surface-700 text-gray-300 rounded-lg transition-colors"
                            disabled={isGenerating}
                        >
                            {preset.label}
                        </button>
                    ))}
                </div>
            </div>

            {/* Style Selection */}
            <div className="space-y-2">
                <label className="text-xs text-gray-400 uppercase tracking-wide">
                    Visual Style
                </label>
                <div className="grid grid-cols-5 gap-2">
                    {STYLE_OPTIONS.map((opt) => (
                        <button
                            key={opt.value}
                            onClick={() => setStyle(opt.value)}
                            className={`
                flex flex-col items-center gap-1 p-2 rounded-lg transition-all
                ${style === opt.value
                                    ? 'bg-primary-600 text-white ring-2 ring-primary-400'
                                    : 'bg-surface-800 text-gray-400 hover:bg-surface-700'
                                }
              `}
                            disabled={isGenerating}
                            title={opt.desc}
                        >
                            <span className="text-lg">{opt.icon}</span>
                            <span className="text-xs">{opt.label}</span>
                        </button>
                    ))}
                </div>
            </div>

            {/* Generate Button */}
            <button
                onClick={handleGenerate}
                disabled={isGenerating || !prompt.trim()}
                className={`
          w-full py-3 rounded-xl font-semibold text-white flex items-center justify-center gap-2
          transition-all duration-200
          ${isGenerating || !prompt.trim()
                        ? 'bg-gray-600 cursor-not-allowed'
                        : 'bg-gradient-to-r from-pink-600 to-purple-600 hover:from-pink-500 hover:to-purple-500 hover:shadow-lg hover:shadow-purple-500/25'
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
                        <span>🎨</span>
                        Generate UI Design
                    </>
                )}
            </button>

            {/* Error */}
            {error && (
                <div className="p-3 bg-red-900/30 border border-red-800/50 rounded-lg">
                    <p className="text-sm text-red-300">{error}</p>
                </div>
            )}

            {/* Generated Image Preview */}
            {generatedImage && (
                <div className="space-y-4">
                    <div className="relative rounded-xl overflow-hidden bg-surface-800">
                        <img
                            src={generatedImage}
                            alt="Generated UI"
                            className="w-full"
                        />

                        {/* Edit Tools Overlay */}
                        {editMode === 'adjust' && (
                            <div className="absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-black/90 to-transparent">
                                <div className="space-y-3">
                                    <div className="flex items-center gap-3">
                                        <span className="text-xs text-gray-400 w-20">Brightness</span>
                                        <input
                                            type="range"
                                            min="0.5"
                                            max="1.5"
                                            step="0.05"
                                            value={brightness}
                                            onChange={(e) => setBrightness(parseFloat(e.target.value))}
                                            className="flex-1"
                                        />
                                        <span className="text-xs text-white w-10">{brightness.toFixed(2)}</span>
                                    </div>
                                    <div className="flex items-center gap-3">
                                        <span className="text-xs text-gray-400 w-20">Contrast</span>
                                        <input
                                            type="range"
                                            min="0.5"
                                            max="1.5"
                                            step="0.05"
                                            value={contrast}
                                            onChange={(e) => setContrast(parseFloat(e.target.value))}
                                            className="flex-1"
                                        />
                                        <span className="text-xs text-white w-10">{contrast.toFixed(2)}</span>
                                    </div>
                                    <div className="flex items-center gap-3">
                                        <span className="text-xs text-gray-400 w-20">Saturation</span>
                                        <input
                                            type="range"
                                            min="0"
                                            max="2"
                                            step="0.05"
                                            value={saturation}
                                            onChange={(e) => setSaturation(parseFloat(e.target.value))}
                                            className="flex-1"
                                        />
                                        <span className="text-xs text-white w-10">{saturation.toFixed(2)}</span>
                                    </div>
                                    <button
                                        onClick={handleAdjust}
                                        className="w-full py-2 bg-primary-600 hover:bg-primary-500 text-white text-sm rounded-lg transition-colors"
                                    >
                                        Apply Adjustments
                                    </button>
                                </div>
                            </div>
                        )}
                    </div>

                    {/* Edit Tools Bar */}
                    <div className="flex gap-2">
                        <button
                            onClick={() => setEditMode(editMode === 'adjust' ? 'none' : 'adjust')}
                            className={`flex-1 py-2 px-3 rounded-lg text-sm font-medium transition-colors flex items-center justify-center gap-2
                ${editMode === 'adjust' ? 'bg-primary-600 text-white' : 'bg-surface-800 text-gray-300 hover:bg-surface-700'}
              `}
                        >
                            <span>🎚️</span> Adjust
                        </button>
                        <button
                            onClick={handleReanalyze}
                            disabled={isGenerating}
                            className="flex-1 py-2 px-3 bg-surface-800 hover:bg-surface-700 text-gray-300 rounded-lg text-sm font-medium transition-colors flex items-center justify-center gap-2"
                        >
                            <span>🔄</span> Re-analyze
                        </button>
                    </div>

                    {/* Use This Design Button */}
                    <button
                        onClick={handleUseImage}
                        className="w-full py-3 bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-500 hover:to-emerald-500 text-white rounded-xl font-semibold flex items-center justify-center gap-2 transition-all hover:shadow-lg hover:shadow-green-500/25"
                    >
                        <span>✅</span>
                        Use This Design
                    </button>
                </div>
            )}
        </div>
    );
}
