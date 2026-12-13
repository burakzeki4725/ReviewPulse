'use client';
// Step 1: the starter board, moved into the app shell. Buttons move cards for now;
// Step 2 replaces this with DothTrack's drag-and-drop Kanban.

import { useState } from 'react';
import { getTasks, moveTask } from '@/lib/api';
import { STATUSES, type Status } from '@/lib/types';
import { useData } from '@/lib/use-data';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';

export default function BoardPage() {
  const { data: tasks, setData: setTasks, error, loading, reload } = useData(() => getTasks());
  const [busy, setBusy] = useState(false);
  const [moveError, setMoveError] = useState<string | null>(null);

  async function move(id: number, status: Status) {
    setBusy(true);
    setMoveError(null);
    try {
      const updated = await moveTask(id, status);
      setTasks((old) => old?.map((t) => (t.id === id ? updated : t)) ?? old);
    } catch (e) {
      setMoveError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title="Board" description="Tasks generated from user reviews" />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {moveError && <ErrorState message={moveError} />}
      {tasks && tasks.length === 0 && <EmptyState title="No tasks yet" hint="Run an analysis to generate tasks." />}
      {tasks && tasks.length > 0 && (
        <div className="grid gap-4 md:grid-cols-3">
          {STATUSES.map((s) => (
            <section key={s} className="rounded-xl bg-muted p-4">
              <h2 className="mb-4 font-semibold">
                {s} <span className="text-muted-foreground">({tasks.filter((t) => t.status === s).length})</span>
              </h2>
              <div className="space-y-3">
                {tasks
                  .filter((t) => t.status === s)
                  .map((t) => (
                    <Card key={t.id}>
                      <CardContent className="space-y-2 pt-4">
                        <h3 className="font-semibold">{t.title}</h3>
                        <p className="text-sm text-muted-foreground">
                          {t.category} · {t.priority} · {t.review_ids.length} linked reviews
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {STATUSES.filter((x) => x !== s).map((x) => (
                            <Button key={x} size="sm" variant="outline" disabled={busy} onClick={() => move(t.id, x)}>
                              {x}
                            </Button>
                          ))}
                        </div>
                      </CardContent>
                    </Card>
                  ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </>
  );
}
