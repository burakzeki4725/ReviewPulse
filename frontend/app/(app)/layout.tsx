'use client';
// Shared ReviewPulse navigation and content area for the three project views.

import React, { useEffect, useState } from 'react';
import { usePathname } from 'next/navigation';
import { BarChart3, KanbanSquare, LogOut, MessageSquareText, ShieldCheck } from 'lucide-react';
import { Sidebar, SidebarBody, SidebarLink } from '@/components/ui/sidebar';
import SessionGate from '@/components/session-gate';
import { ProjectBar, ProjectProvider, useProject } from '@/components/project-bar';
import { getJobs, getMe, signOut } from '@/lib/api';
import Logo from '@/components/logo';
import type { Job } from '@/lib/types';
import { refreshAnalysisViews } from '@/lib/use-data';

const iconClass = 'h-5 w-5 shrink-0 text-neutral-700 dark:text-neutral-200';

const links = [
  { label: 'Board', href: '/board', icon: <KanbanSquare className={iconClass} /> },
  { label: 'Reviews', href: '/reviews', icon: <MessageSquareText className={iconClass} /> },
  { label: 'Analytics', href: '/analytics', icon: <BarChart3 className={iconClass} /> },
];

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();

  return (
    <SessionGate>
      <div className="flex h-screen w-full flex-col overflow-hidden bg-background md:flex-row">
        <Sidebar open={open} setOpen={setOpen}>
          <SidebarBody className="justify-between gap-10">
            <div className="flex flex-1 flex-col overflow-x-hidden overflow-y-auto">
              <Logo showText={open} />
              <nav className="mt-8 flex flex-col gap-1">
                {links.map((link) => (
                  <SidebarLink key={link.href} link={link} active={pathname.startsWith(link.href)} />
                ))}
                <AdminLink active={pathname.startsWith('/admin')} />
              </nav>
            </div>
            <button type="button" onClick={signOut} aria-label="Sign out" title="Sign out" className="flex items-center gap-2 p-2 text-sm">
              <LogOut className={iconClass} />
              {open && 'Sign out'}
            </button>
          </SidebarBody>
        </Sidebar>
        <main className="flex-1 overflow-auto">
          {pathname.startsWith('/admin') ? (
            // Administration covers every project, so it needs no project selection.
            <div className="p-6 md:p-8">{children}</div>
          ) : (
            <ProjectProvider>
              <ProjectContent>{children}</ProjectContent>
            </ProjectProvider>
          )}
        </main>
      </div>
    </SessionGate>
  );
}

/** Only administrators see the link; the backend also refuses everyone else. */
function AdminLink({ active }: { active: boolean }) {
  const [admin, setAdmin] = useState(false);
  useEffect(() => {
    getMe().then((me) => setAdmin(Boolean(me.is_admin))).catch(() => setAdmin(false));
  }, []);
  if (!admin) return null;
  return <SidebarLink link={{ label: 'Administration', href: '/admin', icon: <ShieldCheck className={iconClass} /> }} active={active} />;
}

// Keyed by project: switching projects remounts the page, so its data reloads for the new
// project and any response still in flight for the old one is discarded.
function ProjectContent({ children }: { children: React.ReactNode }) {
  const { active } = useProject();
  return (
    <div key={active.id} className="p-6 md:p-8">
      <ProjectBar />
      <ProjectJobs projectId={active.id} />
      {children}
    </div>
  );
}

function ProjectJobs({ projectId }: { projectId: number }) {
  const [hourly, setHourly] = useState<Job | null>(null);
  useEffect(() => {
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    let lastCompleted: string | null | undefined;

    async function poll() {
      try {
        const jobs = await getJobs(projectId);
        if (stopped) return;
        setHourly(jobs.find((job) => job.kind === 'hourly') ?? null);
        const completed = jobs.find((job) => job.finished_at)?.id ?? null;
        if (lastCompleted !== undefined && completed !== lastCompleted) refreshAnalysisViews();
        lastCompleted = completed;
      } catch {
        // The Board and Reviews show errors for actions and remain usable between polls.
      } finally {
        if (!stopped) timer = setTimeout(poll, 5000);
      }
    }

    void poll();
    return () => { stopped = true; clearTimeout(timer); };
  }, [projectId]);

  if (!hourly) return null;
  const when = new Date(hourly.finished_at ?? hourly.created_at).toLocaleString();
  return <p className="mb-3 text-xs text-muted-foreground">
    Hourly import · {hourly.status} · {when}
    {(hourly.feed_error || hourly.error) && ` · ${hourly.feed_error ?? hourly.error}`}
  </p>;
}
