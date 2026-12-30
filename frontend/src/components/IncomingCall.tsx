import { useCallback, useEffect, useRef, useState } from 'react';
import { callApi, errorText } from '../api';
import { CALLS_CHANGED, announceCallsChanged } from '../lib/events';
import { colorsOf } from '../lib/format';
import { htmlLang, languageOf } from '../lib/phrases';
import { startRinging, unlockSoundOnFirstTap } from '../lib/ringtone';
import { speak, stopSpeaking, type SpeechResult } from '../lib/speech';
import type { RingingCall } from '../types';
import Capsule from './Capsule';
import { PlayButton, SpeechProblem, SpokenText } from './Spoken';

/** Stands in for the patient's phone while calls are simulated. */
export default function IncomingCall() {
  const [call, setCall] = useState<RingingCall | null>(null);
  const [answered, setAnswered] = useState(false);
  const [error, setError] = useState('');
  const [speech, setSpeech] = useState<SpeechResult>('ok');
  const dialog = useRef<HTMLDialogElement>(null);
  const responding = useRef(false); // from tapping a button until the call is closed

  const poll = useCallback(async () => {
    if (responding.current) return;
    try {
      const next = await callApi.next();
      // An answer may have been tapped while this request was on its way
      if (!responding.current) setCall(next);
    } catch {
      // The page itself reports connection problems; keep listening
    }
  }, []);

  useEffect(() => unlockSoundOnFirstTap(), []);
  useEffect(() => {
    let last = 0;
    // A hidden tab can still ring, so keep asking, but less often
    const tick = () => {
      if (document.hidden && Date.now() - last < 14000) return;
      last = Date.now();
      void poll();
    };
    tick();
    const timer = setInterval(tick, 3000);
    window.addEventListener(CALLS_CHANGED, poll);
    document.addEventListener('visibilitychange', poll);
    return () => {
      clearInterval(timer);
      window.removeEventListener(CALLS_CHANGED, poll);
      document.removeEventListener('visibilitychange', poll);
    };
  }, [poll]);

  const id = call?._id;
  const name = call?.recipient.name;
  useEffect(() => {
    if (!id) return;
    setError('');
    const el = dialog.current!;
    if (!el.open) el.showModal();
    // Focus the call itself, so a key pressed mid-typing can't answer or decline it
    el.focus();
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
    responding.current = false;
    setCall(null);
    setAnswered(false);
    setSpeech('ok');
    announceCallsChanged();
  };
  const respond = async (action: 'answer' | 'decline') => {
    if (responding.current) return;
    responding.current = true;
    setError('');
    try {
      await callApi.respond(call._id, action);
    } catch (err) {
      responding.current = false; // still ringing: they can tap again, or the next poll moves on
      setError(errorText(err));
      return;
    }
    if (action === 'decline') return close();
    setAnswered(true);
    setSpeech(await speak(call.message.segments));
  };

  const { recipient, message } = call;
  return (
    <dialog
      ref={dialog}
      tabIndex={-1}
      aria-label={`Call to ${recipient.name}`}
      onKeyDown={e => { if (e.key === 'Escape') { e.preventDefault(); if (answered) close(); } }}
      onCancel={e => e.preventDefault()}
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
        <>
          <div className="mb-2"><SpeechProblem result={speech} /></div>
          <div className="flex flex-wrap items-center gap-2 text-ink">
            <PlayButton segments={message.segments} label="Hear it again" onPlay={() => setSpeech('ok')} />
            <button type="button" onClick={close} className="btn btn-main flex-1">Hang up</button>
          </div>
        </>
      ) : (
        <div className="grid grid-cols-2 gap-2">
          <button type="button" onClick={() => respond('decline')} className="btn btn-main">Don't answer</button>
          <button type="button" onClick={() => respond('answer')} className="btn bg-white text-ink hover:bg-butter">Answer</button>
        </div>
      )}
    </dialog>
  );
}
