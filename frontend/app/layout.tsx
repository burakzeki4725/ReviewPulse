import './globals.css';
import type { ReactNode } from 'react';
import { Toaster } from 'sonner';

export const metadata = { title: 'ReviewPulse' };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        {children}
        <Toaster richColors position="bottom-right" />
      </body>
    </html>
  );
}
