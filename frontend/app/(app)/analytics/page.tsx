'use client';
// Analytics for a date range: summary + counts (Eylül, feature/ai-analysis) drawn as charts (Burak).
// Ratings and the daily trend use every review; everything else uses current (non-pending) analyses.
// Weekly sentiment, ratings by version and top problems come from GET /analytics.

import { useEffect, useRef, useState } from 'react';
import { getAnalyticsReport, getReviewResults, getTasks } from '@/lib/api';
import { CATEGORIES, SENTIMENTS } from '@/lib/types';
import { dayOf } from '@/lib/utils';
import { useData } from '@/lib/use-data';
import { SummaryCards } from '@/components/summary-cards';
import {
  CategoryChart, RatingChart, SentimentChart, TopProblems, TrendChart, VersionChart, WeeklySentimentChart,
} from '@/components/analytics/charts';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

const VERSIONS_SHOWN = 8;

async function loadAnalytics(from: string, to: string) {
  const [results, tasks, report] = await Promise.all([getReviewResults(), getTasks(), getAnalyticsReport(from, to)]);
  const reviews = results.reviews.filter((r) => (!from || dayOf(r.date) >= from) && (!to || dayOf(r.date) <= to));
  // With a date range, a task counts when at least one of its source reviews falls inside it.
  const inRange = new Set(reviews.map((r) => r.id));
  const critical = tasks.filter(
    (t) => t.priority === 'Critical' && t.status !== 'Resolved' && ((!from && !to) || t.review_ids.some((id) => inRange.has(id))),
  );
  const current = reviews.flatMap((r) => results.analyses.get(r.id) ?? []);
  const pending = reviews.filter((r) => results.pending.has(r.id)).length;
  const avg = reviews.reduce((sum, r) => sum + r.rating, 0) / reviews.length;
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
      { label: 'Open critical tasks', value: critical.length },
    ],
    reviewCount: reviews.length,
    count: current.length,
    pending,
    categories: CATEGORIES.map((label) => ({ label, count: current.filter((a) => a.category === label).length })),
    sentiments: SENTIMENTS.map((label) => ({ label, count: current.filter((a) => a.sentiment === label).length })),
    ratings: [1, 2, 3, 4, 5].map((n) => ({ label: `${n}★`, count: reviews.filter((r) => r.rating === n).length })),
    trend: [...byDay.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([date, d]) => ({ date, count: d.count, avg: Math.round((d.total / d.count) * 10) / 10 })),
    problems: report.top_clusters,
    weekly: report.weekly_sentiment.map((w) => ({ week: w.week_start, score: Math.round(w.mean_score * 100) / 100 })),
    versionCount: report.ratings_by_version.length,
    versions: report.ratings_by_version
      .map((v) => ({ label: v.app_version || 'Unknown', avg: Math.round(v.average_rating * 10) / 10 }))
      .sort((a, b) => b.label.localeCompare(a.label, undefined, { numeric: true }))
      .slice(0, VERSIONS_SHOWN),
  };
}

export default function AnalyticsPage() {
  const [from, setFrom] = useState('');
  const [to, setTo] = useState('');
  const backwards = Boolean(from && to && from > to);
  const { data, error, loading, reload } = useData(() => loadAnalytics(from, to));

  const loaded = useRef('|');
  useEffect(() => {
    const range = `${from}|${to}`;
    if (backwards || range === loaded.current) return; // useData already loads the first range
    loaded.current = range;
    reload();
  }, [from, to, backwards, reload]);

  return (
    <>
      <PageHeader title="Analytics" description="Review categories, sentiment and task overview" />
      <div className="mb-5 flex flex-wrap items-end gap-3 text-sm">
        <label className="flex flex-col gap-1">
          <span className="text-muted-foreground">From</span>
          <Input type="date" className="w-40" value={from} onChange={(e) => setFrom(e.target.value)} />
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-muted-foreground">To</span>
          <Input type="date" className="w-40" value={to} onChange={(e) => setTo(e.target.value)} />
        </label>
        {(from || to) && (
          <Button variant="ghost" size="sm" onClick={() => { setFrom(''); setTo(''); }}>All dates</Button>
        )}
        {backwards && <p role="alert" className="py-2 text-destructive">The From date must not be after the To date.</p>}
      </div>
      {loading && !data && <LoadingState rows={1} />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && !backwards && (
        <div className="space-y-5" aria-busy={loading}>
          <SummaryCards items={data.summary} />
          <p className="text-sm">
            Analyzed reviews · {data.count} &nbsp; Pending analysis · {data.pending}
          </p>
          {data.count === 0 ? (
            <EmptyState
              title="No current analysis results"
              hint={from || to ? 'Choose other dates, or analyze the reviews from the Board.' : 'Use the Board to analyze reviews or retry pending reviews.'}
            />
          ) : (
            <>
              <TopProblems rows={data.problems} />
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <CategoryChart rows={data.categories} />
                <SentimentChart rows={data.sentiments} />
                <WeeklySentimentChart rows={data.weekly} />
                <VersionChart rows={data.versions} total={data.versionCount} />
              </div>
            </>
          )}
          {data.reviewCount > 0 && (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <RatingChart rows={data.ratings} />
              <TrendChart rows={data.trend} />
            </div>
          )}
        </div>
      )}
    </>
  );
}
