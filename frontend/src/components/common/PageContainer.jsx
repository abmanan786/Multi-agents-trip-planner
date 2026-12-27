import { cn } from '@/lib/utils';

/** Same page width and side spacing everywhere. */
export function PageContainer({ className, ...props }) {
  return <div className={cn('mx-auto w-full max-w-6xl px-4 sm:px-6 lg:px-8', className)} {...props} />;
}

export function PageHeading({ title, children }) {
  return (
    <header className="max-w-2xl">
      <h1 className="text-3xl font-extrabold sm:text-4xl">{title}</h1>
      {children && <p className="mt-3 text-lg text-muted-foreground">{children}</p>}
    </header>
  );
}
