'use client';

import { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, X, Image as ImageIcon } from 'lucide-react';
import { clsx } from 'clsx';

interface ScreenshotUploaderProps {
  screenshots: File[];
  onChange: (files: File[]) => void;
  maxFiles?: number;
}

export function ScreenshotUploader({
  screenshots,
  onChange,
  maxFiles = 5,
}: ScreenshotUploaderProps) {
  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      const newFiles = [...screenshots, ...acceptedFiles].slice(0, maxFiles);
      onChange(newFiles);
    },
    [screenshots, onChange, maxFiles]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/*': ['.png', '.jpg', '.jpeg', '.gif', '.webp'],
    },
    maxFiles: maxFiles - screenshots.length,
  });

  const removeFile = (index: number) => {
    const newFiles = screenshots.filter((_, i) => i !== index);
    onChange(newFiles);
  };

  return (
    <div className="space-y-4">
      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={clsx(
          'border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors',
          isDragActive
            ? 'border-red-500 bg-red-50'
            : 'border-gray-300 hover:border-gray-400'
        )}
      >
        <input {...getInputProps()} />
        <Upload className="w-8 h-8 mx-auto mb-3 text-gray-400" />
        {isDragActive ? (
          <p className="text-red-600">Drop the images here...</p>
        ) : (
          <>
            <p className="text-gray-600">
              Drag & drop images here, or click to select
            </p>
            <p className="text-sm text-gray-400 mt-1">
              Helps generate better selectors
            </p>
          </>
        )}
      </div>

      {/* Preview thumbnails */}
      {screenshots.length > 0 && (
        <div className="flex flex-wrap gap-3">
          {screenshots.map((file, index) => (
            <div
              key={`${file.name}-${index}`}
              className="relative group w-20 h-20 rounded-lg overflow-hidden border"
            >
              {file.type.startsWith('image/') ? (
                <img
                  src={URL.createObjectURL(file)}
                  alt={file.name}
                  className="w-full h-full object-cover"
                />
              ) : (
                <div className="w-full h-full flex items-center justify-center bg-gray-100">
                  <ImageIcon className="w-8 h-8 text-gray-400" />
                </div>
              )}
              <button
                type="button"
                onClick={() => removeFile(index)}
                className="absolute top-1 right-1 p-1 bg-red-500 text-white rounded-full opacity-0 group-hover:opacity-100 transition-opacity"
              >
                <X className="w-3 h-3" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
