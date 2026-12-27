import { Info } from 'lucide-react';
import { cn } from '@/lib/utils';

export function SampleNotice({ className, children }) {
  return (
    <p className={cn('flex items-start gap-2.5 rounded-xl bg-amber/12 px-4 py-3 text-sm text-amber-text', className)}>
      <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
      <span>{children}</span>
    </p>
  );
}
