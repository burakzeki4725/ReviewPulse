'use client';
// Manual category correction for one analyzed review (owner-only).
// PATCH /api/projects/{id}/reviews/{review_id}/analysis/category. The correction is kept across
// re-analysis (user_edited=true) and does not call Gemini.

import { useState } from 'react';
import { Pencil } from 'lucide-react';
import { ApiError, correctCategory } from '@/lib/api';
import { CATEGORIES, type Analysis, type Category } from '@/lib/types';
import { refreshAnalysisViews } from '@/lib/use-data';
import { Button } from '@/components/ui/button';
import { useProject } from '@/components/project-bar';

type Props = {
  reviewId: number;
  analysis: Analysis;
  onSaved: (updated: Analysis) => void;
};

export default function CategoryEditor({ reviewId, analysis, onSaved }: Props) {
  const { isOwner } = useProject();
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState<Category>(analysis.category);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [conflict, setConflict] = useState(false);

  function cancel() {
    setEditing(false);
    setValue(analysis.category);
    setError(null);
    setConflict(false);
  }

  async function save() {
    setBusy(true);
    setError(null);
    setConflict(false);
    try {
      const updated = await correctCategory(reviewId, value);
      onSaved(updated);
      setEditing(false);
      // Board cards and analytics depend on categories: reload every open view.
      refreshAnalysisViews();
    } catch (e) {
      if (e instanceof ApiError && e.status === 403) setError('Only project owners can change categories.');
      else if (e instanceof ApiError && e.status === 409) {
        setError('The project is busy or this review changed. Try again in a moment.');
        setConflict(true);
      } else setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  if (!isOwner) return null;

  if (!editing) {
    return (
      <Button
        variant="ghost"
        size="sm"
        className="h-7 px-2 text-xs"
        onClick={() => setEditing(true)}
        aria-label={`Edit category of review ${reviewId}`}
      >
        <Pencil className="h-3 w-3" /> Edit
      </Button>
    );
  }

  return (
    <div className="mt-2 space-y-2 rounded-md border bg-muted/30 p-2">
      <div className="flex flex-wrap items-center gap-2">
        <select
          aria-label={`New label for review ${reviewId}`}
          className="h-8 rounded-md border bg-background px-2 text-sm"
          value={value}
          onChange={(e) => setValue(e.target.value as Category)}
        >
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <Button size="sm" className="h-8" disabled={busy || value === analysis.category} onClick={save}>
          {busy ? 'Saving…' : 'Save'}
        </Button>
        <Button size="sm" variant="ghost" className="h-8" onClick={cancel}>
          Cancel
        </Button>
      </div>
      {error && (
        <p className="text-xs text-destructive">
          {error}{' '}
          {conflict && (
            <button type="button" className="underline underline-offset-2" onClick={refreshAnalysisViews}>
              Reload
            </button>
          )}
        </p>
      )}
    </div>
  );
}
