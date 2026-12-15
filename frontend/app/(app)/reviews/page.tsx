'use client';
// Saved analysis results are joined to ReviewPulse reviews by ID.

import { getReviewResults } from '@/lib/api';
import { useData } from '@/lib/use-data';
import { Card, CardContent } from '@/components/ui/card';
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/components/states';

export default function ReviewsPage() {
  const { data, error, loading, reload } = useData(getReviewResults);

  return (
    <>
      <PageHeader title="Reviews" description="Project reviews and saved analysis results" />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.reviews.length === 0 && <EmptyState title="No reviews yet" hint="This project has no reviews." />}
      {data && data.reviews.length > 0 && (
        <div className="space-y-3">
          {data.reviews.map((r) => {
            const a = data.analyses.get(r.id);
            return (
              <Card key={r.id}>
                <CardContent className="space-y-1 pt-4">
                  <p className="text-sm text-muted-foreground">
                    {'★'.repeat(r.rating)}{'☆'.repeat(5 - r.rating)} · {r.date} · v{r.app_version} · {r.country}
                  </p>
                  <p className="font-medium">{r.title}</p>
                  <p>{r.text}</p>
                  <div className="mt-3 border-t pt-3 text-sm">
                    {a ? (
                      <>
                        <p className="font-medium">{a.category} · {a.sentiment} · Score {a.score.toFixed(2)}</p>
                        <p className="mt-1 break-words"><span className="font-medium">Possible root cause</span> · {a.root_cause}</p>
                      </>
                    ) : (
                      <p className="text-muted-foreground">{data.pending.has(r.id) ? 'Pending analysis' : 'Not analyzed'}</p>
                    )}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </>
  );
}
