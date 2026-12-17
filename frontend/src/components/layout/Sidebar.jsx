import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  ShieldAlert,
  Activity,
  Upload,
  Radio,
  Cpu,
  FileText,
  Terminal,
} from 'lucide-react';

const NAV_ITEMS = [
  { path: '/', label: 'Overview', icon: Activity },
  { path: '/traffic', label: 'Traffic Analysis', icon: Radio },
  { path: '/datasets/upload', label: 'Upload Dataset', icon: Upload },
  { path: '/threats', label: 'Threat Detection', icon: ShieldAlert },
  { path: '/models', label: 'Model Performance', icon: Cpu },
  { path: '/reports', label: 'Reports', icon: FileText },
];

export const Sidebar = () => {
  return (
    <aside className="w-64 bg-surface border-r border-surface-border hidden md:flex flex-col min-h-screen fixed left-0 top-0 bottom-0 z-30">
      {/* Brand Header */}
      <div className="p-5 border-b border-surface-border flex items-center gap-3">
        <div className="w-9 h-9 rounded-lg bg-primary/20 border border-primary/40 flex items-center justify-center shadow-glow-primary">
          <ShieldAlert className="w-5 h-5 text-primary" />
        </div>
        <div>
          <h1 className="text-base font-bold text-text-primary tracking-wide leading-none">
            IoT Sentinel <span className="text-primary">AI</span>
          </h1>
          <p className="text-[10px] text-text-muted mt-1 uppercase font-mono tracking-wider">
            Open-Set Intrusion Detection
          </p>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 p-4 space-y-1.5 overflow-y-auto">
        <div className="px-3 py-1.5 text-[10px] font-mono font-semibold uppercase tracking-wider text-text-muted">
          Navigation
        </div>
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-primary/15 text-primary border border-primary/30 shadow-sm'
                  : 'text-text-secondary hover:text-text-primary hover:bg-surface-hover'
              }`
            }
          >
            <item.icon className="w-4 h-4" />
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Research Badge Footer */}
      <div className="p-4 border-t border-surface-border bg-surface-card/50">
        <div className="p-3 rounded-lg bg-surface border border-surface-border text-xs space-y-1">
          <div className="flex items-center gap-1.5 font-mono text-[11px] text-accent-cyan font-semibold">
            <Terminal className="w-3.5 h-3.5" />
            <span>Open-Set Rejection Engine</span>
          </div>
          <p className="text-[11px] text-text-muted leading-relaxed">
            Flags unfamiliar network vectors using MLP confidence and benign-manifold autoencoder thresholds.
          </p>
        </div>
      </div>
    </aside>
  );
};
