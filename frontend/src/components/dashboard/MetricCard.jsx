import React from 'react';
import { Card } from '../ui/Card';

export const MetricCard = ({ title, value, subtitle, icon: Icon, trend, color = 'primary' }) => {
  const colorStyles = {
    primary: 'text-primary border-primary/30 bg-primary/10',
    rose: 'text-accent-rose border-accent-rose/30 bg-accent-rose/10',
    amber: 'text-accent-amber border-accent-amber/30 bg-accent-amber/10',
    cyan: 'text-accent-cyan border-accent-cyan/30 bg-accent-cyan/10',
    emerald: 'text-accent-emerald border-accent-emerald/30 bg-accent-emerald/10',
  };

  return (
    <Card glow className="relative overflow-hidden">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium text-text-secondary uppercase tracking-wider font-mono">
            {title}
          </p>
          <h3 className="text-2xl sm:text-3xl font-bold text-text-primary mt-2 font-mono">
            {value}
          </h3>
          {subtitle && <p className="text-xs text-text-muted mt-1">{subtitle}</p>}
        </div>

        {Icon && (
          <div className={`p-2.5 rounded-lg border ${colorStyles[color]}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>

      {trend && (
        <div className="mt-3 pt-2 border-t border-surface-border flex items-center text-xs">
          <span className={trend.isPositive ? 'text-accent-emerald' : 'text-accent-rose'}>
            {trend.value}
          </span>
          <span className="text-text-muted ml-1.5">{trend.label}</span>
        </div>
      )}
    </Card>
  );
};
