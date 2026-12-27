import { cn } from '@/lib/utils';

/** Centered block for empty, error and "not found" states. children: the buttons. */
export function StateMessage({ icon: Icon, title, tone = 'primary', children, text }) {
  return (
    <div className="mx-auto flex max-w-lg flex-col items-center py-14 text-center">
      <span className={cn('grid size-16 place-items-center rounded-2xl', tone === 'danger' ? 'bg-danger/12 text-danger-text' : 'bg-primary/12 text-primary-text')}>
        <Icon aria-hidden className="size-8" />
      </span>
      <h2 className="mt-5 text-2xl font-bold">{title}</h2>
      <p className="mt-2 text-muted-foreground">{text}</p>
      {children && <div className="mt-6 flex flex-wrap justify-center gap-3">{children}</div>}
    </div>
  );
}
