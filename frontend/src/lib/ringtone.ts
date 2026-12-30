let context: AudioContext | null = null;

/**
 * Phones, iPhones above all, only allow sound that a tap has unlocked. Use the first
 * tap anywhere to unlock both the ringtone and speech for calls that come later.
 */
export function unlockSoundOnFirstTap(): () => void {
  const events = ['pointerup', 'touchend', 'keydown'] as const;
  const unlock = () => {
    stop();
    try {
      context ??= new AudioContext();
      void context.resume();
      if ('speechSynthesis' in window && !speechSynthesis.speaking) {
        const silence = new SpeechSynthesisUtterance(' ');
        silence.volume = 0;
        speechSynthesis.speak(silence);
      }
    } catch {
      // No sound on this device; calls still show on screen
    }
  };
  const stop = () => events.forEach(e => window.removeEventListener(e, unlock));
  events.forEach(e => window.addEventListener(e, unlock));
  return stop;
}

function note(audio: AudioContext, frequency: number, at: number) {
  const osc = audio.createOscillator();
  const gain = audio.createGain();
  osc.frequency.value = frequency;
  gain.gain.setValueAtTime(0, at);
  gain.gain.linearRampToValueAtTime(0.12, at + 0.03);
  gain.gain.exponentialRampToValueAtTime(0.001, at + 0.5);
  osc.connect(gain).connect(audio.destination);
  osc.start(at);
  osc.stop(at + 0.55);
}

/** A soft two-note ring. Returns a function that stops it. */
export function startRinging(): () => void {
  const ring = () => {
    if (context?.state !== 'running') return;
    note(context, 659, context.currentTime);
    note(context, 880, context.currentTime + 0.22);
  };
  ring();
  const timer = setInterval(ring, 1800);
  return () => clearInterval(timer);
}
