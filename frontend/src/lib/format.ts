import type { NextDose, ScheduleEntry } from '../types';
import { DAYS_OF_WEEK, TIMEZONES } from '../types';

export const MY_TIMEZONE = Intl.DateTimeFormat().resolvedOptions().timeZone;

export const timeOf = (iso: string, timeZone = MY_TIMEZONE) =>
  new Date(iso).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', timeZone });

/** "20:00" -> "8:00 PM" */
export const clock = (hhmm: string) => timeOf(`2000-01-01T${hhmm}:00Z`, 'UTC');

export const dateTimeOf = (iso: string, timeZone: string) =>
  new Date(iso).toLocaleString([], { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZone });

export const placeOf = (tz: string) =>
  TIMEZONES.find(t => t.value === tz)?.label ?? tz.split('/').pop()!.replace(/_/g, ' ');

export function whenOf(next: NextDose): string {
  const day = next.in_days === 0 ? 'Today' : next.in_days === 1 ? 'Tomorrow' : next.in_days === 7 ? `Next ${next.day}` : next.day;
  return `${day}, ${clock(next.time)}`;
}

/** The viewer's own time for a dose, only when it differs from the patient's. */
export function myTimeFor(next: NextDose, tz: string): string | null {
  const show = (timeZone: string) => dateTimeOf(next.at, timeZone);
  return show(tz) === show(MY_TIMEZONE) ? null : show(MY_TIMEZONE);
}

export function scheduleText(schedule: ScheduleEntry[]): string {
  const byDays = new Map<string, string[]>();
  for (const time of [...new Set(schedule.map(s => s.time))].sort()) {
    const days = DAYS_OF_WEEK.filter(d => schedule.some(s => s.day === d && s.time === time));
    const key = days.length === 7 ? 'Every day'
      : days.join() === DAYS_OF_WEEK.slice(0, 5).join() ? 'Weekdays'
      : days.length === 1 ? `${days[0]}s`
      : days.map(d => d.slice(0, 3)).join(', ');
    byDays.set(key, [...(byDays.get(key) ?? []), clock(time)]);
  }
  return [...byDays].map(([days, times]) => `${days} at ${times.join(' and ')}`).join('; ');
}

/** Minutes since midnight on the patient's clock. */
export function minutesNow(timeZone: string): number {
  const [h, m] = new Date().toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone }).split(':');
  return Number(h) * 60 + Number(m);
}

/** Two flat capsule colors per person, steady across visits. */
const PAIRS = [
  { a: '#2b4fd8', b: '#ffd25e', on: '#ffffff' },
  { a: '#f0573f', b: '#bfe0ff', on: '#17203d' },
  { a: '#1c7f58', b: '#ffc4d6', on: '#ffffff' },
  { a: '#ffbf2e', b: '#b9ecd2', on: '#17203d' },
  { a: '#7450cf', b: '#c9f08f', on: '#ffffff' },
];
export function colorsOf(color: number): React.CSSProperties {
  const { a, b, on } = PAIRS[color % PAIRS.length];
  // Closed lids shade away from their letter color, which keeps the letter readable
  return { '--a': a, '--b': b, '--on-a': on, '--shade': on === '#ffffff' ? 'black' : 'white' } as React.CSSProperties;
}
