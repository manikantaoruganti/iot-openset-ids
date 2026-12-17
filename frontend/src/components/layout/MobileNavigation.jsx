import React from 'react';
import { NavLink } from 'react-router-dom';
import { Activity, Radio, Upload, ShieldAlert, Cpu, FileText } from 'lucide-react';

const NAV_ITEMS = [
  { path: '/', label: 'Overview', icon: Activity },
  { path: '/traffic', label: 'Traffic', icon: Radio },
  { path: '/datasets/upload', label: 'Upload', icon: Upload },
  { path: '/threats', label: 'Threats', icon: ShieldAlert },
  { path: '/models', label: 'Models', icon: Cpu },
  { path: '/reports', label: 'Reports', icon: FileText },
];

export const MobileNavigation = () => {
  return (
    <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-surface/95 backdrop-blur-md border-t border-surface-border z-40 px-2 py-1">
      <div className="flex justify-around items-center">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `flex flex-col items-center py-1.5 px-2 text-[10px] font-medium transition-colors ${
                isActive ? 'text-primary' : 'text-text-muted hover:text-text-secondary'
              }`
            }
          >
            <item.icon className="w-4 h-4 mb-0.5" />
            <span>{item.label}</span>
          </NavLink>
        ))}
      </div>
    </nav>
  );
};
