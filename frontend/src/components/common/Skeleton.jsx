import { cn } from '@/lib/utils';

/** Grey placeholder in the shape of content that is still loading. */
export function Skeleton({ className }) {
  return <div aria-hidden className={cn('animate-pulse rounded-xl bg-muted', className)} />;
}
