import React from 'react';

export const Input = ({ label, error, icon: Icon, className = '', ...props }) => {
  return (
    <div className="w-full space-y-1.5">
      {label && <label className="block text-xs font-medium text-text-secondary">{label}</label>}
      <div className="relative rounded-lg shadow-sm">
        {Icon && (
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-text-muted">
            <Icon className="h-4 w-4" />
          </div>
        )}
        <input
          className={`w-full bg-surface border border-surface-border text-text-primary text-sm rounded-lg focus:ring-1 focus:ring-primary focus:border-primary block p-2.5 transition-colors ${
            Icon ? 'pl-9' : ''
          } ${error ? 'border-accent-rose' : ''} ${className}`}
          {...props}
        />
      </div>
      {error && <p className="text-xs text-accent-rose">{error}</p>}
    </div>
  );
};
