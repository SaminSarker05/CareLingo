import { useCallback, useEffect, useRef, useState } from 'react';
import { callApi, errorText } from '../api';
import { CALLS_CHANGED, announceCallsChanged } from '../lib/events';
import { colorsOf } from '../lib/format';
import { htmlLang, languageOf } from '../lib/phrases';
import { startRinging } from '../lib/ringtone';
import { speak, stopSpeaking } from '../lib/speech';
import type { RingingCall } from '../types';
import Capsule from './Capsule';
import { PlayButton, SpokenText } from './Spoken';

/** Stands in for the patient's phone while calls are simulated. */
export default function IncomingCall() {
  const [call, setCall] = useState<RingingCall | null>(null);
  const [answered, setAnswered] = useState(false);
  const [error, setError] = useState('');
  const dialog = useRef<HTMLDialogElement>(null);

  const poll = useCallback(async () => {
    try {
      setCall(await callApi.ringing());
    } catch {
      // The page itself reports connection problems; keep listening
    }
  }, []);

  // While ringing this also notices when the call times out. Once answered, leave it on screen.
  useEffect(() => {
    if (answered) return;
    void poll();
    const timer = setInterval(poll, 3000);
    window.addEventListener(CALLS_CHANGED, poll);
    return () => {
      clearInterval(timer);
      window.removeEventListener(CALLS_CHANGED, poll);
    };
  }, [answered, poll]);

  const id = call?._id;
  const name = call?.recipient.name;
  useEffect(() => {
    if (!id) return;
    const el = dialog.current!;
    if (!el.open) el.showModal();
    return () => el.close();
  }, [id]);
  useEffect(() => {
    if (!id || answered) return;
    const title = document.title;
    document.title = `Calling ${name}`;
    const stop = startRinging();
    return () => {
      stop();
      document.title = title;
    };
  }, [id, name, answered]);

  if (!call) return null;

  const close = () => {
    stopSpeaking();
    setCall(null);
    setAnswered(false);
    setError('');
    announceCallsChanged();
  };
  const respond = async (action: 'answer' | 'decline') => {
    try {
      await callApi.respond(call._id, action);
    } catch (err) {
      setError(errorText(err));
      return;
    }
    if (action === 'decline') return close();
    setAnswered(true);
    void speak(call.message.segments);
  };

  const { recipient, message } = call;
  return (
    <dialog
      ref={dialog}
      aria-label={`Call to ${recipient.name}`}
      onCancel={e => { e.preventDefault(); if (answered) close(); else void respond('decline'); }}
      style={{ ...colorsOf(recipient.color), background: 'var(--a)', color: 'var(--on-a)' }}
      className="min-h-[34rem] w-[min(23rem,calc(100vw-1.5rem))] rounded-[2.5rem] p-7 open:flex open:flex-col"
    >
      <p>{answered ? 'On the call' : call.kind === 'test' ? 'Test call' : 'Reminder call'}</p>
      <h2 className="mt-1 text-3xl font-bold">{recipient.name}</h2>
      <p>{recipient.phone}</p>

      <div className="flex flex-1 flex-col justify-center py-7">
        {answered ? (
          <div className="rounded-3xl bg-white p-5 text-ink">
            <p className="text-xl leading-snug font-medium"><SpokenText segments={message.segments} /></p>
            {recipient.language !== 'en-US' && <p className="mt-3 text-soft">{message.english}</p>}
          </div>
        ) : (
          <div className="flex flex-col items-center gap-9">
            <span className="rounded-full bg-white p-9" style={{ '--b': 'color-mix(in srgb, var(--a) 45%, white)' } as React.CSSProperties}>
              <span className="flex size-20 items-center justify-center"><Capsule size={84} className="ringing" /></span>
            </span>
            <p lang={htmlLang(recipient.language)} className="text-3xl font-bold">{languageOf(recipient.language).hello}</p>
          </div>
        )}
      </div>

      {error && <p role="alert" className="mb-3 rounded-xl bg-white px-3 py-2 text-alert">{error}</p>}
      {answered ? (
        <div className="flex flex-wrap items-center gap-2 text-ink">
          <PlayButton segments={message.segments} label="Hear it again" />
          <button type="button" onClick={close} className="btn btn-main flex-1">Hang up</button>
        </div>
      ) : error ? (
        <button type="button" onClick={close} className="btn btn-main">Close</button>
      ) : (
        <div className="grid grid-cols-2 gap-2">
          <button type="button" onClick={() => respond('decline')} className="btn btn-main">Don't answer</button>
          <button type="button" onClick={() => respond('answer')} className="btn bg-white text-ink hover:bg-butter" autoFocus>Answer</button>
        </div>
      )}
    </dialog>
  );
}
