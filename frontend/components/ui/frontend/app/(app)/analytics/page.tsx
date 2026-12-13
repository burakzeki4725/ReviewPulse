'use client';
// Step 1: placeholder with headline numbers. Step 4 adds the charts.

import { getAnalyses, getReviews, getTasks } from '@/lib/api';
import { useData } from '@/lib/use-data';
import { Card, CardContent } from '@/components/ui/card';
import { ErrorState, LoadingState, PageHeader } from '@/components/states';

export default function AnalyticsPage() {
  const { data, error, loading, reload } = useData(async () => {
    const [reviews, analyses, tasks] = await Promise.all([getReviews(), getAnalyses(), getTasks()]);
    const avg = reviews.length ? reviews.reduce((s, r) => s + r.rating, 0) / reviews.length : 0;
    const negative = analyses.filter((a) => a.sentiment === 'Negative').length;
    return [
      { label: 'Reviews', value: String(reviews.length) },
      { label: 'Average rating', value: reviews.length ? avg.toFixed(1) : '–' },
      { label: 'Negative', value: analyses.length ? `${Math.round((negative / analyses.length) * 100)}%` : '–' },
      { label: 'Open critical tasks', value: String(tasks.filter((t) => t.priority === 'Critical' && t.status !== 'Resolved').length) },
    ];
  });

  return (
    <>
      <PageHeader title="Analytics" description="Overview of review categories, sentiment and trends" />
      {loading && <LoadingState rows={1} />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {data.map((s) => (
            <Card key={s.label}>
              <CardContent className="pt-4">
                <p className="text-sm text-muted-foreground">{s.label}</p>
                <p className="mt-1 text-3xl font-bold">{s.value}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
      <p className="mt-6 text-sm text-muted-foreground">Charts arrive in Step 4. Sentiment uses mock analysis data until the AI module is ready.</p>
    </>
  );
}
