import { useState } from 'react';
import { prescriptionApi } from '../api';
import { clock, minutesNow, placeOf } from '../lib/format';
import { COMMON_NOTES } from '../lib/phrases';
import { DAYS_OF_WEEK, type Call, type Prescription, type Recipient } from '../types';
import { Field, Form } from './Form';
import Modal from './Modal';
import { DayPicker } from './PillBox';

function Suggestions({ options, value, onPick }: { options: string[]; value: string; onPick: (v: string) => void }) {
  return (
    <div className="mt-2 flex flex-wrap gap-1.5">
      {options.map(option => (
        <button
          key={option}
          type="button"
          aria-pressed={value === option}
          onClick={() => onPick(value === option ? '' : option)}
          className="rounded-full border-[1.5px] border-line bg-white px-3 py-1.5 text-sm hover:border-ink aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-white"
        >
          {option.replace(/^Take it /, '').replace(/\.$/, '').replace(/^./, c => c.toUpperCase())}
        </button>
      ))}
    </div>
  );
}

interface MedicationFormProps {
  person: Recipient;
  medication?: Prescription;
  calls?: Call[];
  onClose: () => void;
  onSaved: () => void;
}

export default function MedicationForm({ person, medication: existing, calls = [], onClose, onSaved }: MedicationFormProps) {
  const [medication, setMedication] = useState(existing?.medication ?? '');
  const [dosage, setDosage] = useState(existing?.dosage ?? '');
  const [instructions, setInstructions] = useState(existing?.instructions ?? '');
  const [days, setDays] = useState(existing ? [...new Set(existing.schedule.map(s => s.day))] : DAYS_OF_WEEK);
  const [times, setTimes] = useState(existing ? [...new Set(existing.schedule.map(s => s.time))].sort() : ['08:00']);

  // Moving a dose that was already heard today to a later time would prompt a second dose
  const today = person.week.find(d => d.today)!;
  const heard = calls.find(c => c.prescription_id === existing?._id && c.kind === 'scheduled'
    && c.date === today.date && ['answered', 'placed'].includes(c.status));
  const repeat = heard && days.includes(today.day) && times.find(time => {
    const [h, m] = time.split(':').map(Number);
    return h * 60 + m >= minutesNow(person.timezone) && !existing!.schedule.some(s => s.day === today.day && s.time === time);
  });
  const [accepted, setAccepted] = useState('');

  const submit = async () => {
    if (!days.length) throw new Error('Tap at least one day');
    if (repeat && accepted !== repeat) {
      setAccepted(repeat);
      return false;
    }
    const body = { medication, dosage, instructions, schedule: days.flatMap(day => times.map(time => ({ day, time }))) };
    await (existing ? prescriptionApi.update(existing._id, body) : prescriptionApi.create(person._id, body));
    onSaved();
  };
  const warning = !!repeat && accepted === repeat;

  const allDays = days.length === 7;
  return (
    <Modal title={existing ? `Edit ${existing.medication}` : `New medication for ${person.name}`} onClose={onClose}>
      <Form submit={warning ? 'Save and call again today' : existing ? 'Save' : 'Add medication'} busy="Saving..." onSubmit={submit}>
        <Field label="Medication">
          <input className="input" value={medication} onChange={e => setMedication(e.target.value)} placeholder="Metformin" maxLength={100} required data-autofocus />
        </Field>
        <div>
          <Field label="Dose">
            <input className="input" value={dosage} onChange={e => setDosage(e.target.value)} placeholder="500 mg" maxLength={100} required />
          </Field>
          <Suggestions options={['1 tablet', '2 tablets', '1 capsule', '2 drops']} value={dosage} onPick={setDosage} />
        </div>
        <div>
          <div className="mb-1.5 flex items-baseline justify-between">
            <span className="font-semibold">Days</span>
            <button type="button" className="link text-sm" onClick={() => setDays(allDays ? [] : DAYS_OF_WEEK)}>
              {allDays ? 'Clear' : 'Every day'}
            </button>
          </div>
          <DayPicker days={days} onChange={setDays} />
        </div>
        <fieldset>
          <legend className="mb-1.5 font-semibold">Times</legend>
          <div className="flex flex-wrap items-center gap-2">
            {times.map((time, i) => (
              <span key={i} className="flex items-center">
                <input
                  type="time"
                  aria-label={`Time ${i + 1}`}
                  value={time}
                  onChange={e => setTimes(times.map((t, j) => (j === i ? e.target.value : t)))}
                  className="input w-36!"
                  required
                />
                {times.length > 1 && (
                  <button type="button" aria-label={`Remove time ${i + 1}`} className="px-2 py-2 text-xl text-soft hover:text-alert" onClick={() => setTimes(times.filter((_, j) => j !== i))}>×</button>
                )}
              </span>
            ))}
            {times.length < 6 && (
              <button type="button" className="link px-1 py-2" onClick={() => setTimes([...times, '20:00'])}>Add a time</button>
            )}
          </div>
          <p className="mt-1.5 text-sm text-soft">In {person.name}'s time: {placeOf(person.timezone)}</p>
        </fieldset>
        <div>
          <Field label="Note (optional)">
            <input className="input" value={instructions} onChange={e => setInstructions(e.target.value)} maxLength={300} placeholder="Anything else they should hear" />
          </Field>
          <Suggestions options={COMMON_NOTES} value={instructions} onPick={setInstructions} />
        </div>
        {warning && (
          <p role="alert" ref={el => el?.scrollIntoView({ block: 'center' })} className="rounded-2xl bg-butter p-4">
            {person.name} already got today's {clock(heard!.scheduled_time)} call for this. Saving will call again today at {clock(repeat)}, which could lead to a second dose.
          </p>
        )}
      </Form>
    </Modal>
  );
}
