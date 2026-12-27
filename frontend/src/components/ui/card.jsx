import { cn } from '@/lib/utils';

export function Card({ className, as: Component = 'div', ...props }) {
  return <Component className={cn('rounded-card border bg-card shadow-card', className)} {...props} />;
}

/** Card with a heading and an optional icon; used for the blocks of the result tabs. */
export function SectionCard({ title, icon: Icon, action, className, children }) {
  return (
    <Card as="section" className={cn('p-5 sm:p-6', className)}>
      <div className="mb-4 flex items-center justify-between gap-3">
        <h3 className="flex items-center gap-2.5 text-lg font-bold">
          {Icon && <Icon aria-hidden className="size-5 text-primary-text" />}
          {title}
        </h3>
        {action}
      </div>
      {children}
    </Card>
  );
}
