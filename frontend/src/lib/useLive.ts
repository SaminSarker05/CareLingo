import { useCallback, useEffect, useState } from 'react';
import { errorText } from '../api';
import { CALLS_CHANGED } from './events';

/** Loads data, then keeps it fresh as calls come and go. */
export function useLive<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState('');
  const refresh = useCallback(async () => {
    try {
      setData(await load());
      setError('');
    } catch (err) {
      setError(errorText(err));
    }
  }, [load]);
  useEffect(() => {
    void refresh();
    const timer = setInterval(refresh, 15000);
    window.addEventListener(CALLS_CHANGED, refresh);
    return () => {
      clearInterval(timer);
      window.removeEventListener(CALLS_CHANGED, refresh);
    };
  }, [refresh]);
  return { data, error, refresh };
}
