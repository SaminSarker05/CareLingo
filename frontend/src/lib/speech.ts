import type { Segment } from '../types';
import { htmlLang } from './phrases';

// macOS ships novelty voices alongside the natural ones; prefer the natural voice for each language
const PREFERRED = ['Samantha', 'Lekha', 'Tingting', 'Sinji', 'Sin-ji', 'Majed', 'Vani', 'Linh', 'Mónica', 'Thomas', 'Anna', 'Luciana', 'Yuna', 'Kyoko'];

function loadVoices(): Promise<SpeechSynthesisVoice[]> {
  const ready = speechSynthesis.getVoices();
  if (ready.length) return Promise.resolve(ready);
  return new Promise(resolve => {
    const done = () => resolve(speechSynthesis.getVoices());
    speechSynthesis.addEventListener('voiceschanged', done, { once: true });
    setTimeout(done, 1500);
  });
}

function pickVoice(voices: SpeechSynthesisVoice[], code: string) {
  const want = htmlLang(code).toLowerCase();
  const norm = (v: SpeechSynthesisVoice) => v.lang.replace('_', '-').toLowerCase();
  let matches = voices.filter(v => norm(v) === want);
  // Any regional accent will do, except in Chinese, where the region decides the language
  if (!matches.length && !want.startsWith('zh')) {
    matches = voices.filter(v => norm(v).split('-')[0] === want.split('-')[0]);
  }
  return matches.find(v => PREFERRED.some(name => v.name.startsWith(name))) ?? matches[0];
}

let session = 0;
let current: SpeechSynthesisUtterance | null = null; // Chrome drops the end event if this is garbage-collected

export function stopSpeaking() {
  session++;
  if ('speechSynthesis' in window) speechSynthesis.cancel();
}

/** Speaks each segment in its own language. Resolves false if this device lacks a voice for one of them. */
export async function speak(segments: Segment[]): Promise<boolean> {
  if (!('speechSynthesis' in window)) return false;
  stopSpeaking();
  const mine = session;
  const voices = await loadVoices();
  let complete = true;
  for (const segment of segments) {
    if (mine !== session) return true;
    const voice = pickVoice(voices, segment.lang);
    if (!voice) {
      complete = false;
      continue;
    }
    const finished = await new Promise<boolean>(resolve => {
      const utterance = new SpeechSynthesisUtterance(segment.text);
      utterance.voice = voice;
      utterance.lang = voice.lang;
      utterance.rate = 0.9;
      utterance.onend = () => resolve(true);
      utterance.onerror = e => resolve(e.error === 'canceled' || e.error === 'interrupted');
      current = utterance;
      speechSynthesis.speak(current);
    });
    complete &&= finished;
  }
  return complete;
}
