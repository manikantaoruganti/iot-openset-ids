import { useState, useEffect, useCallback } from 'react';

export const useApi = (apiFunc, immediate = true, initialData = null) => {
  const [data, setData] = useState(initialData);
  const [loading, setLoading] = useState(immediate);
  const [error, setError] = useState(null);

  const execute = useCallback(async (...args) => {
    setLoading(true);
    setError(null);
    try {
      const response = await apiFunc(...args);
      setData(response);
      setLoading(false);
      return response;
    } catch (err) {
      setError(err.message || 'Failed to fetch data');
      setLoading(false);
      throw err;
    }
  }, [apiFunc]);

  useEffect(() => {
    if (immediate) {
      execute();
    }
  }, [immediate, execute]);

  return { data, loading, error, execute, setData };
};
