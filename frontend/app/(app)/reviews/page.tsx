'use client';
// Step 1: simple list to prove the wiring. Step 5 turns this into a filterable, paginated table with upload.

import { getAnalyses, getReviews } from '@/lib/api';
import { useData } from '@/lib/use-data';
import { Card, CardContent } from '@/components/ui/card';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';

export default function ReviewsPage() {
  const { data, error, loading, reload } = useData(async () => {
    const [reviews, analyses] = await Promise.all([getReviews(), getAnalyses()]);
    return { reviews, analyses: new Map(analyses.map((a) => [a.review_id, a])) };
  });

  return (
    <>
      <PageHeader title="Reviews" description="App Store reviews imported into this project" />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.reviews.length === 0 && <EmptyState title="No reviews yet" hint="Upload a CSV or JSON file to get started." />}
      {data && data.reviews.length > 0 && (
        <div className="space-y-3">
          {data.reviews.map((r) => {
            const a = data.analyses.get(r.id);
            return (
              <Card key={r.id}>
                <CardContent className="space-y-1 pt-4">
                  <p className="text-sm text-muted-foreground">
                    {'★'.repeat(r.rating)}{'☆'.repeat(5 - r.rating)} · {r.date} · v{r.app_version} · {r.country}
                    {a && ` · ${a.category} · ${a.sentiment}`}
                  </p>
                  <p className="font-medium">{r.title}</p>
                  <p>{r.text}</p>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </>
  );
}
