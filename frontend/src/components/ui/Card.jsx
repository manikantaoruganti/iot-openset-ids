import React from 'react';

export const Card = ({ children, className = '', header, footer, glow = false }) => {
  return (
    <div
      className={`bg-surface-card border border-surface-border rounded-xl shadow-card backdrop-blur-sm overflow-hidden transition-all duration-200 ${
        glow ? 'hover:border-primary/50 hover:shadow-glow-primary' : ''
      } ${className}`}
    >
      {header && <div className="px-5 py-4 border-b border-surface-border">{header}</div>}
      <div className="p-5">{children}</div>
      {footer && <div className="px-5 py-3 border-t border-surface-border bg-surface/50">{footer}</div>}
    </div>
  );
};
