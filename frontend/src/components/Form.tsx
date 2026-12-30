import { useState, type FormEvent, type ReactNode } from 'react';
import { errorText } from '../api';

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block font-semibold">{label}</span>
      {children}
      {hint && <span className="mt-1.5 block text-sm text-soft">{hint}</span>}
    </label>
  );
}

export function ErrorNote({ children }: { children: ReactNode }) {
  return <p role="alert" className="font-medium text-alert">{children}</p>;
}

interface FormProps {
  submit: string;
  busy: string;
  /** Return false to stay on the form without an error, such as after showing a warning. */
  onSubmit: () => Promise<void | false>;
  children: ReactNode;
}

export function Form({ submit, busy, onSubmit, children }: FormProps) {
  const [error, setError] = useState('');
  const [sending, setSending] = useState(false);
  const handle = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setSending(true);
    try {
      if ((await onSubmit()) === false) setSending(false);
    } catch (err) {
      setError(errorText(err));
      setSending(false);
    }
  };
  return (
    <form onSubmit={handle} className="space-y-5">
      {children}
      {error && <ErrorNote>{error}</ErrorNote>}
      <button type="submit" disabled={sending} className="btn btn-main w-full">{sending ? busy : submit}</button>
    </form>
  );
}
