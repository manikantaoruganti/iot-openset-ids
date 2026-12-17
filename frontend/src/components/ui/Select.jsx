import React from 'react';

export const Select = ({ label, options = [], error, className = '', ...props }) => {
  return (
    <div className="w-full space-y-1.5">
      {label && <label className="block text-xs font-medium text-text-secondary">{label}</label>}
      <select
        className={`w-full bg-surface border border-surface-border text-text-primary text-sm rounded-lg focus:ring-1 focus:ring-primary focus:border-primary block p-2.5 transition-colors ${
          error ? 'border-accent-rose' : ''
        } ${className}`}
        {...props}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value} className="bg-surface text-text-primary">
            {opt.label}
          </option>
        ))}
      </select>
      {error && <p className="text-xs text-accent-rose">{error}</p>}
    </div>
  );
};
