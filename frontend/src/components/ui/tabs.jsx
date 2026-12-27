import * as TabsPrimitive from '@radix-ui/react-tabs';
import { cn } from '@/lib/utils';

export const Tabs = TabsPrimitive.Root;
export const TabsContent = TabsPrimitive.Content;

/** On small screens the row scrolls sideways instead of squeezing the labels. */
export function TabsList({ className, ...props }) {
  return (
    <TabsPrimitive.List
      className={cn('relative flex gap-1 overflow-x-auto rounded-card border bg-card p-1.5 shadow-card [scrollbar-width:none]', className)}
      {...props}
    />
  );
}

export function TabsTrigger({ className, ...props }) {
  return (
    <TabsPrimitive.Trigger
      className={cn(
        'flex h-11 min-w-fit flex-1 items-center justify-center gap-2 rounded-xl px-4 text-[0.95rem] font-semibold text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-offset-[-3px] data-[state=active]:bg-primary/12 data-[state=active]:text-primary-text [&_svg]:size-4',
        className,
      )}
      {...props}
    />
  );
}
