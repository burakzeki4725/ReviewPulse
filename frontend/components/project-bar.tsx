'use client';
// Step 6: project selection. Lists the signed-in user's projects (GET /api/projects),
// remembers the choice per tab, and creates projects (POST /api/projects; creator becomes Owner).
// Every scoped API call uses the active project; AppLayout remounts the page when it changes.

import { createContext, useCallback, useContext, useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { FolderPlus } from 'lucide-react';
import { createProject, getMe, getMembers, getProjects, setActiveProject } from '@/lib/api';
import type { Member, Project } from '@/lib/types';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { EmptyState, ErrorState, LoadingState } from '@/components/states';

const STORED = 'reviewpulse.project';

type Ctx = {
  projects: Project[];
  active: Project;
  select: (id: number) => void;
  openCreate: () => void;
  /** Active project's members (empty until loaded). */
  members: Member[];
  /** Upload, category correction and task edits are owner-only on the backend. */
  isOwner: boolean;
};
const ProjectContext = createContext<Ctx | null>(null);

export function useProject() {
  const ctx = useContext(ProjectContext);
  if (!ctx) throw new Error('useProject must be used inside ProjectProvider');
  return ctx;
}

export function ProjectProvider({ children }: { children: ReactNode }) {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [meId, setMeId] = useState<number | null>(null);
  const [members, setMembers] = useState<Member[]>([]);

  useEffect(() => {
    getMe().then((u) => setMeId(u.id)).catch(() => setMeId(null));
  }, []);

  // Members (and so the user's role) belong to the active project: reload on every switch.
  useEffect(() => {
    if (activeId === null) return;
    let current = true;
    setMembers([]);
    getMembers(activeId).then((m) => current && setMembers(m)).catch(() => current && setMembers([]));
    return () => { current = false; };
  }, [activeId]);

  const select = useCallback((id: number) => {
    setActiveProject(id);
    try { sessionStorage.setItem(STORED, String(id)); } catch {}
    setActiveId(id);
  }, []);

  const load = useCallback(() => {
    setError(null);
    getProjects()
      .then((list) => {
        setProjects(list);
        if (list.length === 0) return;
        let stored: number | null = null;
        try { stored = Number(sessionStorage.getItem(STORED)) || null; } catch {}
        const pick = list.find((p) => p.id === stored) ?? list[0];
        select(pick.id);
      })
      .catch((e: unknown) => setError(e instanceof Error ? e.message : String(e)));
  }, [select]);

  useEffect(load, [load]);

  const created = (p: Project) => {
    setProjects((old) => [...(old ?? []), p]);
    select(p.id);
    setCreating(false);
  };

  const dialog = <CreateProjectDialog open={creating} onOpenChange={setCreating} onCreated={created} />;

  if (error) return <div className="p-6 md:p-8"><ErrorState message={error} onRetry={load} /></div>;
  if (!projects) return <div className="p-6 md:p-8"><LoadingState rows={2} /></div>;
  if (projects.length === 0 || activeId === null) {
    return (
      <div className="p-6 md:p-8">
        <EmptyState title="No projects yet" hint="Create a project for your app to start collecting and analyzing reviews." />
        <div className="mt-4 flex justify-center">
          <Button onClick={() => setCreating(true)}><FolderPlus /> New project</Button>
        </div>
        {dialog}
      </div>
    );
  }

  const active = projects.find((p) => p.id === activeId) ?? projects[0];
  return (
    <ProjectContext.Provider
      value={{
        projects,
        active,
        select,
        openCreate: () => setCreating(true),
        members,
        isOwner: members.some((m) => m.user_id === meId && m.role === 'Owner'),
      }}
    >
      {children}
      {dialog}
    </ProjectContext.Provider>
  );
}

/** Top bar: project picker + "New project". */
export function ProjectBar() {
  const { projects, active, select, openCreate } = useProject();
  return (
    <div className="mb-6 flex flex-wrap items-center gap-3 border-b pb-4 text-sm">
      <label htmlFor="project-picker" className="text-muted-foreground">Project</label>
      <select
        id="project-picker"
        className="h-9 min-w-48 rounded-md border bg-background px-2 font-medium"
        value={active.id}
        onChange={(e) => select(Number(e.target.value))}
      >
        {projects.map((p) => (
          <option key={p.id} value={p.id}>{p.name}</option>
        ))}
      </select>
      <span className="text-muted-foreground">App ID · {active.app_id}</span>
      <Button variant="outline" size="sm" className="ml-auto" onClick={openCreate}>
        <FolderPlus /> New project
      </Button>
    </div>
  );
}

function CreateProjectDialog({
  open,
  onOpenChange,
  onCreated,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreated: (p: Project) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setError('');
    try {
      onCreated(await createProject(String(form.get('name')).trim(), String(form.get('app_id')).trim()));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not create the project.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={(o) => { setError(''); onOpenChange(o); }}>
      <DialogContent className="sm:max-w-md">
        <form onSubmit={submit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>New project</DialogTitle>
            <DialogDescription>You become the project owner and can invite teammates later.</DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <Label htmlFor="project-name">Project name</Label>
            <Input id="project-name" name="name" required maxLength={120} placeholder="My iOS app" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="project-app-id">App Store app ID</Label>
            <Input id="project-app-id" name="app_id" required maxLength={64} inputMode="numeric" placeholder="e.g. 1234567890" />
            <p className="text-xs text-muted-foreground">The number in the app's App Store link (…/id<b>1234567890</b>).</p>
          </div>
          {error && <p className="text-sm text-destructive" role="status">{error}</p>}
          <DialogFooter>
            <Button type="button" variant="ghost" onClick={() => onOpenChange(false)}>Cancel</Button>
            <Button type="submit" disabled={busy}>{busy ? 'Creating…' : 'Create project'}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
