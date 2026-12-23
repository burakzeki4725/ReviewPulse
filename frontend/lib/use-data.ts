'use client';
import { useCallback, useEffect, useRef, useState } from 'react';

// An analysis can finish after navigation to a different page.
const analysisUpdated = 'reviewpulse:analysis-updated';

export function refreshAnalysisViews() {
  window.dispatchEvent(new Event(analysisUpdated));
}

export function useData<T>(loader: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const requestId = useRef(0);
  const load = useRef(loader);
  useEffect(() => { load.current = loader; }, [loader]);

  const reload = useCallback(() => {
    const id = ++requestId.current;
    setLoading(true);
    setError(null);
    load.current()
      .then((result) => { if (id === requestId.current) setData(result); })
      .catch((e: unknown) => {
        if (id === requestId.current) {
          setData(null);
          setError(e instanceof Error ? e.message : String(e));
        }
      })
      .finally(() => { if (id === requestId.current) setLoading(false); });
  }, []);

  useEffect(() => {
    reload();
    window.addEventListener(analysisUpdated, reload);
    return () => {
      // The latest id is wanted here: it makes any response still in flight stale.
      // eslint-disable-next-line react-hooks/exhaustive-deps
      ++requestId.current;
      window.removeEventListener(analysisUpdated, reload);
    };
  }, [reload]);

  return { data, setData, error, loading, reload };
}
