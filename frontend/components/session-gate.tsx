'use client';

import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { ApiError, hasSession, signIn } from '@/lib/api';
import Logo from '@/components/logo';

export default function SessionGate({ children }: { children: ReactNode }) {
  const [signedIn, setSignedIn] = useState<boolean | null>(null);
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

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = new FormData(event.currentTarget);
    setBusy(true);
    setError('');
    try {
      await signIn(String(body.get('email')), String(body.get('password')));
      setSignedIn(true);
    } catch (reason) {
      setError(reason instanceof ApiError && reason.status === 401
        ? 'Check your email and password and try again.'
        : reason instanceof Error ? reason.message : 'Unable to sign in. Please try again.');
    } finally {
      setBusy(false);
    }
  }

  if (signedIn === null) return <p className="p-6">Checking session…</p>;
  if (signedIn) return children;
  return (
    <main className="grid min-h-screen place-items-center bg-muted/30 p-6">
      <form onSubmit={submit} className="w-full max-w-sm space-y-5 rounded-xl border bg-background p-7 shadow-sm">
        <Logo />
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Sign in</h1>
          <p className="mt-1 text-sm text-muted-foreground">Use your project account to access the board.</p>
        </div>
        <label className="block text-sm font-medium">Email
          <input type="email" autoComplete="username" name="email" required className="mt-1 block w-full rounded-md border bg-background p-2" />
        </label>
        <label className="block text-sm font-medium">Password
          <input type="password" autoComplete="current-password" name="password" required className="mt-1 block w-full rounded-md border bg-background p-2" />
        </label>
        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
        <button type="submit" disabled={busy} className="w-full rounded-md bg-primary py-2 text-primary-foreground disabled:opacity-60">
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
    </main>
  );
}
