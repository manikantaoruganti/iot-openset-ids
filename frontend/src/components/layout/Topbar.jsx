import React from 'react';
import { Wifi, WifiOff, Sparkles } from 'lucide-react';
import { useBackendHealth } from '../../hooks/useBackendHealth';
import { IS_DEMO_MODE } from '../../utils/constants';

export const Topbar = () => {
  const { health } = useBackendHealth();

  return (
    <header className="h-16 bg-surface/80 backdrop-blur-md border-b border-surface-border sticky top-0 z-20 px-6 flex items-center justify-between">
      <div className="flex items-center gap-2">
        {IS_DEMO_MODE ? (
          <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-500/10 border border-amber-500/30 text-amber-400">
            <Sparkles className="w-3.5 h-3.5" />
            <span>DEMO MODE ACTIVE</span>
          </div>
        ) : (
          <span className="text-xs text-text-muted font-mono">Research Environment API v1.0</span>
        )}
      </div>

      <div className="flex items-center gap-4">
        {/* Connection Status Badge */}
        <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-slate-900 border border-slate-800 text-xs font-mono">
          {health.connected ? (
            <>
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
              </span>
              <Wifi className="w-3.5 h-3.5 text-emerald-400" />
              <span className="text-emerald-400">
                {IS_DEMO_MODE ? 'Demo Backend Active' : 'Backend Connected'}
              </span>
            </>
          ) : (
            <>
              <span className="h-2 w-2 rounded-full bg-rose-500"></span>
              <WifiOff className="w-3.5 h-3.5 text-rose-400" />
              <span className="text-rose-400">Backend Offline</span>
            </>
          )}
        </div>

        {/* Minimal User/Research Avatar Placeholder */}
        <div className="w-8 h-8 rounded-full bg-primary/20 border border-primary/40 flex items-center justify-center text-xs font-mono text-primary font-semibold">
          AI
        </div>
      </div>
    </header>
  );
};
