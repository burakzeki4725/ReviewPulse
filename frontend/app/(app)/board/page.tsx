'use client';

import { getTasks } from '@/lib/api';
import { useData } from '@/lib/use-data';
import KanbanBoard from '@/components/board/kanban-board';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';

export default function BoardPage() {
  const { data: tasks, setData: setTasks, error, loading, reload } = useData(() => getTasks());

  return (
    <>
      <PageHeader title="Board" description="Tasks generated from user reviews. Drag a card to change its status." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {tasks && tasks.length === 0 && <EmptyState title="No tasks yet" hint="Run an analysis to generate tasks." />}
      {tasks && tasks.length > 0 && (
        <KanbanBoard tasks={tasks} onTasksChange={(update) => setTasks((old) => (old ? update(old) : old))} />
      )}
    </>
  );
}
