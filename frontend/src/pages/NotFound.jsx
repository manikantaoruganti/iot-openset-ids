import React from 'react';
import { AppLayout } from '../components/layout/AppLayout';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { ShieldX } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export const NotFound = () => {
  const navigate = useNavigate();

  return (
    <AppLayout>
      <div className="min-h-[60vh] flex items-center justify-center">
        <Card className="max-w-md w-full text-center p-8 space-y-4">
          <div className="w-12 h-12 rounded-full bg-accent-rose/10 border border-accent-rose/30 flex items-center justify-center mx-auto text-accent-rose">
            <ShieldX className="w-6 h-6" />
          </div>
          <h2 className="text-xl font-bold text-text-primary">404 — Route Vector Not Found</h2>
          <p className="text-xs text-text-secondary">
            The endpoint or resource you requested does not exist in the IoT Sentinel AI portal.
          </p>
          <Button variant="primary" onClick={() => navigate('/')}>
            Return to Dashboard
          </Button>
        </Card>
      </div>
    </AppLayout>
  );
};
