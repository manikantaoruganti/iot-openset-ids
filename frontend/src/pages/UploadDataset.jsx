import React, { useState } from 'react';
import { AppLayout } from '../components/layout/AppLayout';
import { PageHeader } from '../components/layout/PageHeader';
import { CsvDropzone } from '../components/datasets/CsvDropzone';
import { DatasetPreview } from '../components/datasets/DatasetPreview';
import { DatasetValidation } from '../components/datasets/DatasetValidation';
import { Button } from '../components/ui/Button';
import { uploadDataset } from '../services/datasetService';
import { CheckCircle2, AlertCircle, Send } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export const UploadDataset = () => {
  const navigate = useNavigate();
  const [selectedFileObj, setSelectedFileObj] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [successMsg, setSuccessMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const handleUploadSubmit = async () => {
    if (!selectedFileObj?.file) return;

    setUploading(true);
    setProgress(0);
    setErrorMsg('');
    setSuccessMsg('');

    try {
      const res = await uploadDataset(selectedFileObj.file, (p) => setProgress(p));
      setSuccessMsg(res.message || 'Dataset uploaded and validated successfully!');
      setTimeout(() => {
        navigate('/traffic');
      }, 1500);
    } catch (err) {
      setErrorMsg(err.message || 'Failed to upload dataset.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6 max-w-4xl mx-auto">
        <PageHeader
          title="Upload Network Flow Dataset"
          description="Submit network CSV captures for automatic metadata parsing and open-set analysis."
        />

        <CsvDropzone
          onFileSelected={(data) => setSelectedFileObj(data)}
          isUploading={uploading}
        />

        {selectedFileObj?.details && (
          <div className="space-y-6">
            <DatasetValidation details={selectedFileObj.details} />
            <DatasetPreview details={selectedFileObj.details} />

            {uploading && (
              <div className="space-y-2">
                <div className="flex justify-between text-xs font-mono text-text-secondary">
                  <span>Uploading dataset to backend API...</span>
                  <span>{progress}%</span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-primary h-full transition-all duration-300"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
            )}

            {successMsg && (
              <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-lg flex items-center gap-2 text-xs text-emerald-400">
                <CheckCircle2 className="w-4 h-4" />
                <span>{successMsg}</span>
              </div>
            )}

            {errorMsg && (
              <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-lg flex items-center gap-2 text-xs text-rose-400">
                <AlertCircle className="w-4 h-4" />
                <span>{errorMsg}</span>
              </div>
            )}

            <div className="flex justify-end gap-3 pt-4 border-t border-surface-border">
              <Button
                variant="accent"
                size="lg"
                icon={Send}
                isLoading={uploading}
                onClick={handleUploadSubmit}
              >
                Submit for Model Inference
              </Button>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
};
