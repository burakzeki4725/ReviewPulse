'use client';
// Task detail. Shows why a task exists — the user reviews behind it — and lets project owners
// edit it (PATCH /api/projects/{id}/tasks/{task_id}) or delete it (DELETE on the same path).
// Assignees come from the project's member list.

import { useState, type FormEvent } from 'react';
import { Calendar, Pencil, Star, Trash2, UserRound } from 'lucide-react';
import { AssigneeSelect, messageOf, TaskTextFields, type TaskText } from '@/components/board/task-fields';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';
import { ErrorState, LoadingState } from '@/components/states';
import { addTaskNote, deleteTask, getAnalyses, getTaskNotes, getTaskReviews, updateTask } from '@/lib/api';
import { useProject } from '@/components/project-bar';
import type { Analysis, Review, Sentiment, Task } from '@/lib/types';
import { useData } from '@/lib/use-data';
import { cn, dayOf } from '@/lib/utils';

const sentimentStyle: Record<Sentiment, string> = {
  Positive: 'bg-green-100 text-green-800 dark:bg-green-950 dark:text-green-200',
  Neutral: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200',
  Negative: 'bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-200',
};

type Props = {
  task: Task | null;
  onOpenChange: (open: boolean) => void;
  onSaved: (task: Task) => void;
  onDeleted: (id: number) => void;
};

export default function TaskDetailDialog({ task, onOpenChange, onSaved, onDeleted }: Props) {
  return (
    <Dialog open={task !== null} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        {/* Keyed so the form resets when a different task opens. */}
        {task && <TaskDetail key={task.id} task={task} onSaved={onSaved} onDeleted={onDeleted} />}
      </DialogContent>
    </Dialog>
  );
}

const textOf = ({ title, description, category, priority }: Task): TaskText => ({ title, description, category, priority });

function TaskDetail({ task, onSaved, onDeleted }: { task: Task } & Pick<Props, 'onSaved' | 'onDeleted'>) {
  const { members, isOwner } = useProject();
  const [assigneeId, setAssigneeId] = useState<string>(task.assignee_id === null ? '' : String(task.assignee_id));
  const [dueDate, setDueDate] = useState(task.due_date ?? '');
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState<TaskText>(() => textOf(task));
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  // Only fields the owner changed are sent, so an untouched AI title keeps following the analysis.
  const textChanges = (Object.keys(text) as (keyof TaskText)[]).filter((key) => editing && text[key] !== task[key]);
  const changed = textChanges.length > 0 || assigneeId !== (task.assignee_id === null ? '' : String(task.assignee_id)) || dueDate !== (task.due_date ?? '');
  // An assignee who left the project still shows, so the field never silently changes.
  const assignable = members.filter((m) => m.active || m.user_id === task.assignee_id);

  async function save() {
    setBusy(true);
    setMessage(null);
    try {
      const updated = await updateTask(task.id, {
        ...Object.fromEntries(textChanges.map((key) => [key, key === 'title' ? text.title.trim() : text[key]])),
        assignee_id: assigneeId === '' ? null : Number(assigneeId),
        due_date: dueDate === '' ? null : dueDate,
      });
      onSaved(updated);
      setText(textOf(updated));
      setEditing(false);
      setMessage({ ok: true, text: 'Saved.' });
    } catch (e) {
      setMessage({ ok: false, text: messageOf(e) });
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setBusy(true);
    setMessage(null);
    try {
      await deleteTask(task.id);
      onDeleted(task.id);
    } catch (e) {
      setMessage({ ok: false, text: messageOf(e) });
      setConfirming(false);
      setBusy(false);
    }
  }

  return (
    <>
      <DialogHeader>
        <div className="flex flex-wrap items-center gap-2 pr-6">
          <Badge variant="outline">{task.category}</Badge>
          <Badge variant="outline">{task.priority}</Badge>
          <Badge variant="secondary">{task.status}</Badge>
        </div>
        <DialogTitle className="break-words text-xl leading-snug">{task.title}</DialogTitle>
        <DialogDescription className="whitespace-pre-line">{task.description || 'No description.'}</DialogDescription>
        {isOwner && !editing && (
          <Button variant="outline" size="sm" className="w-fit" onClick={() => { setText(textOf(task)); setEditing(true); }}>
            <Pencil /> Edit
          </Button>
        )}
      </DialogHeader>

      {editing && <TaskTextFields value={text} onChange={setText} />}

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="assignee" className="flex items-center gap-1">
            <UserRound className="h-4 w-4" /> Assignee
          </Label>
          <AssigneeSelect id="assignee" members={assignable} value={assigneeId} onChange={setAssigneeId} disabled={!isOwner} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="due" className="flex items-center gap-1">
            <Calendar className="h-4 w-4" /> Deadline
          </Label>
          <Input id="due" type="date" value={dueDate} disabled={!isOwner} onChange={(e) => setDueDate(e.target.value)} />
        </div>
      </div>

      <Separator />

      <SourceReviews taskId={task.id} ids={task.review_ids} />
      <TaskNotes taskId={task.id} />

      <DialogFooter className="items-center gap-3 sm:justify-between">
        <p role="status" className={cn('text-xs', message && !message.ok ? 'text-destructive' : 'text-muted-foreground')}>
          {message?.text ?? (isOwner ? '' : 'Only project owners can edit or delete tasks.')}
        </p>
        {confirming ? (
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Confirm delete">
            <span className="text-sm">Delete this task? Its reviews are kept.</span>
            <Button variant="ghost" size="sm" disabled={busy} onClick={() => setConfirming(false)}>Keep</Button>
            <Button variant="destructive" size="sm" disabled={busy} onClick={remove}>{busy ? 'Deleting…' : 'Delete'}</Button>
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-2">
            {isOwner && (
              <Button variant="ghost" className="text-destructive" disabled={busy} onClick={() => setConfirming(true)}>
                <Trash2 /> Delete task
              </Button>
            )}
            <Button disabled={!isOwner || !changed || busy || (editing && !text.title.trim())} onClick={save}>
              {busy ? 'Saving…' : 'Save changes'}
            </Button>
          </div>
        )}
      </DialogFooter>
    </>
  );
}

function SourceReviews({ taskId, ids }: { taskId: number; ids: number[] }) {
  const { data, error, loading, reload } = useData(async () => {
    if (!ids.length) return { reviews: [], analyses: new Map<number, Analysis>() };
    const [reviews, saved] = await Promise.all([getTaskReviews(taskId), getAnalyses()]);
    return { reviews, analyses: new Map(saved.map((analysis) => [analysis.review_id, analysis])) };
  });

  return (
    <section className="space-y-3" aria-label="Source reviews">
      <h3 className="font-semibold">
        Source reviews <span className="text-muted-foreground">({ids.length})</span>
      </h3>
      {ids.length === 0 && <p className="text-sm text-muted-foreground">No reviews are linked to this task.</p>}
      {ids.length > 0 && loading && <LoadingState rows={2} />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && ids.length > 0 && data.reviews.length < ids.length && (
        <p className="text-sm text-muted-foreground">
          {ids.length - data.reviews.length} linked review(s) could not be found in this project.
        </p>
      )}
      {data?.reviews.map((r) => <ReviewItem key={r.id} review={r} analysis={data.analyses.get(r.id)} />)}
    </section>
  );
}

function ReviewItem({ review, analysis }: { review: Review; analysis?: Analysis }) {
  return (
    <article className="space-y-1 rounded-md border p-3">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
        <span className="flex items-center" aria-label={`${review.rating} out of 5 stars`}>
          {Array.from({ length: 5 }, (_, i) => (
            <Star key={i} className={cn('h-3 w-3', i < review.rating ? 'fill-amber-400 text-amber-400' : 'text-muted-foreground/40')} />
          ))}
        </span>
        <span>{dayOf(review.date)}</span>
        <span>v{review.app_version}</span>
        <span>{review.country}</span>
        {analysis && <Badge className={cn('border-transparent text-xs', sentimentStyle[analysis.sentiment])}>{analysis.sentiment}</Badge>}
      </div>
      {review.title && <p className="text-sm font-medium">{review.title}</p>}
      <p className="text-sm">{review.text}</p>
      {analysis && (
        <p className="text-xs text-muted-foreground">
          Possible root cause · <span className="text-foreground">{analysis.root_cause}</span>
        </p>
      )}
    </article>
  );
}

function TaskNotes({ taskId }: { taskId: number }) {
  const { data, error, loading, reload } = useData(() => getTaskNotes(taskId));
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setProblem(null);
    try {
      await addTaskNote(taskId, note);
      setNote('');
      reload();
    } catch (error) {
      setProblem(messageOf(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-2" aria-label="Task notes">
      <h3 className="font-semibold">Task notes</h3>
      {loading && !data && <LoadingState rows={1} />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data?.map((item) => (
        <article key={item.id} className="rounded-md border p-2 text-sm">
          <p className="text-xs text-muted-foreground">{item.author_email ?? 'Former member'} · {dayOf(item.created_at)}</p>
          <p className="break-words whitespace-pre-wrap">{item.text}</p>
        </article>
      ))}
      <form onSubmit={save} className="flex items-end gap-2">
        <div className="flex-1">
          <Label htmlFor="task-note">Add a note</Label>
          <Input id="task-note" value={note} onChange={(event) => setNote(event.target.value)} maxLength={2000} required />
        </div>
        <Button type="submit" size="sm" disabled={!note.trim() || busy}>Post note</Button>
      </form>
      {problem && <ErrorState message={problem} />}
    </section>
  );
}
