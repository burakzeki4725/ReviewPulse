'use client';
// Analytics: summary + counts (Eylül, feature/ai-analysis) drawn as charts (Burak, Step 4).
// Rating and trend use all reviews; category and sentiment use current (non-pending) analyses only.

import { getReviewResults, getTasks } from '@/lib/api';
import { CATEGORIES, SENTIMENTS } from '@/lib/types';
import { dayOf } from '@/lib/utils';
import { useData } from '@/lib/use-data';
import { SummaryCards } from '@/components/summary-cards';
import { CategoryChart, RatingChart, SentimentChart, TrendChart } from '@/components/analytics/charts';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';

async function loadAnalytics() {
  const [{ reviews, analyses, pending }, tasks] = await Promise.all([getReviewResults(), getTasks()]);
  const avg = reviews.reduce((sum, r) => sum + r.rating, 0) / reviews.length;
  const current = [...analyses.values()];
  const negative = current.filter((a) => a.sentiment === 'Negative').length;

  const byDay = new Map<string, { count: number; total: number }>();
  for (const r of reviews) {
    const day = dayOf(r.date);
    const d = byDay.get(day) ?? { count: 0, total: 0 };
    byDay.set(day, { count: d.count + 1, total: d.total + r.rating });
  }

  return {
    summary: [
      { label: 'Reviews', value: reviews.length },
      { label: 'Average rating', value: reviews.length ? avg.toFixed(1) : '–' },
      { label: 'Negative', value: current.length ? `${Math.round((negative / current.length) * 100)}%` : '–' },
      { label: 'Open critical tasks', value: tasks.filter((t) => t.priority === 'Critical' && t.status !== 'Resolved').length },
    ],
    reviewCount: reviews.length,
    count: current.length,
    pending: pending.size,
    categories: CATEGORIES.map((label) => ({ label, count: current.filter((a) => a.category === label).length })),
    sentiments: SENTIMENTS.map((label) => ({ label, count: current.filter((a) => a.sentiment === label).length })),
    ratings: [1, 2, 3, 4, 5].map((n) => ({ label: `${n}★`, count: reviews.filter((r) => r.rating === n).length })),
    trend: [...byDay.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([date, d]) => ({ date, count: d.count, avg: Math.round((d.total / d.count) * 10) / 10 })),
  };
}

export default function AnalyticsPage() {
  const { data, error, loading, reload } = useData(loadAnalytics);

  return (
    <>
      <PageHeader title="Analytics" description="Review categories, sentiment and task overview" />
      {loading && !data && <LoadingState rows={1} />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && (
        <div className="space-y-5">
          <SummaryCards items={data.summary} />
          <p className="text-sm">
            Analyzed reviews · {data.count} &nbsp; Pending analysis · {data.pending}
          </p>
          {data.count === 0 ? (
            <EmptyState title="No current analysis results" hint="Use the Board to analyze reviews or retry pending reviews." />
          ) : (
            <div className="grid gap-4 lg:grid-cols-2">
              <CategoryChart rows={data.categories} />
              <SentimentChart rows={data.sentiments} />
            </div>
          )}
          {data.reviewCount > 0 && (
            <div className="grid gap-4 lg:grid-cols-2">
              <RatingChart rows={data.ratings} />
              <TrendChart rows={data.trend} />
            </div>
          )}
        </div>
      )}
    </>
  );
}
