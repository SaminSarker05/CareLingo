import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { recipientApi } from '../api';
import { ErrorNote } from '../components/Form';
import PersonForm from '../components/PersonForm';
import { WeekBox, WeekKey } from '../components/PillBox';
import { colorsOf, myTimeFor, whenOf } from '../lib/format';
import { htmlLang, languageOf } from '../lib/phrases';
import { useLive } from '../lib/useLive';
import type { Recipient } from '../types';

function nextLine(person: Recipient): string {
  const next = person.next_dose;
  if (next) return `${next.medication}, ${whenOf(next).replace(/^T/, 't')}${myTimeFor(next, person.timezone) ? ' their time' : ''}`;
  return person.prescriptions.length ? 'No calls coming up' : 'No medications yet';
}

export default function People() {
  const navigate = useNavigate();
  const { data: people, error } = useLive(recipientApi.list);
  const [adding, setAdding] = useState(false);

  return (
    <main className="pt-6 pb-20">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-4xl font-extrabold">Your people</h1>
        {!!people?.length && <button className="btn btn-main" onClick={() => setAdding(true)}>Add person</button>}
      </div>

      {error && <ErrorNote>{error}</ErrorNote>}
      {!people && !error && <p className="text-soft">Loading...</p>}

      {people?.length === 0 && (
        <div className="max-w-md py-10">
          <p className="text-5xl font-bold text-cobalt">Hello, hola, 你好</p>
          <p className="mt-5 mb-7 text-xl text-soft">Add someone you care for. You'll choose their language, then the medicines to remind them about.</p>
          <button className="btn btn-main" onClick={() => setAdding(true)}>Add your first person</button>
        </div>
      )}

      <ul className="divide-y-[1.5px] divide-line border-line">
        {people?.map(person => (
          <li key={person._id} style={colorsOf(person.color)}>
            <Link to={`/people/${person._id}`} className="group grid items-center gap-5 rounded-2xl py-7 md:grid-cols-[1fr_27rem]">
              <div className="min-w-0">
                <p lang={htmlLang(person.language)} className="text-lg text-soft">{languageOf(person.language).hello}</p>
                <h2 className="text-3xl font-bold break-words decoration-[var(--a)] decoration-4 underline-offset-4 group-hover:underline">{person.name}</h2>
                <p className="mt-1.5 text-soft">{nextLine(person)}</p>
              </div>
              <WeekBox week={person.week} />
            </Link>
          </li>
        ))}
      </ul>

      {people && <WeekKey weeks={people.map(p => p.week)} />}

      {adding && <PersonForm onClose={() => setAdding(false)} onSaved={id => navigate(`/people/${id}`)} />}
    </main>
  );
}
