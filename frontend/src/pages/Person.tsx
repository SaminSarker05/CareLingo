import { useCallback, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { callApi, errorText, prescriptionApi, recipientApi } from '../api';
import Confirm from '../components/Confirm';
import { ErrorNote, Field, Form } from '../components/Form';
import MedicationForm from '../components/MedicationForm';
import PersonForm from '../components/PersonForm';
import { WeekBox } from '../components/PillBox';
import { PlayButton, SpokenText } from '../components/Spoken';
import { announceCallsChanged } from '../lib/events';
import { colorsOf, dateTimeOf, myTimeFor, placeOf, scheduleText, whenOf } from '../lib/format';
import { htmlLang, languageOf, textDir } from '../lib/phrases';
import { useLive } from '../lib/useLive';
import type { CallStatus, Prescription, Recipient } from '../types';

const RESULT: Record<CallStatus, { text: string; color: string }> = {
  preparing: { text: 'Calling', color: 'text-cobalt' },
  ringing: { text: 'Ringing', color: 'text-cobalt' },
  answered: { text: 'Answered', color: 'text-good' },
  placed: { text: 'Call placed', color: 'text-good' },
  missed: { text: 'Missed', color: 'text-alert' },
  failed: { text: "Couldn't call", color: 'text-alert' },
};

/** Shown when part of a message couldn't be translated: the guardian can supply the words. */
function MissingTranslation({ med, language, onSaved }: { med: Prescription; language: string; onSaved: () => void }) {
  const [dosage, setDosage] = useState('');
  const [instructions, setInstructions] = useState('');
  const { label } = languageOf(language);
  const needs = (part: 'dosage' | 'instructions') => med.message.missing.includes(part);
  const save = async () => {
    await prescriptionApi.update(med._id, {
      ...(needs('dosage') && { dosage_translated: dosage }),
      ...(needs('instructions') && { instructions_translated: instructions }),
    });
    onSaved();
  };
  const common = { className: 'input', lang: htmlLang(language), dir: textDir(language), required: true };
  return (
    <div className="mt-4 rounded-2xl bg-butter p-5">
      <p className="mb-4 font-semibold">
        Part of this message isn't in {label} yet, so it will be spoken in English. You can type it yourself, or we'll try again at the next call.
      </p>
      <Form submit="Use my translation" busy="Saving..." onSubmit={save}>
        {needs('dosage') && <Field label={`"${med.dosage}" in ${label}`}><input {...common} maxLength={300} value={dosage} onChange={e => setDosage(e.target.value)} /></Field>}
        {needs('instructions') && <Field label={`"${med.instructions}" in ${label}`}><input {...common} maxLength={600} value={instructions} onChange={e => setInstructions(e.target.value)} /></Field>}
      </Form>
    </div>
  );
}

function Medication({ med, person, refresh }: { med: Prescription; person: Recipient; refresh: () => void }) {
  const [open, setOpen] = useState<'edit' | 'delete' | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const paused = med.status !== 'active';

  const run = async (action: () => Promise<unknown>, after: () => void) => {
    setBusy(true);
    setError('');
    try {
      await action();
      after();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <li className="py-7">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4">
        <h3 className="text-2xl font-bold break-words">
          {med.medication} <span className="font-normal text-soft">{med.dosage}</span>
        </h3>
        <div className="flex gap-4 text-soft">
          <button className="link py-2" onClick={() => setOpen('edit')}>Edit</button>
          <button className="link py-2" disabled={busy} onClick={() => run(() => prescriptionApi.update(med._id, { status: paused ? 'active' : 'paused' }), refresh)}>
            {paused ? 'Resume' : 'Pause'}
          </button>
          <button className="link py-2" onClick={() => setOpen('delete')}>Delete</button>
        </div>
      </div>
      <p className="text-soft">{paused && <strong className="text-ink">Paused. </strong>}{scheduleText(med.schedule)}</p>

      <div className="mt-4 border-l-4 pl-4" style={{ borderColor: 'var(--a)' }}>
        <p className="text-xl leading-snug"><SpokenText segments={med.message.segments} /></p>
        {person.language !== 'en-US' && <p className="mt-1.5 text-soft">{med.message.english}</p>}
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <PlayButton segments={med.message.segments} />
        <button className="btn btn-quiet" disabled={busy} onClick={() => run(() => prescriptionApi.callNow(med._id), announceCallsChanged)}>Call now</button>
      </div>
      {error && <div className="mt-3"><ErrorNote>{error}</ErrorNote></div>}
      {!med.message.complete && <MissingTranslation med={med} language={person.language} onSaved={refresh} />}

      {open === 'edit' && <MedicationForm person={person} medication={med} onClose={() => setOpen(null)} onSaved={() => { setOpen(null); refresh(); }} />}
      {open === 'delete' && (
        <Confirm
          title={`Delete ${med.medication}?`}
          detail={`${person.name} will stop getting calls about it. Past calls stay in the history.`}
          action="Delete medication"
          onClose={() => setOpen(null)}
          onConfirm={async () => { await prescriptionApi.delete(med._id); setOpen(null); refresh(); }}
        />
      )}
    </li>
  );
}

export default function Person() {
  const { id = '' } = useParams();
  const navigate = useNavigate();
  const load = useCallback(async () => {
    const [person, calls] = await Promise.all([recipientApi.get(id), callApi.history(id)]);
    return { person, calls };
  }, [id]);
  const { data, error, refresh } = useLive(load);
  const [open, setOpen] = useState<'edit' | 'delete' | 'add' | null>(null);
  const saved = () => { setOpen(null); void refresh(); };

  const back = <Link to="/people" className="link inline-block py-2 text-soft">Your people</Link>;
  if (!data) return <main className="space-y-4 pt-2">{back}{error ? <ErrorNote>{error}</ErrorNote> : <p className="text-soft">Loading...</p>}</main>;

  const { person, calls } = data;
  const language = languageOf(person.language);
  const mine = person.next_dose && myTimeFor(person.next_dose, person.timezone);
  return (
    <main style={colorsOf(person.color)} className="pt-2 pb-20">
      {back}
      {error && <ErrorNote>{error}</ErrorNote>}
      <div className="mt-4 grid items-end gap-6 md:grid-cols-[1fr_24rem]">
        <div className="min-w-0">
          <p lang={htmlLang(person.language)} className="text-2xl text-soft">{language.hello}</p>
          <h1 className="text-5xl leading-tight font-extrabold break-words">{person.name}</h1>
          <p className="mt-2 text-soft">{language.label}, {person.phone}, {placeOf(person.timezone)}</p>
          <div className="mt-1 flex gap-4 text-soft">
            <button className="link py-2" onClick={() => setOpen('edit')}>Edit</button>
            <button className="link py-2" onClick={() => setOpen('delete')}>Delete</button>
          </div>
        </div>
        <div>
          <p className="mb-3">
            {person.next_dose
              ? <><strong>Next call:</strong> {whenOf(person.next_dose)}{mine && <span className="text-soft"> ({mine} for you)</span>}</>
              : 'No calls coming up'}
          </p>
          <WeekBox week={person.week} />
        </div>
      </div>

      <section className="mt-14">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b-[1.5px] border-line pb-4">
          <h2 className="text-3xl font-bold">Medications</h2>
          <button className="btn btn-main" onClick={() => setOpen('add')}>Add medication</button>
        </div>
        {person.prescriptions.length === 0
          ? <p className="py-8 text-lg text-soft">Add a medication and CareLingo will write the reminder in {language.label}.</p>
          : <ul className="divide-y-[1.5px] divide-line">{person.prescriptions.map(m => <Medication key={m._id} med={m} person={person} refresh={refresh} />)}</ul>}
      </section>

      <section className="mt-10">
        <h2 className="border-b-[1.5px] border-line pb-4 text-3xl font-bold">Calls</h2>
        {calls.length === 0
          ? <p className="py-8 text-lg text-soft">No calls yet. Reminders ring here while CareLingo is open in your browser.</p>
          : (
            <ul className="divide-y divide-line">
              {calls.map(call => (
                <li key={call._id} className="grid grid-cols-[1fr_auto] gap-x-4 py-3 sm:grid-cols-[14rem_1fr_auto]">
                  <span>{dateTimeOf(call.timestamp, person.timezone)}</span>
                  <span className="text-soft max-sm:row-start-2">{call.medication}{call.kind === 'test' && ' (test)'}</span>
                  <span className={`font-semibold ${RESULT[call.status].color}`}>{RESULT[call.status].text}</span>
                </li>
              ))}
            </ul>
          )}
      </section>

      {open === 'edit' && <PersonForm person={person} onClose={() => setOpen(null)} onSaved={saved} />}
      {open === 'add' && <MedicationForm person={person} onClose={() => setOpen(null)} onSaved={saved} />}
      {open === 'delete' && (
        <Confirm
          title={`Delete ${person.name}?`}
          detail="This removes their medications and call history, and stops all calls. It can't be undone."
          action={`Delete ${person.name}`}
          onClose={() => setOpen(null)}
          onConfirm={async () => { await recipientApi.delete(person._id); navigate('/people'); }}
        />
      )}
    </main>
  );
}
