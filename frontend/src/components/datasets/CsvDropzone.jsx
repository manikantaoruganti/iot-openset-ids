import React, { useState, useRef } from 'react';
import { UploadCloud, FileText, AlertCircle, CheckCircle2 } from 'lucide-react';
import { Button } from '../ui/Button';
import { parseCsvHeader } from '../../utils/csvValidation';
import { formatBytes } from '../../utils/formatters';
import { MAX_FILE_SIZE_MB } from '../../utils/constants';

export const CsvDropzone = ({ onFileSelected, isUploading = false }) => {
  const [isDragOver, setIsDragOver] = useState(false);
  const [file, setFile] = useState(null);
  const [error, setError] = useState(null);
  const [fileDetails, setFileDetails] = useState(null);
  const fileInputRef = useRef(null);

  const handleFile = async (selectedFile) => {
    if (!selectedFile) return;

    if (!selectedFile.name.endsWith('.csv')) {
      setError('Please select a valid CSV dataset file (.csv)');
      return;
    }

    if (selectedFile.size > MAX_FILE_SIZE_MB * 1024 * 1024) {
      setError(`File size exceeds the ${MAX_FILE_SIZE_MB}MB limit`);
      return;
    }

    setError(null);
    setFile(selectedFile);

    try {
      const details = await parseCsvHeader(selectedFile);
      setFileDetails(details);
      onFileSelected({ file: selectedFile, details });
    } catch (err) {
      setError('Failed to parse CSV file header: ' + err.message);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = () => {
    setIsDragOver(false);
  };

  const handleRemove = () => {
    setFile(null);
    setFileDetails(null);
    setError(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
    onFileSelected(null);
  };

  return (
    <div className="space-y-4">
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => !file && fileInputRef.current?.click()}
        className={`border-2 border-dashed rounded-xl p-8 text-center transition-all cursor-pointer ${
          isDragOver
            ? 'border-primary bg-primary/10'
            : file
            ? 'border-emerald-500/40 bg-emerald-500/5'
            : 'border-surface-border bg-surface-card hover:border-slate-600'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv"
          className="hidden"
          onChange={(e) => e.target.files && handleFile(e.target.files[0])}
        />

        {!file ? (
          <div className="space-y-3">
            <div className="w-12 h-12 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center mx-auto text-primary">
              <UploadCloud className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-text-primary">
                Drag and drop your network flow CSV here, or{' '}
                <span className="text-primary underline">browse</span>
              </p>
              <p className="text-xs text-text-muted mt-1 font-mono">
                Supports CIC-IoT-2023 feature CSVs up to {MAX_FILE_SIZE_MB}MB
              </p>
            </div>
          </div>
        ) : (
          <div className="flex items-center justify-between p-3 bg-surface rounded-lg border border-surface-border">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded bg-emerald-500/10 text-emerald-400">
                <FileText className="w-5 h-5" />
              </div>
              <div className="text-left">
                <p className="text-sm font-medium text-text-primary font-mono">{file.name}</p>
                <p className="text-xs text-text-muted">{formatBytes(file.size)}</p>
              </div>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={(e) => {
                e.stopPropagation();
                handleRemove();
              }}
              disabled={isUploading}
            >
              Remove
            </Button>
          </div>
        )}
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-accent-rose/10 border border-accent-rose/30 flex items-center gap-2 text-xs text-accent-rose">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
};
