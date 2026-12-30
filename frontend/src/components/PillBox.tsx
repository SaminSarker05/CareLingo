import type { DayState, WeekDay } from '../types';
import { DAYS_OF_WEEK } from '../types';

const MEANING: Record<DayState, string> = {
  empty: 'nothing scheduled',
  upcoming: 'call to come',
  answered: 'answered',
  placed: 'call placed',
  missed: 'missed',
  norecord: 'no call made',
};
const MARK: Record<DayState, string> = { empty: '', upcoming: '', answered: '✓', placed: '✓', missed: '!', norecord: '–' };

function Pill() {
  return (
    <span
      aria-hidden
      className="h-3 w-6 rounded-full"
      style={{ background: 'linear-gradient(90deg, var(--a) 50%, var(--b) 50%)' }}
    />
  );
}

/** This week at a glance. */
export function WeekBox({ week }: { week: WeekDay[] }) {
  return (
    <ul className="tray" aria-label="This week">
      {week.map(d => (
        <li key={d.day} className="lid" data-state={d.state} data-today={d.today} title={`${d.day}: ${MEANING[d.state]}`}>
          <span aria-hidden className={d.today ? 'text-[0.8125rem] leading-[1.6rem] sm:text-[0.9375rem]' : ''}>{d.today ? 'Today' : d.day.slice(0, 1)}</span>
          {d.state === 'upcoming' ? <Pill /> : <span aria-hidden className="leading-none">{MARK[d.state]}</span>}
          <span className="sr-only">{d.day}{d.today ? ' (today)' : ''}: {MEANING[d.state]}</span>
        </li>
      ))}
    </ul>
  );
}

/** Explains only the marks currently on screen. */
export function WeekKey({ weeks }: { weeks: WeekDay[][] }) {
  const shown = new Set(weeks.flat().map(d => d.state));
  const entries = (['answered', 'placed', 'missed', 'norecord'] as const).filter(s => shown.has(s));
  if (!entries.length) return null;
  return (
    <p className="mt-3 flex flex-wrap gap-x-5 text-sm text-soft" aria-hidden>
      {entries.map(s => <span key={s}><strong className="text-ink">{MARK[s]}</strong> {MEANING[s]}</span>)}
    </p>
  );
}

/** The same box as a control: tap a compartment to put a pill in it. */
export function DayPicker({ days, onChange }: { days: string[]; onChange: (days: string[]) => void }) {
  return (
    <div className="tray" role="group" aria-label="Days">
      {DAYS_OF_WEEK.map(day => {
        const on = days.includes(day);
        return (
          <button
            key={day}
            type="button"
            className="lid"
            data-state={on ? 'on' : 'empty'}
            aria-pressed={on}
            aria-label={day}
            onClick={() => onChange(on ? days.filter(d => d !== day) : [...days, day])}
          >
            <span>{day.slice(0, 3)}</span>
            {on && <Pill />}
          </button>
        );
      })}
    </div>
  );
}
