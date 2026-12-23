// Tooltip for main actions. Shows on hover and on keyboard focus, and is read by screen readers.
import { useId, cloneElement, type ReactElement } from 'react';
import { cn } from '@/lib/utils';

export default function Hint({
  text,
  align = 'start',
  children,
}: {
  text: string;
  align?: 'start' | 'end';
  children: ReactElement<{ 'aria-describedby'?: string }>;
}) {
  const id = useId();
  return (
    <span className="group/hint relative inline-flex">
      {cloneElement(children, { 'aria-describedby': id })}
      <span
        id={id}
        role="tooltip"
        className={cn(
          'pointer-events-none absolute top-full z-40 mt-1.5 hidden w-max max-w-56 rounded-md bg-foreground px-2.5 py-1.5 text-xs text-background shadow-md group-focus-within/hint:block group-hover/hint:block',
          align === 'end' ? 'right-0' : 'left-0',
        )}
      >
        {text}
      </span>
    </span>
  );
}
