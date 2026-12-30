import { useEffect, useState } from 'react';
import type { Segment } from '../types';
import { htmlLang, textDir } from '../lib/phrases';
import { speak, stopSpeaking } from '../lib/speech';

export function SpokenText({ segments }: { segments: Segment[] }) {
  return (
    <>
      {segments.map((s, i) => (
        <span key={i} lang={htmlLang(s.lang)} dir={textDir(s.lang)} className="block">{s.text}</span>
      ))}
    </>
  );
}

export function PlayButton({ segments, label = 'Listen' }: { segments: Segment[]; label?: string }) {
  const [playing, setPlaying] = useState(false);
  const [silent, setSilent] = useState(false);
  useEffect(() => () => stopSpeaking(), []);

  const toggle = async () => {
    if (playing) {
      stopSpeaking();
      setPlaying(false);
      return;
    }
    setPlaying(true);
    setSilent(!(await speak(segments)));
    setPlaying(false);
  };
  return (
    <>
      <button type="button" onClick={toggle} className="btn btn-quiet">
        <span aria-hidden className="text-xs">{playing ? '■' : '▶'}</span>
        {playing ? 'Stop' : label}
      </button>
      {silent && <span className="text-sm text-soft">This device has no voice for part of this message.</span>}
    </>
  );
}
