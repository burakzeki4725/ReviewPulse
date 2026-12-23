'use client';
// Administration (GET/PUT /api/admin/gemini-key, GET/PATCH /api/admin/users). Administrators only.
// The key goes one way: the backend stores it encrypted and never sends it back.

import { useEffect, useState, type FormEvent } from 'react';
import { toast } from 'sonner';
import { messageOf } from '@/components/board/task-fields';
import Hint from '@/components/hint';
import { ErrorState, LoadingState, PageHeader } from '@/components/states';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { getGeminiKeyStatus, getMe, getUsers, setGeminiKey, setUserActive, USERS_PER_PAGE } from '@/lib/api';
import type { GeminiKeyStatus, User } from '@/lib/types';
import { useData } from '@/lib/use-data';

export default function AdminPage() {
  const { data, error, reload } = useData(async () => {
    const [me, users, key] = await Promise.all([getMe(), getUsers(), getGeminiKeyStatus()]);
    return { me, users, key };
  });
  return (
    <>
      <PageHeader title="Administration" description="Gemini key and user accounts" />
      {error && <ErrorState message={error} onRetry={reload} />}
      {!data && !error && <LoadingState rows={2} />}
      {data && (
        <div className="space-y-6">
          <GeminiKey initial={data.key} />
          <Users initial={data.users} meId={data.me.id} />
        </div>
      )}
    </>
  );
}

const SOURCE: Record<string, string> = {
  database: 'A key saved here is in use.',
  environment: 'The key from the server environment is in use.',
};

function GeminiKey({ initial }: { initial: GeminiKeyStatus }) {
  const [status, setStatus] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => setStatus(initial), [initial]);

  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    setBusy(true);
    setError('');
    try {
      await setGeminiKey(String(new FormData(form).get('key')).trim());
      form.reset();
      setStatus(await getGeminiKeyStatus());
      toast.success('Gemini key saved');
    } catch (reason) {
      const message = messageOf(reason);
      setError(
        message.includes('REVIEWPULSE_SETTINGS_KEY')
          ? 'The server cannot encrypt the key yet. Set REVIEWPULSE_SETTINGS_KEY on the backend (see the README), restart it and try again.'
          : message,
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Gemini key</CardTitle>
        <CardDescription>
          {status.source ? SOURCE[status.source] : 'No key is configured. New reviews wait for analysis.'}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={save} className="space-y-3">
          <div className="max-w-md space-y-2">
            <Label htmlFor="gemini-key">{status.configured ? 'Replace the key' : 'Add a key'}</Label>
            <Input id="gemini-key" name="key" type="password" autoComplete="off" required maxLength={512} />
            <p className="text-xs text-muted-foreground">Stored encrypted and never shown again. It applies to every project.</p>
          </div>
          {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
          <Button type="submit" disabled={busy}>{busy ? 'Saving…' : 'Save key'}</Button>
        </form>
      </CardContent>
    </Card>
  );
}

function Users({ initial, meId }: { initial: User[]; meId: number }) {
  const [users, setUsers] = useState(initial);
  const [more, setMore] = useState(initial.length === USERS_PER_PAGE);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    setUsers(initial);
    setMore(initial.length === USERS_PER_PAGE);
  }, [initial]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError('');
    try {
      await action();
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setBusy(false);
    }
  }

  const toggle = (user: User) => run(async () => {
    const updated = await setUserActive(user.id, !user.active);
    setUsers((old) => old.map((u) => (u.id === updated.id ? updated : u)));
    toast.success(`${updated.email} ${updated.active ? 'activated' : 'deactivated'}`);
  });

  const loadMore = () => run(async () => {
    const next = await getUsers(users.length);
    setUsers((old) => [...old, ...next]);
    setMore(next.length === USERS_PER_PAGE);
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Users</CardTitle>
        <CardDescription>A deactivated user cannot sign in. Their projects and tasks are kept.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <ul className="divide-y rounded-md border" aria-label="Users">
          {users.map((u) => (
            <li key={u.id} className="flex flex-wrap items-center gap-2 px-3 py-2 text-sm">
              <span className="min-w-0 flex-1 break-all">{u.email}{u.id === meId && ' (you)'}</span>
              {u.is_admin && <Badge variant="outline">Administrator</Badge>}
              <Badge variant={u.active ? 'outline' : 'secondary'}>{u.active ? 'Active' : 'Inactive'}</Badge>
              {u.id !== meId && (
                <Hint align="end" text={u.active ? 'Blocks sign-in for this account' : 'Allows sign-in again'}>
                  <Button variant="outline" size="sm" disabled={busy} onClick={() => toggle(u)} aria-label={`${u.active ? 'Deactivate' : 'Activate'} ${u.email}`}>
                    {u.active ? 'Deactivate' : 'Activate'}
                  </Button>
                </Hint>
              )}
            </li>
          ))}
        </ul>
        {more && <Button variant="outline" size="sm" disabled={busy} onClick={loadMore}>Load more</Button>}
        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
      </CardContent>
    </Card>
  );
}
