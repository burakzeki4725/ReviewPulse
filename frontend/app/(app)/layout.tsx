'use client';
// Shared ReviewPulse navigation and content area for the three project views.

import React, { useState } from 'react';
import { usePathname } from 'next/navigation';
import { BarChart3, KanbanSquare, LogOut, MessageSquareText } from 'lucide-react';
import { Sidebar, SidebarBody, SidebarLink } from '@/components/ui/sidebar';
import SessionGate from '@/components/session-gate';
import { ProjectBar, ProjectProvider, useProject } from '@/components/project-bar';
import { signOut } from '@/lib/api';
import Logo from '@/components/logo';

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
              </nav>
            </div>
            <button type="button" onClick={signOut} aria-label="Sign out" title="Sign out" className="flex items-center gap-2 p-2 text-sm">
              <LogOut className={iconClass} />
              {open && 'Sign out'}
            </button>
          </SidebarBody>
        </Sidebar>
        <main className="flex-1 overflow-auto">
          <ProjectProvider>
            <ProjectContent>{children}</ProjectContent>
          </ProjectProvider>
        </main>
      </div>
    </SessionGate>
  );
}

// Keyed by project: switching projects remounts the page, so its data reloads for the new
// project and any response still in flight for the old one is discarded.
function ProjectContent({ children }: { children: React.ReactNode }) {
  const { active } = useProject();
  return (
    <div key={active.id} className="p-6 md:p-8">
      <ProjectBar />
      {children}
    </div>
  );
}
