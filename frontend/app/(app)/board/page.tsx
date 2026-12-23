'use client';
// ReviewPulse board: analysis controls (Eylül, feature/ai-analysis) + drag-and-drop Kanban (Burak, Step 2).

import { useState } from 'react';
import { LoaderCircle, RotateCw, Sparkles } from 'lucide-react';
import KanbanBoard from '@/components/board/kanban-board';
import NewTaskDialog from '@/components/board/new-task-dialog';
import { getActiveProject, getPending, getTasks, queueAnalysis, waitForJob } from '@/lib/api';
import { useProject } from '@/components/project-bar';
import type { Job } from '@/lib/types';
import { refreshAnalysisViews, useData } from '@/lib/use-data';
import Hint from '@/components/hint';
import { Button } from '@/components/ui/button';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';

async function loadBoard() {
  const [tasks, queue] = await Promise.all([getTasks(), getPending()]);
  return { tasks, pending: queue.pending_review_ids.length };
}

export default function BoardPage() {
  const { isOwner } = useProject();
  const { data, setData, error, loading, reload } = useData(loadBoard);
  const tasks = data?.tasks;
  const [running, setRunning] = useState<'full' | 'retry' | null>(null);
  const [summary, setSummary] = useState<Job | null>(null);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const disabled = !isOwner || !!running || loading || !data;

  async function analyze(mode: 'full' | 'retry') {
    setRunning(mode);
    setSummary(null);
    setAnalysisError(null);
    const projectId = getActiveProject();
    try {
      const { job_id } = await queueAnalysis(mode === 'retry' ? 'incremental' : 'full', projectId);
      const result = await waitForJob(job_id, projectId);
      if (result.status === 'success') setSummary(result);
      else setAnalysisError(result.error ?? 'The job failed. Retry from the Board.');
    } catch (e) {
      setAnalysisError(e instanceof Error ? e.message : String(e));
    } finally {
      // Partial failures can also change pending IDs and saved analyses.
      if (getActiveProject() === projectId) refreshAnalysisViews();
      setRunning(null);
    }
  }

  return (
    <>
      <PageHeader title="Board" description="Tasks generated from user reviews. Drag a card to change its status." />
      <section aria-label="Review analysis" className="mb-6 space-y-4">
        <div className="flex flex-wrap items-center gap-3">
          <Hint text="Sends every review to Gemini and creates or updates tasks">
            <Button disabled={disabled} onClick={() => analyze('full')}>
              {running === 'full' ? <LoaderCircle className="animate-spin" /> : <Sparkles />}
              {running === 'full' ? 'Analyzing…' : 'Analyze Reviews'}
            </Button>
          </Hint>
          <Hint text="Analyzes new, updated and pending reviews">
            <Button variant="outline" disabled={disabled || !data?.pending} onClick={() => analyze('retry')}>
              {running === 'retry' ? <LoaderCircle className="animate-spin" /> : <RotateCw />}
              {running === 'retry' ? 'Retrying…' : 'Retry Pending Reviews'}
            </Button>
          </Hint>
          <NewTaskDialog
            disabled={!!running || loading || !data}
            onCreated={(task) => setData((old) => old && { ...old, tasks: [...old.tasks, task] })}
          />
          {data && <span className="text-sm font-medium">Pending analysis · {data.pending}</span>}
        </div>
        {running && <p role="status" className="text-sm">Processing reviews. The board will refresh automatically.</p>}
        {analysisError && <ErrorState message={analysisError} />}
        {!!data?.pending && !running && (
          <p className="text-sm">Retry pending reviews incrementally to reuse completed results. Analyze Reviews processes all reviews again.</p>
        )}
        {summary && (
          <p role="status" className="text-sm font-medium text-emerald-700">
            Analysis complete · {summary.processed} reviews processed
          </p>
        )}
      </section>
      {loading && !data && <LoadingState />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {tasks && tasks.length === 0 && !running && (
        <EmptyState
          title="No tasks yet"
          hint={
            summary || data.pending
              ? 'Tasks require a complete analysis and at least three related reviews with actionable evidence. You can also add a task yourself.'
              : 'Run an analysis to generate tasks, or add one yourself.'
          }
        />
      )}
      {tasks && tasks.length > 0 && (
        <KanbanBoard
          tasks={tasks}
          disabled={loading || !data}
          onTasksChange={(update) => setData((old) => old && { ...old, tasks: update(old.tasks) })}
        />
      )}
    </>
  );
}
