'use client';
// "Add task": creates a card by hand with POST /api/projects/{id}/tasks. Any project member may do this.
// The new card starts in To Do and has no linked reviews.

import { useState, type FormEvent } from 'react';
import { Plus } from 'lucide-react';
import { toast } from 'sonner';
import { AssigneeSelect, messageOf, TaskTextFields, type TaskText } from '@/components/board/task-fields';
import Hint from '@/components/hint';
import { useProject } from '@/components/project-bar';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { createTask } from '@/lib/api';
import type { Task } from '@/lib/types';

export default function NewTaskDialog({ disabled, onCreated }: { disabled: boolean; onCreated: (task: Task) => void }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Hint text="Creates a card by hand">
        <Button variant="outline" disabled={disabled} onClick={() => setOpen(true)}>
          <Plus /> Add task
        </Button>
      </Hint>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg">
          {/* Unmounts on close, so the form is always empty when it opens. */}
          <NewTaskForm
            onCancel={() => setOpen(false)}
            onCreated={(task) => {
              setOpen(false);
              toast.success('Task added');
              onCreated(task);
            }}
          />
        </DialogContent>
      </Dialog>
    </>
  );
}

function NewTaskForm({ onCancel, onCreated }: { onCancel: () => void; onCreated: (task: Task) => void }) {
  const { members } = useProject();
  const [text, setText] = useState<TaskText>({ title: '', description: '', category: 'Other', priority: 'Moderate' });
  const [assigneeId, setAssigneeId] = useState('');
  const [dueDate, setDueDate] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      onCreated(
        await createTask({
          ...text,
          title: text.title.trim(),
          assignee_id: assigneeId === '' ? null : Number(assigneeId),
          due_date: dueDate || null,
        }),
      );
    } catch (reason) {
      setError(messageOf(reason));
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <DialogHeader>
        <DialogTitle>Add task</DialogTitle>
        <DialogDescription>The card starts in To Do and is not linked to any review.</DialogDescription>
      </DialogHeader>
      <TaskTextFields value={text} onChange={setText} />
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="new-assignee">Assignee</Label>
          <AssigneeSelect id="new-assignee" members={members.filter((m) => m.active)} value={assigneeId} onChange={setAssigneeId} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="new-due">Deadline</Label>
          <Input id="new-due" type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
        </div>
      </div>
      {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
      <DialogFooter>
        <Button type="button" variant="ghost" onClick={onCancel}>Cancel</Button>
        <Button type="submit" disabled={busy || !text.title.trim()}>{busy ? 'Adding…' : 'Add task'}</Button>
      </DialogFooter>
    </form>
  );
}
