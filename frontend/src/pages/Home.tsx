import { useEffect, useState } from 'react';
import AuthModal, { type AuthMode } from '../components/AuthModal';
import { PlayButton } from '../components/Spoken';
import { useAuth } from '../context/AuthContext';
import { useSettings } from '../lib/useSettings';
import { LANGUAGES, htmlLang, languageOf, sampleReminder, textDir, type LanguageCode } from '../lib/phrases';

const TOUR: LanguageCode[] = ['hi-IN', 'es-ES', 'cmn-CN', 'arb', 'vi-VN', 'ko-KR', 'ta-IN', 'fr-FR'];

export default function Home() {
  const { expired } = useAuth();
  const settings = useSettings();
  const [mode, setMode] = useState<AuthMode | null>(expired ? 'login' : null);
  const [code, setCode] = useState<LanguageCode>(TOUR[0]);
  const [touring, setTouring] = useState(() => !matchMedia('(prefers-reduced-motion: reduce)').matches);

  useEffect(() => {
    if (!touring || mode) return;
    const timer = setInterval(() => setCode(c => TOUR[(TOUR.indexOf(c) + 1) % TOUR.length]), 3500);
    return () => clearInterval(timer);
  }, [touring, mode]);

  const language = languageOf(code);
  return (
    <main className="pb-20">
      {expired && <p role="status" className="mb-4 rounded-2xl bg-butter px-5 py-3">Your session expired. Please log in again.</p>}

      <div className="grid gap-12 pt-6 md:grid-cols-[1fr_1.1fr] md:items-center md:gap-16 md:pt-14">
        <div>
          <h1 className="text-5xl leading-[1.02] font-extrabold text-balance sm:text-6xl">Medicine reminders in their own language</h1>
          <p className="mt-6 max-w-md text-xl text-soft">
            You set the schedule. When a dose is due, CareLingo calls and says what it's time for, in words they grew up with.
          </p>
          {settings?.calls === 'simulated' && (
            <p className="mt-4 max-w-md text-soft">For now, calls ring in this browser while CareLingo is open. They don't reach a phone yet.</p>
          )}
          <div className="mt-8 flex flex-wrap gap-3">
            <button className="btn btn-main" onClick={() => setMode('signup')}>Create an account</button>
            <button className="btn btn-quiet" onClick={() => setMode('login')}>Log in</button>
          </div>
        </div>

        <section aria-label="Hear a sample reminder" className="flex min-h-[27rem] flex-col rounded-[2.5rem] bg-cobalt p-7 text-white sm:p-9" onPointerEnter={() => setTouring(false)} onFocus={() => setTouring(false)}>
          <div lang={htmlLang(code)} dir={textDir(code)} className="flex-1">
            <p className="text-5xl leading-tight font-bold text-butter sm:text-6xl">{language.hello}</p>
            <p className="mt-5 text-2xl leading-snug">{sampleReminder(code)}</p>
          </div>
          <p className="mt-6 text-white/80">{sampleReminder('en-US')}</p>
          <div className="mt-5 flex flex-wrap items-center gap-3 text-ink">
            <PlayButton key={code} segments={[{ lang: code, text: sampleReminder(code) }]} label={`Listen in ${language.label}`} />
          </div>
        </section>
      </div>

      <div className="mt-10 flex flex-wrap gap-x-5 gap-y-1 text-lg" role="group" aria-label="Languages">
        {LANGUAGES.map(l => (
          <button
            key={l.code}
            lang={htmlLang(l.code)}
            title={l.label}
            aria-pressed={l.code === code}
            onClick={() => { setTouring(false); setCode(l.code); }}
            className="py-2 text-soft underline decoration-transparent decoration-3 underline-offset-8 hover:text-ink aria-pressed:font-semibold aria-pressed:text-ink aria-pressed:decoration-butter"
          >
            {l.native}
          </button>
        ))}
      </div>

      {mode && <AuthModal mode={mode} onMode={setMode} onClose={() => setMode(null)} />}
    </main>
  );
}
