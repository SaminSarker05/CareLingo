import { useState } from 'react';
import { recipientApi } from '../api';
import { MY_TIMEZONE, placeOf } from '../lib/format';
import { LANGUAGES, htmlLang, languageOf } from '../lib/phrases';
import { useSettings } from '../lib/useSettings';
import { TIMEZONES, type Recipient } from '../types';
import { Field, Form } from './Form';
import Modal from './Modal';

interface PersonFormProps {
  person?: Recipient;
  onClose: () => void;
  onSaved: (id: string) => void;
}

export default function PersonForm({ person, onClose, onSaved }: PersonFormProps) {
  const [name, setName] = useState(person?.name ?? '');
  const [phone, setPhone] = useState(person?.phone ?? '');
  const [language, setLanguage] = useState(person?.language ?? 'es-ES');
  const [timezone, setTimezone] = useState(person?.timezone ?? MY_TIMEZONE);
  const zones = TIMEZONES.some(t => t.value === timezone)
    ? TIMEZONES
    : [{ label: placeOf(timezone), value: timezone }, ...TIMEZONES];

  const submit = async () => {
    const body = { name, phone, language, timezone };
    if (person) {
      await recipientApi.update(person._id, body);
      onSaved(person._id);
    } else {
      onSaved((await recipientApi.create(body))._id);
    }
  };

  return (
    <Modal title={person ? `Edit ${person.name}` : 'Who are you caring for?'} onClose={onClose}>
      <p lang={htmlLang(language)} className="mb-5 text-4xl font-bold text-cobalt" aria-hidden>{languageOf(language).hello}</p>
      <Form submit={person ? 'Save' : 'Add person'} busy="Saving..." onSubmit={submit}>
        <Field label="Name">
          <input className="input" value={name} onChange={e => setName(e.target.value)} maxLength={100} required data-autofocus />
        </Field>
        <Field label="They understand best">
          <select className="input" value={language} onChange={e => setLanguage(e.target.value)}>
            {LANGUAGES.map(l => (
              <option key={l.code} value={l.code}>{l.label === l.native ? l.label : `${l.label} (${l.native})`}</option>
            ))}
          </select>
        </Field>
        <Field label="Their phone" hint={useSettings()?.calls === 'simulated' ? 'With country code. Not dialed for now: calls ring in your browser.' : 'With country code'}>
          <input className="input" type="tel" value={phone} onChange={e => setPhone(e.target.value)} placeholder="+1 212 555 1234" required />
        </Field>
        <Field label="Where they live" hint="Calls follow the clock there">
          <select className="input" value={timezone} onChange={e => setTimezone(e.target.value)}>
            {zones.map(z => <option key={z.value} value={z.value}>{z.label}</option>)}
          </select>
        </Field>
      </Form>
    </Modal>
  );
}
