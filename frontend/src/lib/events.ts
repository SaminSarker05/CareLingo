export const CALLS_CHANGED = 'carelingo:calls-changed';
export const announceCallsChanged = () => window.dispatchEvent(new Event(CALLS_CHANGED));
