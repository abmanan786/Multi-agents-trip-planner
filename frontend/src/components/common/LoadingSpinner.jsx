import { LoaderCircle } from 'lucide-react';

export function LoadingSpinner({ label = 'Loading' }) {
  return (
    <div role="status" className="grid min-h-[50vh] place-items-center content-center gap-3 text-muted-foreground">
      <LoaderCircle aria-hidden className="size-8 animate-spin text-primary" />
      {label}
    </div>
  );
}
