'use client';
// ReviewPulse board with analysis controls and persistent status buttons.

import { useState } from 'react';
import { LoaderCircle, RotateCw, Sparkles } from 'lucide-react';
import { SummaryCards } from '@/components/summary-cards';
import { analyzeReviews, getPending, getTasks, moveTask, retryPending } from '@/lib/api';
import { STATUSES, type AnalysisSummary, type Status } from '@/lib/types';
import { refreshAnalysisViews, useData } from '@/lib/use-data';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';

async function loadBoard() {
  const [tasks, queue] = await Promise.all([getTasks(), getPending()]);
  return { tasks, pending: queue.pending_review_ids.length };
}

export default function BoardPage() {
  const { data, setData, error, loading, reload } = useData(loadBoard);
  const tasks = data?.tasks;
  const [running, setRunning] = useState<'full' | 'retry' | null>(null);
  const [summary, setSummary] = useState<AnalysisSummary | null>(null);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [idle, setIdle] = useState(false);
  const [busy, setBusy] = useState(false);
  const [moveError, setMoveError] = useState<string | null>(null);

  const disabled = busy || !!running || loading || !data;

  async function analyze(mode: 'full' | 'retry') {
    setRunning(mode);
    setSummary(null);
    setAnalysisError(null);
    setMoveError(null);
    setIdle(false);
    try {
      const result = mode === 'retry' ? await retryPending() : await analyzeReviews();
      if (result.status === 'success') setSummary(result);
      else setIdle(true);
    } catch (e) {
      setAnalysisError(e instanceof Error ? e.message : String(e));
    } finally {
      // Partial failures can also change pending IDs and saved analyses.
      refreshAnalysisViews();
      setRunning(null);
    }
  }

  async function move(id: number, status: Status) {
    setBusy(true);
    setMoveError(null);
    try {
      const updated = await moveTask(id, status);
      setData((old) => old && {
        ...old, tasks: old.tasks.map((t) => (t.id === id ? updated : t)),
      });
    } catch (e) {
      setMoveError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title="Board" description="Tasks generated from user reviews" />
      <section aria-label="Review analysis" className="mb-6 space-y-4">
        <div className="flex flex-wrap items-center gap-3">
          <Button disabled={disabled} onClick={() => analyze('full')}>
            {running === 'full' ? <LoaderCircle className="animate-spin" /> : <Sparkles />}
            {running === 'full' ? 'Analyzing…' : 'Analyze Reviews'}
          </Button>
          <Button variant="outline" disabled={disabled || !data?.pending} onClick={() => analyze('retry')}>
            {running === 'retry' ? <LoaderCircle className="animate-spin" /> : <RotateCw />}
            {running === 'retry' ? 'Retrying…' : 'Retry Pending Reviews'}
          </Button>
          {data && <span className="text-sm font-medium">Pending analysis · {data.pending}</span>}
        </div>
        {running && <p role="status" className="text-sm">Processing reviews. The board will refresh automatically.</p>}
        {analysisError && <ErrorState message={analysisError} />}
        {idle && <p role="status" className="text-sm">No pending reviews to retry.</p>}
        {!!data?.pending && !running && (
          <p className="text-sm">Retry only pending reviews to keep completed results. Analyze Reviews processes all reviews again.</p>
        )}
        {summary && (
          <>
            <p role="status" className="text-sm font-medium text-emerald-700">Analysis complete</p>
            <SummaryCards items={[
              { label: 'Reviews', value: summary.total_reviews },
              { label: 'Analyzed', value: summary.total_analyses },
              { label: 'Clusters', value: summary.total_clusters },
              { label: 'Tasks saved', value: summary.total_tasks },
            ]} />
          </>
        )}
      </section>
      {loading && !data && <LoadingState />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {moveError && <ErrorState message={moveError} />}
      {tasks && tasks.length === 0 && !running && (
        <EmptyState title="No tasks yet" hint={summary || data.pending
          ? 'Tasks require a complete analysis and at least three related reviews with actionable evidence.'
          : 'Run an analysis to generate tasks.'} />
      )}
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
                        <h3 className="font-semibold break-words">{t.title}</h3>
                        <p className="text-sm text-muted-foreground">
                          {t.category} · {t.priority} · {t.review_ids.length} linked reviews
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {STATUSES.filter((x) => x !== s).map((x) => (
                            <Button key={x} size="sm" variant="outline" disabled={disabled} onClick={() => move(t.id, x)}>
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
