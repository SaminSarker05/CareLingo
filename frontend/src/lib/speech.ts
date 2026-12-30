import type { Segment } from '../types';
import { htmlLang } from './phrases';

/** no-voice: this device can't speak a language. blocked: the browser wouldn't play sound. */
export type SpeechResult = 'ok' | 'no-voice' | 'blocked';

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
  // Voices on the device keep the message private and work offline
  const local = matches.filter(v => v.localService);
  const pool = local.length ? local : matches;
  return pool.find(v => PREFERRED.some(name => v.name.startsWith(name))) ?? pool[0];
}

let session = 0;
let current: SpeechSynthesisUtterance | null = null; // Chrome drops the end event if this is garbage-collected

export function stopSpeaking() {
  session++;
  if ('speechSynthesis' in window) speechSynthesis.cancel();
}

function speakOne(text: string, voice: SpeechSynthesisVoice): Promise<SpeechResult> {
  return new Promise(resolve => {
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.voice = voice;
    utterance.lang = voice.lang;
    utterance.rate = 0.9;
    // Phones may swallow blocked speech without reporting an error
    const silent = setTimeout(() => {
      speechSynthesis.cancel();
      resolve('blocked');
    }, 5000);
    utterance.onstart = () => clearTimeout(silent);
    utterance.onend = () => { clearTimeout(silent); resolve('ok'); };
    utterance.onerror = e => {
      clearTimeout(silent);
      resolve(e.error === 'canceled' || e.error === 'interrupted' ? 'ok' : 'blocked');
    };
    current = utterance;
    speechSynthesis.speak(current);
  });
}

/** Speaks each segment in its own language, and reports the first problem. */
export async function speak(segments: Segment[]): Promise<SpeechResult> {
  if (!('speechSynthesis' in window)) return 'no-voice';
  stopSpeaking();
  const mine = session;
  const voices = await loadVoices();
  let result: SpeechResult = 'ok';
  for (const segment of segments) {
    if (mine !== session) return 'ok';
    const voice = pickVoice(voices, segment.lang);
    const outcome = voice ? await speakOne(segment.text, voice) : 'no-voice';
    if (outcome === 'blocked') return mine === session ? 'blocked' : 'ok';
    if (outcome !== 'ok') result = outcome;
  }
  return result;
}
