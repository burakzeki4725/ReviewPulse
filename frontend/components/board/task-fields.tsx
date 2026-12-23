'use client';
// Form fields shared by the "Add task" dialog and the edit mode of the task detail.

import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { CATEGORIES, PRIORITIES, type Member, type Task } from '@/lib/types';

export type TaskText = Pick<Task, 'title' | 'description' | 'category' | 'priority'>;

const selectClass = 'h-9 w-full rounded-md border bg-background px-3 text-sm disabled:opacity-50';

export function TaskTextFields({ value, onChange }: { value: TaskText; onChange: (value: TaskText) => void }) {
  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor="task-title">Title</Label>
        <Input
          id="task-title"
          required
          maxLength={200}
          value={value.title}
          onChange={(e) => onChange({ ...value, title: e.target.value })}
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor="task-description">Description</Label>
        <textarea
          id="task-description"
          rows={4}
          className="w-full rounded-md border bg-background px-3 py-2 text-sm"
          value={value.description}
          onChange={(e) => onChange({ ...value, description: e.target.value })}
        />
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="task-category">Category</Label>
          <select
            id="task-category"
            className={selectClass}
            value={value.category}
            onChange={(e) => onChange({ ...value, category: e.target.value as Task['category'] })}
          >
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div className="space-y-2">
          <Label htmlFor="task-priority">Priority</Label>
          <select
            id="task-priority"
            className={selectClass}
            value={value.priority}
            onChange={(e) => onChange({ ...value, priority: e.target.value as Task['priority'] })}
          >
            {PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
        </div>
      </div>
    </div>
  );
}

/** `value` is a user id as a string, or '' for unassigned. */
export function AssigneeSelect({
  id,
  members,
  value,
  onChange,
  disabled = false,
}: {
  id: string;
  members: Member[];
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
}) {
  return (
    <select id={id} className={selectClass} value={value} disabled={disabled} onChange={(e) => onChange(e.target.value)}>
      <option value="">Unassigned</option>
      {members.map((m) => (
        <option key={m.user_id} value={m.user_id}>
          {m.email}
          {m.active ? '' : ' (inactive)'}
        </option>
      ))}
    </select>
  );
}

/** Messages shown inside a dialog do not need the "API error 409:" prefix. */
export const messageOf = (e: unknown) =>
  e instanceof Error ? e.message.replace(/^API error \d+: /, '') : String(e);
