import Link from 'next/link';
import { Activity } from 'lucide-react';

export default function Logo({ showText = true }: { showText?: boolean }) {
  return (
    <Link href="/board" className="flex items-center gap-2 py-1">
      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-primary text-primary-foreground">
        <Activity className="h-4 w-4" />
      </span>
      {showText && <span className="whitespace-pre font-semibold">ReviewPulse</span>}
    </Link>
  );
}
