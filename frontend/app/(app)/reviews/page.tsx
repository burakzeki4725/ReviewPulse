'use client';
// Reviews: saved analysis joined by review ID (Eylül, feature/ai-analysis) as a filterable,
// paginated table with an upload form (Burak, Step 5).
// Filtering and paging run in the browser for now; when Ömer's list endpoint takes
// page/filter parameters, move them into getReviews() and keep this UI.

import { useMemo, useState } from 'react';
import { ChevronLeft, ChevronRight, Search, Star } from 'lucide-react';
import { getReviewResults, getTasks } from '@/lib/api';
import { CATEGORIES, SENTIMENTS, type Analysis, type Review } from '@/lib/types';
import { useData } from '@/lib/use-data';
import { cn, dayOf, foldCase } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';
import UploadReviews from '@/components/reviews/upload-reviews';
import CategoryEditor from '@/components/reviews/category-editor';

const PAGE_SIZE = 50;

type Filters = { rating: string; category: string; sentiment: string; from: string; to: string; version: string; q: string };
const NO_FILTERS: Filters = { rating: '', category: '', sentiment: '', from: '', to: '', version: '', q: '' };

async function loadReviews() {
  const [results, tasks] = await Promise.all([getReviewResults(), getTasks()]);
  const taskOf = new Map<number, string>();
  for (const t of tasks) for (const id of t.review_ids) if (!taskOf.has(id)) taskOf.set(id, t.title);
  return { ...results, taskOf };
}

export default function ReviewsPage() {
  const { data, setData, error, loading, reload } = useData(loadReviews);

  // Show a saved correction at once; refreshAnalysisViews() then reloads everything from the server.
  const saveAnalysis = (updated: Analysis) =>
    setData((old) => old && { ...old, analyses: new Map(old.analyses).set(updated.review_id, updated) });
  const [filters, setFilters] = useState<Filters>(NO_FILTERS);
  const [page, setPage] = useState(1);

  const set = (key: keyof Filters) => (value: string) => {
    setFilters((f) => ({ ...f, [key]: value }));
    setPage(1);
  };

  const filtered = useMemo(() => {
    if (!data) return [];
    const q = foldCase(filters.q.trim());
    return data.reviews
      .filter((r) => !filters.rating || filters.rating.split('-').map(Number).includes(r.rating))
      .filter((r) => !filters.version || r.app_version === filters.version)
      .filter((r) => !filters.from || dayOf(r.date) >= filters.from)
      .filter((r) => !filters.to || dayOf(r.date) <= filters.to)
      .filter((r) => !q || foldCase(`${r.title} ${r.text}`).includes(q))
      .filter((r) => {
        if (!filters.category && !filters.sentiment) return true;
        const a = data.analyses.get(r.id);
        return !!a && (!filters.category || a.category === filters.category) && (!filters.sentiment || a.sentiment === filters.sentiment);
      })
      .sort((a, b) => b.date.localeCompare(a.date) || b.id - a.id);
  }, [data, filters]);

  const versions = useMemo(
    () => [...new Set(data?.reviews.map((r) => r.app_version))].filter(Boolean).sort((a, b) => b.localeCompare(a, undefined, { numeric: true })),
    [data],
  );

  const pages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const current = Math.min(page, pages);
  const rows = filtered.slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE);
  const active = Object.values(filters).some(Boolean);

  return (
    <>
      <PageHeader title="Reviews" description="Project reviews and saved analysis results" />
      <UploadReviews />
      {loading && !data && <LoadingState />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.reviews.length === 0 && <EmptyState title="No reviews yet" hint="This project has no reviews." />}
      {data && data.reviews.length > 0 && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-end gap-3 text-sm">
            <label className="relative">
              <span className="sr-only">Search reviews</span>
              <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input className="w-56 pl-8" placeholder="Search text" value={filters.q} onChange={(e) => set('q')(e.target.value)} />
            </label>
            <Select label="Rating" value={filters.rating} onChange={set('rating')} options={['5', '4', '3', '2', '1', '1-2']} format={(o) => `${o}★`} />
            <Select label="App version" value={filters.version} onChange={set('version')} options={versions} />
            <Select label="Category" value={filters.category} onChange={set('category')} options={CATEGORIES} disabled={!data.analyses.size && !filters.category} />
            <Select label="Sentiment" value={filters.sentiment} onChange={set('sentiment')} options={SENTIMENTS} disabled={!data.analyses.size && !filters.sentiment} />
            <label className="flex flex-col gap-1">
              <span className="text-muted-foreground">From</span>
              <Input type="date" className="w-40" value={filters.from} onChange={(e) => set('from')(e.target.value)} />
            </label>
            <label className="flex flex-col gap-1">
              <span className="text-muted-foreground">To</span>
              <Input type="date" className="w-40" value={filters.to} onChange={(e) => set('to')(e.target.value)} />
            </label>
            {active && (
              <Button variant="ghost" size="sm" onClick={() => { setFilters(NO_FILTERS); setPage(1); }}>
                Clear filters
              </Button>
            )}
          </div>

          <p className="text-sm text-muted-foreground">
            {filtered.length} of {data.reviews.length} reviews
            {!data.analyses.size && ' · category and sentiment filters become available after the first analysis'}
            {data.analyses.size > 0 && (filters.category || filters.sentiment) && ' · category and sentiment filters show analyzed reviews only'}
          </p>

          {filtered.length === 0 ? (
            <EmptyState title="No reviews match these filters" hint="Change or clear the filters." />
          ) : (
            <div className="overflow-x-auto rounded-lg border">
              <table className="w-full text-sm">
                <thead className="bg-muted/50 text-left text-xs uppercase tracking-wide text-muted-foreground">
                  <tr>
                    <th className="px-3 py-2 font-medium">Date</th>
                    <th className="px-3 py-2 font-medium">Rating</th>
                    <th className="px-3 py-2 font-medium">Review</th>
                    <th className="px-3 py-2 font-medium">App</th>
                    <th className="px-3 py-2 font-medium">Analysis</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {rows.map((r) => (
                    <ReviewRow key={r.id} review={r} analysis={data.analyses.get(r.id)} pending={data.pending.has(r.id)} task={data.taskOf.get(r.id)} onSaved={saveAnalysis} />
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {pages > 1 && (
            <div className="flex items-center justify-end gap-2 text-sm">
              <Button variant="outline" size="sm" disabled={current === 1} onClick={() => setPage(current - 1)} aria-label="Previous page">
                <ChevronLeft />
              </Button>
              <span className="tabular-nums">Page {current} of {pages}</span>
              <Button variant="outline" size="sm" disabled={current === pages} onClick={() => setPage(current + 1)} aria-label="Next page">
                <ChevronRight />
              </Button>
            </div>
          )}
        </div>
      )}
    </>
  );
}

function ReviewRow({
  review: r,
  analysis: a,
  pending,
  task,
  onSaved,
}: {
  review: Review;
  analysis?: Analysis;
  pending: boolean;
  task?: string;
  onSaved: (updated: Analysis) => void;
}) {
  return (
    <tr className="align-top">
      <td className="whitespace-nowrap px-3 py-3 text-muted-foreground">{dayOf(r.date)}</td>
      <td className="px-3 py-3">
        <span className="flex" aria-label={`${r.rating} out of 5 stars`}>
          {Array.from({ length: 5 }, (_, i) => (
            <Star key={i} className={cn('h-3.5 w-3.5', i < r.rating ? 'fill-amber-400 text-amber-400' : 'text-muted-foreground/40')} />
          ))}
        </span>
      </td>
      <td className="min-w-64 px-3 py-3">
        {r.title && <p className="font-medium">{r.title}</p>}
        <p className="break-words">{r.text}</p>
        {task && <p className="mt-1 text-xs text-muted-foreground">Task · {task}</p>}
      </td>
      <td className="whitespace-nowrap px-3 py-3 text-muted-foreground">
        v{r.app_version} · {r.country}
      </td>
      <td className="min-w-56 px-3 py-3">
        {a ? (
          <>
            <p className="font-medium">
              {a.category} · {a.sentiment} · Score {a.score.toFixed(2)}
            </p>
            <p className="mt-1 break-words text-muted-foreground">
              <span className="font-medium text-foreground">Possible root cause</span> · {a.root_cause}
            </p>
            <div className="mt-1 flex flex-wrap items-center gap-2">
              {a.user_edited && (
                <span
                  className="rounded-full border px-2 py-0.5 text-xs text-muted-foreground"
                  title="Category corrected by a team member. Re-analysis keeps it."
                >
                  Edited
                </span>
              )}
              <CategoryEditor key={a.category} reviewId={r.id} analysis={a} onSaved={onSaved} />
            </div>
          </>
        ) : (
          <p className="text-muted-foreground">{pending ? 'Pending analysis' : 'Not analyzed'}</p>
        )}
      </td>
    </tr>
  );
}

function Select<T extends string>({
  label,
  value,
  onChange,
  options,
  format = (o) => o,
  disabled = false,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: readonly T[];
  format?: (o: T) => string;
  disabled?: boolean;
}) {
  return (
    <label className="flex flex-col gap-1">
      <span className="text-muted-foreground">{label}</span>
      <select className="h-9 rounded-md border bg-background px-2 disabled:cursor-not-allowed disabled:opacity-50" value={value} disabled={disabled} onChange={(e) => onChange(e.target.value)}>
        <option value="">All</option>
        {options.map((o) => (
          <option key={o} value={o}>
            {format(o)}
          </option>
        ))}
      </select>
    </label>
  );
}
