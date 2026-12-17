import React from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';
import { Button } from '../ui/Button';

export const ErrorState = ({
  title = 'Failed to Load Analysis',
  message = 'An error occurred while reaching the IoT Sentinel backend.',
  onRetry,
}) => {
  return (
    <div className="flex flex-col items-center justify-center p-8 border border-accent-rose/30 bg-accent-rose/5 rounded-xl text-center my-4">
      <div className="w-10 h-10 rounded-full bg-accent-rose/20 border border-accent-rose/40 flex items-center justify-center text-accent-rose mb-3">
        <AlertCircle className="w-5 h-5" />
      </div>
      <h3 className="text-sm font-semibold text-text-primary mb-1">{title}</h3>
      <p className="text-xs text-text-secondary max-w-md mb-4">{message}</p>
      {onRetry && (
        <Button variant="outline" size="sm" icon={RefreshCw} onClick={onRetry}>
          Try Again
        </Button>
      )}
    </div>
  );
};
