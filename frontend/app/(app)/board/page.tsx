'use client';
// ReviewPulse board: analysis controls (Eylül, feature/ai-analysis) + drag-and-drop Kanban (Burak, Step 2).

import { useState } from 'react';
import { LoaderCircle, RotateCw, Sparkles } from 'lucide-react';
import { SummaryCards } from '@/components/summary-cards';
import KanbanBoard from '@/components/board/kanban-board';
import NewTaskDialog from '@/components/board/new-task-dialog';
import { analyzeReviews, getPending, getTasks, retryPending } from '@/lib/api';
import type { AnalysisSummary } from '@/lib/types';
import { refreshAnalysisViews, useData } from '@/lib/use-data';
import Hint from '@/components/hint';
import { Button } from '@/components/ui/button';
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

  const disabled = !!running || loading || !data;

  async function analyze(mode: 'full' | 'retry') {
    setRunning(mode);
    setSummary(null);
    setAnalysisError(null);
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
          <Hint text="Analyzes only the reviews that are still waiting">
            <Button variant="outline" disabled={disabled || !data?.pending} onClick={() => analyze('retry')}>
              {running === 'retry' ? <LoaderCircle className="animate-spin" /> : <RotateCw />}
              {running === 'retry' ? 'Retrying…' : 'Retry Pending Reviews'}
            </Button>
          </Hint>
          <NewTaskDialog
            disabled={disabled}
            onCreated={(task) => setData((old) => old && { ...old, tasks: [...old.tasks, task] })}
          />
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
            <SummaryCards
              items={[
                { label: 'Reviews', value: summary.total_reviews },
                { label: 'Analyzed', value: summary.total_analyses },
                { label: 'Clusters', value: summary.total_clusters },
                { label: 'Tasks saved', value: summary.total_tasks },
              ]}
            />
          </>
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
          disabled={disabled}
          onTasksChange={(update) => setData((old) => old && { ...old, tasks: update(old.tasks) })}
        />
      )}
    </>
  );
}
