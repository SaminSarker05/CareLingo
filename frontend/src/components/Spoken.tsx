import { useEffect, useState } from 'react';
import type { Segment } from '../types';
import { htmlLang, textDir } from '../lib/phrases';
import { speak, stopSpeaking, type SpeechResult } from '../lib/speech';

export function SpokenText({ segments }: { segments: Segment[] }) {
  return (
    <>
      {segments.map((s, i) => (
        <span key={i} lang={htmlLang(s.lang)} dir={textDir(s.lang)} className="block">{s.text}</span>
      ))}
    </>
  );
}

export function SpeechProblem({ result }: { result: SpeechResult }) {
  if (result === 'ok') return null;
  return (
    <span role="status" className="text-sm">
      {result === 'blocked'
        ? "Your browser didn't play the sound. Tap to try again."
        : 'This device has no voice for part of this message.'}
    </span>
  );
}

export function PlayButton({ segments, label = 'Listen', onPlay }: { segments: Segment[]; label?: string; onPlay?: () => void }) {
  const [playing, setPlaying] = useState(false);
  const [result, setResult] = useState<SpeechResult>('ok');
  useEffect(() => () => stopSpeaking(), []);

  const toggle = async () => {
    if (playing) {
      stopSpeaking();
      setPlaying(false);
      return;
    }
    onPlay?.();
    setPlaying(true);
    setResult(await speak(segments));
    setPlaying(false);
  };
  return (
    <>
      <button type="button" onClick={toggle} className="btn btn-quiet">
        <span aria-hidden className="text-xs">{playing ? '■' : '▶'}</span>
        {playing ? 'Stop' : label}
      </button>
      <SpeechProblem result={result} />
    </>
  );
}
