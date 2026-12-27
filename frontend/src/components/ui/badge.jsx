import { cn } from '@/lib/utils';

const TONES = {
  neutral: 'bg-muted text-muted-foreground',
  primary: 'bg-primary/12 text-primary-text',
  success: 'bg-success/12 text-success-text',
  danger: 'bg-danger/12 text-danger-text',
  amber: 'bg-amber/15 text-amber-text',
  indigo: 'bg-indigo/12 text-indigo-text',
};

export function Badge({ tone = 'neutral', icon: Icon, className, children }) {
  return (
    <span className={cn('inline-flex w-fit items-center gap-1.5 rounded-full px-2.5 py-1 text-[0.8rem] leading-none font-semibold', TONES[tone], className)}>
      {Icon && <Icon aria-hidden className="size-3.5" />}
      {children}
    </span>
  );
}
