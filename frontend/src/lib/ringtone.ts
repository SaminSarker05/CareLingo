/** A soft two-note ring. Returns a function that stops it. Browsers may mute it until the page is clicked. */
export function startRinging(): () => void {
  let context: AudioContext;
  try {
    context = new AudioContext();
  } catch {
    return () => {};
  }
  const note = (frequency: number, at: number) => {
    const osc = context.createOscillator();
    const gain = context.createGain();
    osc.frequency.value = frequency;
    gain.gain.setValueAtTime(0, at);
    gain.gain.linearRampToValueAtTime(0.12, at + 0.03);
    gain.gain.exponentialRampToValueAtTime(0.001, at + 0.5);
    osc.connect(gain).connect(context.destination);
    osc.start(at);
    osc.stop(at + 0.55);
  };
  const ring = () => {
    if (context.state !== 'running') return;
    note(659, context.currentTime);
    note(880, context.currentTime + 0.22);
  };
  ring();
  const timer = setInterval(ring, 1800);
  return () => {
    clearInterval(timer);
    void context.close();
  };
}
