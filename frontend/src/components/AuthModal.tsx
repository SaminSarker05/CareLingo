import { useState } from 'react';
import { authApi } from '../api';
import { useAuth } from '../context/AuthContext';
import { useSettings } from '../lib/useSettings';
import { Field, Form } from './Form';
import Modal from './Modal';

export type AuthMode = 'login' | 'signup';

export default function AuthModal({ mode, onMode, onClose }: { mode: AuthMode; onMode: (m: AuthMode) => void; onClose: () => void }) {
  const { login } = useAuth();
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const settings = useSettings();
  const signup = mode === 'signup';

  const submit = async () => {
    const res = await (signup ? authApi.register({ name, email, phone, password, code }) : authApi.login({ email, password }));
    login(res.token, res.name); // App then moves on to the people page
  };

  return (
    <Modal title={signup ? 'Create your account' : 'Welcome back'} onClose={onClose}>
      <Form key={mode} submit={signup ? 'Create account' : 'Log in'} busy="One moment..." onSubmit={submit}>
        {signup && (
          <>
            {settings?.invite_only && (
              <Field label="Invite code" hint="From the person who told you about CareLingo">
                <input className="input" value={code} onChange={e => setCode(e.target.value)} autoComplete="off" required />
              </Field>
            )}
            <Field label="Your name">
              <input className="input" value={name} onChange={e => setName(e.target.value)} autoComplete="name" required data-autofocus />
            </Field>
            <Field label="Your phone" hint="With country code">
              <input className="input" type="tel" value={phone} onChange={e => setPhone(e.target.value)} autoComplete="tel" placeholder="+1 212 555 1234" required />
            </Field>
          </>
        )}
        <Field label="Email">
          <input className="input" type="email" value={email} onChange={e => setEmail(e.target.value)} autoComplete="email" required data-autofocus={signup ? undefined : true} />
        </Field>
        <Field label="Password" hint={signup ? 'At least 8 characters' : undefined}>
          <input className="input" type="password" value={password} onChange={e => setPassword(e.target.value)} minLength={signup ? 8 : undefined} autoComplete={signup ? 'new-password' : 'current-password'} required />
        </Field>
      </Form>
      <p className="mt-5 text-center text-soft">
        {signup ? 'Already have an account?' : 'New here?'}{' '}
        <button type="button" className="link font-semibold text-ink" onClick={() => onMode(signup ? 'login' : 'signup')}>
          {signup ? 'Log in' : 'Create an account'}
        </button>
      </p>
    </Modal>
  );
}
