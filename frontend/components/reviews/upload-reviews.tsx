'use client';
// CSV/JSON review import (owner-only). POST /reviews/upload saves rows at once and returns counts
// plus a job_id; the analysis then runs in the background, followed here via GET /jobs/{job_id}.
// Every open view refreshes when the job ends, so new reviews, analyses and tasks appear.

import { useEffect, useRef, useState } from 'react';
import { FileUp, LoaderCircle } from 'lucide-react';
import { getJob, uploadReviews } from '@/lib/api';
import type { Job } from '@/lib/types';
import { refreshAnalysisViews } from '@/lib/use-data';
import { useProject } from '@/components/project-bar';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';

const MAX_BYTES = 10 * 1024 * 1024; // 10 MB, enforced by the backend too (413)
const ACCEPTED = ['.csv', '.json'];
const POLL_MS = 2000;
const DONE: Job['status'][] = ['success', 'pending', 'failed'];

type Status =
  | { kind: 'idle' }
  | { kind: 'uploading' }
  | { kind: 'analyzing'; imported: number; updated: number; skipped: number }
  | { kind: 'done'; job: Job; imported: number; updated: number; skipped: number }
  | { kind: 'error'; text: string };

export default function UploadReviews() {
  const { isOwner } = useProject();
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>({ kind: 'idle' });
  const alive = useRef(true);
  useEffect(() => () => { alive.current = false; }, []);

  function pick(f: File | undefined) {
    setProblem(null);
    setFile(null);
    setStatus({ kind: 'idle' });
    if (!f) return;
    const ext = f.name.slice(f.name.lastIndexOf('.')).toLowerCase();
    if (!ACCEPTED.includes(ext)) return setProblem('Choose a .csv or .json file.');
    if (f.size > MAX_BYTES) return setProblem(`File is ${(f.size / 1024 / 1024).toFixed(1)} MB; the limit is 10 MB.`);
    setFile(f);
  }

  async function upload() {
    if (!file) return;
    setStatus({ kind: 'uploading' });
    try {
      const result = await uploadReviews(file);
      const counts = { imported: result.imported, updated: result.updated, skipped: result.skipped };
      setFile(null);
      if (input.current) input.current.value = '';
      refreshAnalysisViews(); // the new reviews are already saved
      setStatus({ kind: 'analyzing', ...counts });
      // Follow the analysis job until it ends (or this page closes).
      while (alive.current) {
        await new Promise((r) => setTimeout(r, POLL_MS));
        const job = await getJob(result.job_id);
        if (DONE.includes(job.status)) {
          if (alive.current) setStatus({ kind: 'done', job, ...counts });
          refreshAnalysisViews();
          return;
        }
      }
    } catch (e) {
      if (alive.current) setStatus({ kind: 'error', text: e instanceof Error ? e.message.replace(/^API error \d+: /, '') : String(e) });
    }
  }

  const busy = status.kind === 'uploading' || status.kind === 'analyzing';

  return (
    <Card className="mb-6 py-4">
      <CardContent className="space-y-2 px-4 text-sm">
        <div className="flex flex-wrap items-center gap-3">
          <FileUp className="h-5 w-5 text-muted-foreground" />
          <span className="font-medium">Import reviews</span>
          <input
            ref={input}
            type="file"
            accept={ACCEPTED.join(',')}
            disabled={!isOwner || busy}
            className="max-w-64 text-sm file:mr-3 file:rounded-md file:border file:bg-background file:px-3 file:py-1 file:text-sm"
            onChange={(e) => pick(e.target.files?.[0])}
            aria-label="Review file (CSV or JSON, up to 10 MB)"
          />
          <Button size="sm" disabled={!isOwner || !file || busy} onClick={upload}>
            {busy && <LoaderCircle className="animate-spin" />}
            {status.kind === 'uploading' ? 'Uploading…' : 'Upload'}
          </Button>
          <span className={problem ? 'text-destructive' : 'text-muted-foreground'} role={problem ? 'alert' : undefined}>
            {problem ?? (file ? `${file.name} · ${(file.size / 1024).toFixed(0)} KB` : 'CSV or JSON, up to 10 MB.')}
            {!problem && !isOwner && ' Only project owners can import reviews.'}
          </span>
        </div>
        <UploadStatus status={status} />
      </CardContent>
    </Card>
  );
}

function UploadStatus({ status }: { status: Status }) {
  if (status.kind === 'idle' || status.kind === 'uploading') return null;
  if (status.kind === 'error') return <p className="text-destructive">Import failed: {status.text}</p>;
  const counts = `${status.imported} new · ${status.updated} updated · ${status.skipped} skipped`;
  if (status.kind === 'analyzing') {
    return <p role="status" className="text-muted-foreground">Saved {counts}. Analyzing new reviews in the background…</p>;
  }
  const { job } = status;
  if (job.status === 'success') return <p role="status" className="text-emerald-700">Done: {counts}. {job.processed} reviews analyzed.</p>;
  if (job.status === 'pending') {
    return <p role="status" className="text-amber-700">Saved {counts}. Some reviews are pending analysis; retry them from the Board.</p>;
  }
  return <p className="text-destructive">Saved {counts}, but the analysis failed{job.error ? `: ${job.error}` : ''}. Retry from the Board.</p>;
}
