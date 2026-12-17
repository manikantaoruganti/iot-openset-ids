import React from 'react';
import { Card } from '../ui/Card';
import { ShieldAlert, HelpCircle } from 'lucide-react';
import { Button } from '../ui/Button';
import { useNavigate } from 'react-router-dom';

export const ThreatSummary = ({ unseenCount = 0 }) => {
  const navigate = useNavigate();

  return (
    <Card className="bg-gradient-to-br from-amber-950/20 via-surface-card to-surface-card border-amber-500/30">
      <div className="flex items-start gap-4">
        <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-400">
          <ShieldAlert className="w-6 h-6" />
        </div>
        <div className="flex-1 space-y-2">
          <div className="flex items-center gap-2">
            <h4 className="text-base font-semibold text-text-primary">
              Unseen Attack Rejection Alert
            </h4>
            <span className="text-xs px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-mono">
              Open-Set Rejection
            </span>
          </div>
          <p className="text-xs text-text-secondary leading-relaxed">
            {unseenCount} network flow vectors failed known-attack activation thresholds. In open-set intrusion detection, rejected samples indicate potentially unfamiliar protocol anomalies or unknown signatures requiring investigation.
          </p>
          <div className="pt-2 flex items-center gap-3">
            <Button
              variant="accent"
              size="sm"
              onClick={() => navigate('/threats?filter=unseen')}
            >
              Investigate Rejections
            </Button>
          </div>
        </div>
      </div>
    </Card>
  );
};
