'use client';

import { getReviewResults, getTasks } from '@/lib/api';
import { CATEGORIES, SENTIMENTS } from '@/lib/types';
import { useData } from '@/lib/use-data';
import { SummaryCards } from '@/components/summary-cards';
import { Card, CardContent } from '@/components/ui/card';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';

async function loadAnalytics() {
  const [{ reviews, analyses, pending }, tasks] = await Promise.all([getReviewResults(), getTasks()]);
  const avg = reviews.reduce((sum, r) => sum + r.rating, 0) / reviews.length;
  const current = [...analyses.values()];
  const negative = current.filter((a) => a.sentiment === 'Negative').length;
  return {
    summary: [
      { label: 'Reviews', value: reviews.length },
      { label: 'Average rating', value: reviews.length ? avg.toFixed(1) : '–' },
      { label: 'Negative', value: current.length ? `${Math.round(negative / current.length * 100)}%` : '–' },
      { label: 'Open critical tasks', value: tasks.filter((t) => t.priority === 'Critical' && t.status !== 'Resolved').length },
    ],
    count: current.length,
    pending: pending.size,
    groups: [
      { title: 'Category', rows: CATEGORIES.map((label) => ({ label, count: current.filter((a) => a.category === label).length })) },
      { title: 'Sentiment', rows: SENTIMENTS.map((label) => ({ label, count: current.filter((a) => a.sentiment === label).length })) },
    ],
  };
}

export default function AnalyticsPage() {
  const { data, error, loading, reload } = useData(loadAnalytics);

  return (
    <>
      <PageHeader title="Analytics" description="Review categories, sentiment and task overview" />
      {loading && <LoadingState rows={1} />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && (
        <div className="space-y-5">
          <SummaryCards items={data.summary} />
          <p className="text-sm">Analyzed reviews · {data.count} &nbsp; Pending analysis · {data.pending}</p>
          {data.count === 0 ? (
            <EmptyState title="No current analysis results" hint="Use the Board to analyze reviews or retry pending reviews." />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {data.groups.map(({ title, rows }) => (
                <Card key={title}>
                  <CardContent>
                    <h2 className="mb-3 font-semibold">{title}</h2>
                    <dl className="divide-y text-sm">
                      {rows.map(({ label, count }) => (
                        <div key={label} className="flex justify-between gap-2 py-2">
                          <dt>{label}</dt>
                          <dd className="font-medium tabular-nums">{count}</dd>
                        </div>
                      ))}
                    </dl>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      )}
    </>
  );
}
