'use client';
// Sign-in gate (Eylül) with account registration (Burak, Step 6).
// Registration uses POST /api/auth/register, which returns a token, so the new user is signed in at once.

import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { ApiError, hasSession, signIn, signUp } from '@/lib/api';
import Logo from '@/components/logo';

type Mode = 'signin' | 'register';

export default function SessionGate({ children }: { children: ReactNode }) {
  const [signedIn, setSignedIn] = useState<boolean | null>(null);
  const [mode, setMode] = useState<Mode>('signin');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setSignedIn(hasSession());
    function expired() {
      setSignedIn(false);
      setError('Your session ended. Please sign in again.');
    }
    window.addEventListener('reviewpulse:expired', expired);
    return () => window.removeEventListener('reviewpulse:expired', expired);
  }, []);

  function switchMode(next: Mode) {
    setMode(next);
    setError('');
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = new FormData(event.currentTarget);
    const email = String(body.get('email'));
    const password = String(body.get('password'));
    setBusy(true);
    setError('');
    try {
      if (mode === 'register') {
        if (password !== String(body.get('confirm'))) {
          setError('The two passwords do not match.');
          return;
        }
        await signUp(email, password);
      } else {
        await signIn(email, password);
      }
      setSignedIn(true);
    } catch (reason) {
      if (reason instanceof ApiError && mode === 'signin' && reason.status === 401) {
        setError('Check your email and password and try again.');
      } else if (reason instanceof ApiError && mode === 'register' && reason.status === 409) {
        setError('An account with this email already exists. Sign in instead.');
      } else {
        setError(reason instanceof Error ? reason.message.replace(/^API error \d+: /, '') : 'Something went wrong. Please try again.');
      }
    } finally {
      setBusy(false);
    }
  }

  if (signedIn === null) return <p className="p-6">Checking session…</p>;
  if (signedIn) return children;

  const registering = mode === 'register';
  return (
    <main className="grid min-h-screen place-items-center bg-muted/30 p-6">
      <form key={mode} onSubmit={submit} className="w-full max-w-sm space-y-5 rounded-xl border bg-background p-7 shadow-sm">
        <Logo />
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{registering ? 'Create an account' : 'Sign in'}</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {registering ? 'Create your account, then create or join a project.' : 'Use your project account to access the board.'}
          </p>
        </div>
        <label className="block text-sm font-medium">Email
          <input type="email" autoComplete={registering ? 'email' : 'username'} name="email" required className="mt-1 block w-full rounded-md border bg-background p-2" />
        </label>
        <div>
          <label className="block text-sm font-medium">Password
            <input
              type="password"
              autoComplete={registering ? 'new-password' : 'current-password'}
              name="password"
              required
              minLength={registering ? 8 : undefined}
              aria-describedby={registering ? 'password-rule' : undefined}
              className="mt-1 block w-full rounded-md border bg-background p-2"
            />
          </label>
          {registering && (
            <p id="password-rule" className="mt-1 text-xs text-muted-foreground">At least 8 characters, with at least one letter and one digit.</p>
          )}
        </div>
        {registering && (
          <label className="block text-sm font-medium">Confirm password
            <input type="password" autoComplete="new-password" name="confirm" required className="mt-1 block w-full rounded-md border bg-background p-2" />
          </label>
        )}
        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
        <button type="submit" disabled={busy} className="w-full rounded-md bg-primary py-2 text-primary-foreground disabled:opacity-60">
          {busy ? (registering ? 'Creating account…' : 'Signing in…') : registering ? 'Create account' : 'Sign in'}
        </button>
        <p className="text-center text-sm text-muted-foreground">
          {registering ? 'Already have an account? ' : 'New to ReviewPulse? '}
          <button type="button" className="font-medium text-foreground underline underline-offset-4" onClick={() => switchMode(registering ? 'signin' : 'register')}>
            {registering ? 'Sign in' : 'Create an account'}
          </button>
        </p>
      </form>
    </main>
  );
}
