'use client';
// Step 5: CSV/JSON upload form. Checks type and size in the browser.
// Sending needs POST /api/projects/{id}/reviews/upload (Ömer; listed in API_CONTRACT.md).
// Until then the Upload button stays disabled. When it exists: add uploadReviews(file) to lib/api.ts,
// flip CAN_UPLOAD, then poll the job and call refreshAnalysisViews() when it finishes.

import { useRef, useState } from 'react';
import { FileUp } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';

const CAN_UPLOAD = false;
const MAX_BYTES = 10 * 1024 * 1024; // 10 MB, per TEAM_PLAN.md
const ACCEPTED = ['.csv', '.json'];

export default function UploadReviews() {
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  function pick(f: File | undefined) {
    setProblem(null);
    setFile(null);
    if (!f) return;
    const ext = f.name.slice(f.name.lastIndexOf('.')).toLowerCase();
    if (!ACCEPTED.includes(ext)) return setProblem('Choose a .csv or .json file.');
    if (f.size > MAX_BYTES) return setProblem(`File is ${(f.size / 1024 / 1024).toFixed(1)} MB; the limit is 10 MB.`);
    setFile(f);
  }

  return (
    <Card className="mb-6 py-4">
      <CardContent className="flex flex-wrap items-center gap-3 px-4 text-sm">
        <FileUp className="h-5 w-5 text-muted-foreground" />
        <span className="font-medium">Import reviews</span>
        <input
          ref={input}
          type="file"
          accept={ACCEPTED.join(',')}
          className="max-w-64 text-sm file:mr-3 file:rounded-md file:border file:bg-background file:px-3 file:py-1 file:text-sm"
          onChange={(e) => pick(e.target.files?.[0])}
          aria-label="Review file (CSV or JSON, up to 10 MB)"
        />
        <Button size="sm" disabled={!CAN_UPLOAD || !file}>
          Upload
        </Button>
        <span className={problem ? 'text-destructive' : 'text-muted-foreground'} role={problem ? 'alert' : undefined}>
          {problem ?? (file ? `${file.name} · ${(file.size / 1024).toFixed(0)} KB` : 'CSV or JSON, up to 10 MB.')}
          {!problem && !CAN_UPLOAD && ' Upload needs the backend import endpoint (coming soon).'}
        </span>
      </CardContent>
    </Card>
  );
}
