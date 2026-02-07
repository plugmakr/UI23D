'use client';

import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';

interface ImageUploadProps {
    onUpload: (file: File) => void;
    isUploading: boolean;
}

export function ImageUpload({ onUpload, isUploading }: ImageUploadProps) {
    const [preview, setPreview] = useState<string | null>(null);

    const onDrop = useCallback(
        (acceptedFiles: File[]) => {
            const file = acceptedFiles[0];
            if (file) {
                // Create preview
                const reader = new FileReader();
                reader.onload = () => {
                    setPreview(reader.result as string);
                };
                reader.readAsDataURL(file);

                // Trigger upload
                onUpload(file);
            }
        },
        [onUpload]
    );

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: {
            'image/png': ['.png'],
            'image/jpeg': ['.jpg', '.jpeg'],
        },
        maxFiles: 1,
        disabled: isUploading,
    });

    return (
        <div className="w-full">
            <div
                {...getRootProps()}
                className={`
          dropzone rounded-xl p-8 text-center cursor-pointer
          transition-all duration-200
          ${isDragActive ? 'active' : ''}
          ${isUploading ? 'opacity-50 cursor-not-allowed' : ''}
        `}
            >
                <input {...getInputProps()} />

                {preview ? (
                    <div className="relative">
                        <img
                            src={preview}
                            alt="UI Preview"
                            className="max-h-64 mx-auto rounded-lg shadow-lg"
                        />
                        {isUploading && (
                            <div className="absolute inset-0 flex items-center justify-center bg-black/50 rounded-lg">
                                <div className="w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full spinner" />
                            </div>
                        )}
                    </div>
                ) : (
                    <div className="py-8">
                        <svg
                            className="w-16 h-16 mx-auto mb-4 text-gray-500"
                            fill="none"
                            stroke="currentColor"
                            viewBox="0 0 24 24"
                        >
                            <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={1.5}
                                d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
                            />
                        </svg>
                        <p className="text-lg font-medium text-gray-300">
                            {isDragActive
                                ? 'Drop your UI image here'
                                : 'Drag & drop a UI screenshot'}
                        </p>
                        <p className="mt-2 text-sm text-gray-500">
                            PNG or JPG, max 50MB
                        </p>
                    </div>
                )}
            </div>

            {preview && !isUploading && (
                <button
                    onClick={() => setPreview(null)}
                    className="mt-4 px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors"
                >
                    Clear & upload another
                </button>
            )}
        </div>
    );
}
