import React from 'react';
import { Loader2 } from 'lucide-react';

export const Button = ({
  children,
  variant = 'primary',
  size = 'md',
  isLoading = false,
  disabled = false,
  icon: Icon,
  className = '',
  ...props
}) => {
  const baseStyles = 'inline-flex items-center justify-center font-medium transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-background rounded-lg disabled:opacity-50 disabled:cursor-not-allowed';

  const variants = {
    primary: 'bg-primary hover:bg-primary-hover text-white focus:ring-primary shadow-glow-primary',
    secondary: 'bg-surface-hover text-text-primary hover:bg-slate-700 border border-surface-border focus:ring-slate-500',
    accent: 'bg-accent-cyan hover:bg-sky-500 text-slate-950 font-semibold focus:ring-accent-cyan shadow-glow-cyan',
    outline: 'border border-surface-border bg-transparent text-text-primary hover:bg-surface-hover focus:ring-primary',
    danger: 'bg-accent-rose hover:bg-rose-600 text-white focus:ring-accent-rose',
    ghost: 'text-text-secondary hover:text-text-primary hover:bg-surface-hover',
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-xs gap-1.5',
    md: 'px-4 py-2 text-sm gap-2',
    lg: 'px-5 py-2.5 text-base gap-2.5',
  };

  return (
    <button
      disabled={disabled || isLoading}
      className={`${baseStyles} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {isLoading ? (
        <Loader2 className="w-4 h-4 animate-spin text-current" />
      ) : Icon ? (
        <Icon className="w-4 h-4 text-current" />
      ) : null}
      <span>{children}</span>
    </button>
  );
};
