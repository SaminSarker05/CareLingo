import { useCallback, useEffect, useState } from 'react';
import { errorText } from '../api';
import { CALLS_CHANGED } from './events';

/** Loads data, then keeps it fresh as calls come and go. Rests while the tab is hidden. */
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
    const ifVisible = () => { if (!document.hidden) void refresh(); };
    void refresh();
    const timer = setInterval(ifVisible, 15000);
    window.addEventListener(CALLS_CHANGED, refresh);
    document.addEventListener('visibilitychange', ifVisible);
    return () => {
      clearInterval(timer);
      window.removeEventListener(CALLS_CHANGED, refresh);
      document.removeEventListener('visibilitychange', ifVisible);
    };
  }, [refresh]);
  return { data, error, refresh };
}
