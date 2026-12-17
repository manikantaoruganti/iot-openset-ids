import React from 'react';
import { Loader2, Shield } from 'lucide-react';

export const LoadingState = ({ message = 'Loading IoT Network Telemetry...' }) => {
  return (
    <div className="flex flex-col items-center justify-center min-h-[280px] p-6 text-center">
      <div className="relative mb-4">
        <div className="w-12 h-12 rounded-full border-2 border-primary/20 border-t-primary animate-spin" />
        <Shield className="w-6 h-6 text-primary absolute inset-0 m-auto" />
      </div>
      <p className="text-sm font-medium text-text-secondary animate-pulse">{message}</p>
    </div>
  );
};
