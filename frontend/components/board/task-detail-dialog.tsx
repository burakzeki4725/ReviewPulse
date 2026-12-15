'use client';
// Step 3: task detail. Shows why a task exists — the user reviews behind it — plus
// assignee and deadline. Saving those two needs PATCH /api/projects/{id}/tasks/{task_id}
// (Ömer). Until then the fields are editable on screen only and Save stays disabled.

import { useState } from 'react';
import { Calendar, Star, UserRound } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';
import { ErrorState, LoadingState } from '@/components/states';
import { getReviewResults } from '@/lib/api';
import { mockMembers } from '@/lib/mock';
import type { Analysis, Review, Sentiment, Task } from '@/lib/types';
import { useData } from '@/lib/use-data';
import { cn } from '@/lib/utils';

// Flip to true once Ömer's PATCH endpoint exists and updateTask() is added to lib/api.ts.
const CAN_SAVE_DETAILS = false;

const sentimentStyle: Record<Sentiment, string> = {
  Positive: 'bg-green-100 text-green-800 dark:bg-green-950 dark:text-green-200',
  Neutral: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200',
  Negative: 'bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-200',
};

type Props = {
  task: Task | null;
  onOpenChange: (open: boolean) => void;
};

export default function TaskDetailDialog({ task, onOpenChange }: Props) {
  return (
    <Dialog open={task !== null} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        {/* Keyed so the form resets when a different task opens. */}
        {task && <TaskDetail key={task.id} task={task} />}
      </DialogContent>
    </Dialog>
  );
}

function TaskDetail({ task }: { task: Task }) {
  const [assigneeId, setAssigneeId] = useState<string>(task.assignee_id === null ? '' : String(task.assignee_id));
  const [dueDate, setDueDate] = useState(task.due_date ?? '');
  const changed = assigneeId !== (task.assignee_id === null ? '' : String(task.assignee_id)) || dueDate !== (task.due_date ?? '');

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
      </DialogHeader>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="assignee" className="flex items-center gap-1">
            <UserRound className="h-4 w-4" /> Assignee
          </Label>
          <select
            id="assignee"
            className="h-9 w-full rounded-md border bg-background px-3 text-sm"
            value={assigneeId}
            onChange={(e) => setAssigneeId(e.target.value)}
          >
            <option value="">Unassigned</option>
            {mockMembers.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
        </div>
        <div className="space-y-2">
          <Label htmlFor="due" className="flex items-center gap-1">
            <Calendar className="h-4 w-4" /> Deadline
          </Label>
          <Input id="due" type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
        </div>
      </div>

      <Separator />

      <SourceReviews ids={task.review_ids} />

      <DialogFooter className="items-center gap-3 sm:justify-between">
        <p className="text-xs text-muted-foreground">
          {CAN_SAVE_DETAILS ? '' : 'Saving assignee and deadline needs the backend update endpoint (coming soon).'}
        </p>
        <Button disabled={!CAN_SAVE_DETAILS || !changed}>Save changes</Button>
      </DialogFooter>
    </>
  );
}

function SourceReviews({ ids }: { ids: number[] }) {
  const { data, error, loading, reload } = useData(async () => {
    // getReviewResults drops saved analyses for reviews still pending a retry, so nothing stale shows.
    const { reviews, analyses } = await getReviewResults();
    const wanted = new Set(ids);
    return { reviews: reviews.filter((r) => wanted.has(r.id)), analyses };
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
        <span>{review.date}</span>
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
