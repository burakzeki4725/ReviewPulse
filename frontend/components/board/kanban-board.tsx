'use client';
// Drag-and-drop Kanban board. Adapted from DothTrack's components/task-dashboard.tsx
// (TaskColumn / TaskCard): Supabase calls replaced with lib/api.ts, fields mapped to ReviewPulse's Task.

import { useMemo, useState } from 'react';
import { DragDropContext, Draggable, Droppable, type DropResult } from '@hello-pangea/dnd';
import { Calendar, MessageSquareText } from 'lucide-react';
import { toast } from 'sonner';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { moveTask } from '@/lib/api';
import TaskDetailDialog from '@/components/board/task-detail-dialog';
import { CATEGORIES, PRIORITIES, STATUSES, type Category, type Priority, type Status, type Task } from '@/lib/types';

const statusStyle: Record<Status, string> = {
  'To Do': 'bg-muted/60',
  'In Progress': 'bg-blue-50 dark:bg-blue-950/30',
  Resolved: 'bg-green-50 dark:bg-green-950/30',
};

const priorityStyle: Record<Priority, string> = {
  Critical: 'bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-200',
  Moderate: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-200',
  Low: 'bg-green-100 text-green-800 dark:bg-green-950 dark:text-green-200',
};

const priorityRank: Record<Priority, number> = { Critical: 0, Moderate: 1, Low: 2 };

type Props = {
  tasks: Task[];
  onTasksChange: (updater: (old: Task[]) => Task[]) => void;
  onOpenTask?: (task: Task) => void;
  /** Locks dragging, e.g. while an analysis run is rewriting tasks. */
  disabled?: boolean;
};

export default function KanbanBoard({ tasks, onTasksChange, onOpenTask, disabled = false }: Props) {
  const [category, setCategory] = useState<Category | 'All'>('All');
  const [priority, setPriority] = useState<Priority | 'All'>('All');
  // Step 3: the board opens the task detail itself unless the page passes its own handler.
  const [openId, setOpenId] = useState<number | null>(null);
  const openTask = onOpenTask ?? ((t: Task) => setOpenId(t.id));
  const selected = tasks.find((t) => t.id === openId) ?? null;

  const visible = useMemo(
    () =>
      tasks
        .filter((t) => category === 'All' || t.category === category)
        .filter((t) => priority === 'All' || t.priority === priority)
        .sort((a, b) => priorityRank[a.priority] - priorityRank[b.priority] || a.id - b.id),
    [tasks, category, priority],
  );

  async function handleDragEnd({ destination, source, draggableId }: DropResult) {
    // Dropped outside a column, or back into the same column: nothing to save.
    // (The backend stores status only, not order inside a column.)
    if (!destination || destination.droppableId === source.droppableId) return;

    const id = Number(draggableId);
    const from = source.droppableId as Status;
    const to = destination.droppableId as Status;

    // Move the card on screen first so the board feels instant...
    onTasksChange((old) => old.map((t) => (t.id === id ? { ...t, status: to } : t)));
    try {
      await moveTask(id, to);
    } catch (e) {
      // ...and put it back if the backend refused.
      onTasksChange((old) => old.map((t) => (t.id === id ? { ...t, status: from } : t)));
      toast.error('Could not move the task', { description: e instanceof Error ? e.message : String(e) });
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <FilterSelect label="Category" value={category} options={CATEGORIES} onChange={setCategory} />
        <FilterSelect label="Priority" value={priority} options={PRIORITIES} onChange={setPriority} />
        {(category !== 'All' || priority !== 'All') && (
          <button
            className="text-muted-foreground underline underline-offset-4"
            onClick={() => {
              setCategory('All');
              setPriority('All');
            }}
          >
            Clear filters
          </button>
        )}
      </div>

      <DragDropContext onDragEnd={handleDragEnd}>
        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          {STATUSES.map((status) => (
            <TaskColumn
              key={status}
              status={status}
              tasks={visible.filter((t) => t.status === status)}
              onOpenTask={openTask}
              disabled={disabled}
            />
          ))}
        </div>
      </DragDropContext>

      <TaskDetailDialog
        task={selected}
        onOpenChange={(open) => !open && setOpenId(null)}
        onSaved={(saved) => onTasksChange((old) => old.map((t) => (t.id === saved.id ? saved : t)))}
        onDeleted={(id) => {
          setOpenId(null);
          onTasksChange((old) => old.filter((t) => t.id !== id));
          toast.success('Task deleted');
        }}
      />
    </div>
  );
}

function TaskColumn({
  status,
  tasks,
  onOpenTask,
  disabled,
}: {
  status: Status;
  tasks: Task[];
  onOpenTask?: (t: Task) => void;
  disabled: boolean;
}) {
  return (
    <section className="space-y-3">
      <div className="flex items-center gap-2">
        <h2 className="text-lg font-semibold">{status}</h2>
        <Badge variant="outline" className="rounded-full">
          {tasks.length}
        </Badge>
      </div>
      <Droppable droppableId={status}>
        {(provided, snapshot) => (
          <div
            ref={provided.innerRef}
            {...provided.droppableProps}
            className={cn(
              'min-h-[420px] rounded-lg border-2 border-dashed p-3 transition-colors',
              snapshot.isDraggingOver ? 'border-primary bg-primary/5' : 'border-transparent',
              statusStyle[status],
            )}
          >
            <div className="space-y-3">
              {tasks.map((task, index) => (
                <TaskCard key={task.id} task={task} index={index} onOpen={onOpenTask} disabled={disabled} />
              ))}
            </div>
            {provided.placeholder}
            {tasks.length === 0 && !snapshot.isDraggingOver && (
              <p className="py-8 text-center text-sm text-muted-foreground">Drop tasks here</p>
            )}
          </div>
        )}
      </Droppable>
    </section>
  );
}

function TaskCard({
  task,
  index,
  onOpen,
  disabled,
}: {
  task: Task;
  index: number;
  onOpen?: (t: Task) => void;
  disabled: boolean;
}) {
  const overdue = task.due_date !== null && task.status !== 'Resolved' && new Date(task.due_date) < new Date(new Date().toDateString());

  return (
    <Draggable draggableId={String(task.id)} index={index} isDragDisabled={disabled}>
      {(provided, snapshot) => (
        <Card
          ref={provided.innerRef}
          {...provided.draggableProps}
          {...provided.dragHandleProps}
          onClick={() => onOpen?.(task)}
          onKeyDown={(e) => {
            // Space is the drag key; Enter opens the detail.
            if (e.key === 'Enter') onOpen?.(task);
          }}
          className={cn(
            'gap-2 py-4 transition-shadow',
            disabled ? 'cursor-not-allowed opacity-70' : 'cursor-grab active:cursor-grabbing',
            snapshot.isDragging ? 'rotate-1 shadow-lg ring-2 ring-primary/50' : 'hover:shadow-md',
            task.priority === 'Critical' && 'border-l-4 border-l-red-500',
          )}
          style={provided.draggableProps.style}
        >
          <CardHeader className="px-4">
            <div className="flex items-start justify-between gap-2">
              <h3 className="line-clamp-2 break-words text-sm font-semibold leading-tight">{task.title}</h3>
              <Badge className={cn('shrink-0 border-transparent text-xs', priorityStyle[task.priority])}>{task.priority}</Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-2 px-4">
            {task.description && <p className="line-clamp-2 text-xs text-muted-foreground">{task.description}</p>}
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
              <Badge variant="outline" className="text-xs font-normal">
                {task.category}
              </Badge>
              <span className="flex items-center gap-1" title="Linked reviews">
                <MessageSquareText className="h-3 w-3" />
                {task.review_ids.length}
              </span>
              {task.due_date && (
                <span className={cn('flex items-center gap-1', overdue && 'font-medium text-red-600')}>
                  <Calendar className="h-3 w-3" />
                  {task.due_date}
                  {overdue && ' (overdue)'}
                </span>
              )}
            </div>
          </CardContent>
        </Card>
      )}
    </Draggable>
  );
}

function FilterSelect<T extends string>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T | 'All';
  options: readonly T[];
  onChange: (v: T | 'All') => void;
}) {
  return (
    <label className="flex items-center gap-2">
      <span className="text-muted-foreground">{label}</span>
      <select
        className="h-8 rounded-md border bg-background px-2"
        value={value}
        onChange={(e) => onChange(e.target.value as T | 'All')}
      >
        <option value="All">All</option>
        {options.map((o) => (
          <option key={o} value={o}>
            {o}
          </option>
        ))}
      </select>
    </label>
  );
}
