'use client';
// Project settings: members (GET/POST/DELETE /api/projects/{id}/members), name and hourly import
// (PATCH /api/projects/{id}) and deletion (DELETE). Everyone sees the members; only owners can change anything.

import { useState, type FormEvent } from 'react';
import { Settings, Trash2, UserPlus } from 'lucide-react';
import { toast } from 'sonner';
import { messageOf } from '@/components/board/task-fields';
import Hint from '@/components/hint';
import { useProject } from '@/components/project-bar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';
import { addMember, deleteProject, removeMember, updateProject } from '@/lib/api';
import type { Member } from '@/lib/types';
import { refreshAnalysisViews } from '@/lib/use-data';

export default function ProjectSettings() {
  const { active, isOwner } = useProject();
  const [open, setOpen] = useState(false);
  return (
    <>
      <Hint align="end" text="Members, project name, hourly import and deletion">
        <Button variant="outline" size="sm" onClick={() => setOpen(true)}>
          <Settings /> Project settings
        </Button>
      </Hint>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle className="break-words pr-6">{active.name}</DialogTitle>
            <DialogDescription>
              {isOwner ? 'Manage members and project settings.' : 'Only project owners can change members and settings.'}
            </DialogDescription>
          </DialogHeader>
          <Members />
          {isOwner && (
            <>
              <Separator />
              <Details />
              <Separator />
              <DeleteProject onDeleted={() => setOpen(false)} />
            </>
          )}
        </DialogContent>
      </Dialog>
    </>
  );
}

function Members() {
  const { active, members, isOwner, meId, reloadMembers } = useProject();
  const [confirming, setConfirming] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function run(action: () => Promise<unknown>, done: string) {
    setBusy(true);
    setError('');
    try {
      await action();
      await reloadMembers();
      toast.success(done);
      return true;
    } catch (e) {
      const message = messageOf(e);
      setError(
        message === 'Registered user not found'
          ? 'No active account uses this email. Ask your teammate to register first, then add them again.'
          : message,
      );
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    const email = String(data.get('email')).trim();
    if (await run(() => addMember(email, data.get('role') as Member['role'], active.id), `${email} added`)) form.reset();
  }

  async function remove(m: Member) {
    if (await run(() => removeMember(m.user_id, active.id), `${m.email} removed`)) refreshAnalysisViews();
    setConfirming(null);
  }

  return (
    <section className="space-y-3" aria-label="Members">
      <h3 className="font-semibold">Members <span className="text-muted-foreground">({members.length})</span></h3>
      <ul className="divide-y rounded-md border">
        {members.map((m) => (
          <li key={m.user_id} className="flex flex-wrap items-center gap-2 px-3 py-2 text-sm">
            <span className="min-w-0 flex-1 break-all">
              {m.email}
              {m.user_id === meId && ' (you)'}
              {!m.active && ' (inactive)'}
            </span>
            <Badge variant="outline">{m.role}</Badge>
            {isOwner && m.user_id !== meId && (
              confirming === m.user_id ? (
                <>
                  <Button variant="ghost" size="sm" disabled={busy} onClick={() => setConfirming(null)}>Keep</Button>
                  <Button variant="destructive" size="sm" disabled={busy} onClick={() => remove(m)}>Remove</Button>
                </>
              ) : (
                <Button variant="ghost" size="sm" aria-label={`Remove ${m.email}`} title="Remove from project" onClick={() => setConfirming(m.user_id)}>
                  <Trash2 />
                </Button>
              )
            )}
          </li>
        ))}
      </ul>
      {confirming !== null && <p className="text-xs text-muted-foreground">Tasks assigned to this member become unassigned.</p>}
      {isOwner && (
        <form onSubmit={add} className="flex flex-wrap items-end gap-2">
          <div className="min-w-48 flex-1 space-y-2">
            <Label htmlFor="member-email">Add a registered teammate</Label>
            <Input id="member-email" name="email" type="email" required placeholder="name@example.com" />
          </div>
          <select name="role" aria-label="Role" defaultValue="Developer" className="h-9 rounded-md border bg-background px-3 text-sm">
            <option>Developer</option>
            <option>Owner</option>
          </select>
          <Button type="submit" disabled={busy}><UserPlus /> Add</Button>
        </form>
      )}
      {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
    </section>
  );
}

function Details() {
  const { active, projectChanged } = useProject();
  const [name, setName] = useState(active.name);
  const [autoImport, setAutoImport] = useState(active.auto_import);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const changed = name.trim() !== active.name || autoImport !== active.auto_import;

  async function save(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      const updated = await updateProject({ name: name.trim(), auto_import: autoImport }, active.id);
      projectChanged(updated);
      setName(updated.name);
      toast.success('Project saved');
    } catch (reason) {
      setError(messageOf(reason));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="space-y-3">
      <div className="space-y-2">
        <Label htmlFor="settings-name">Project name</Label>
        <Input id="settings-name" required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} />
      </div>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" className="h-4 w-4" checked={autoImport} onChange={(e) => setAutoImport(e.target.checked)} />
        Import new App Store reviews every hour
      </label>
      {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
      <Button type="submit" disabled={busy || !changed || !name.trim()}>{busy ? 'Saving…' : 'Save project'}</Button>
    </form>
  );
}

function DeleteProject({ onDeleted }: { onDeleted: () => void }) {
  const { active, projectRemoved } = useProject();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function remove() {
    setBusy(true);
    setError('');
    try {
      await deleteProject(active.id);
      toast.success(`${active.name} deleted`);
      onDeleted();
      projectRemoved(active.id);
    } catch (e) {
      setError(messageOf(e));
      setBusy(false);
    }
  }

  return (
    <section className="space-y-2" aria-label="Delete project">
      {confirming ? (
        <>
          <p className="text-sm">Delete “{active.name}” with all its reviews, analyses and tasks? This cannot be undone.</p>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" disabled={busy} onClick={() => setConfirming(false)}>Keep project</Button>
            <Button variant="destructive" size="sm" disabled={busy} onClick={remove}>{busy ? 'Deleting…' : 'Delete permanently'}</Button>
          </div>
        </>
      ) : (
        <Button variant="ghost" className="text-destructive" onClick={() => setConfirming(true)}><Trash2 /> Delete project</Button>
      )}
      {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
    </section>
  );
}
