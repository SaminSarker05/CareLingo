import { useEffect, useState } from 'react';
import { settingsApi } from '../api';
import type { Settings } from '../types';

let cached: Settings | null = null;

/** What this server is set up to do. Null until known. */
export function useSettings(): Settings | null {
  const [settings, setSettings] = useState(cached);
  useEffect(() => {
    if (cached) return;
    settingsApi.get().then(s => setSettings((cached = s))).catch(() => {});
  }, []);
  return settings;
}
