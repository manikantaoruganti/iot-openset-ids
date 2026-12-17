import { useState, useEffect } from 'react';
import { checkBackendHealth } from '../services/healthService';

export const useBackendHealth = (intervalMs = 30000) => {
  const [health, setHealth] = useState({ connected: false, status: 'checking' });

  const pollHealth = async () => {
    const res = await checkBackendHealth();
    setHealth(res);
  };

  useEffect(() => {
    pollHealth();
    const interval = setInterval(pollHealth, intervalMs);
    return () => clearInterval(interval);
  }, [intervalMs]);

  return { health, refetch: pollHealth };
};
