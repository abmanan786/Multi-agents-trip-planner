import { AGENTS } from '@/utils/constants';
import { cn } from '@/lib/utils';

/** The agent's icon on its own color. The same mark is used on every page. */
export function AgentIcon({ agent, className }) {
  const { icon: Icon, color } = AGENTS[agent];
  return (
    <span style={{ '--agent': color }} className={cn('grid size-12 shrink-0 place-items-center rounded-2xl bg-(--agent) text-white', className)}>
      <Icon aria-hidden className="size-1/2" strokeWidth={2.2} />
    </span>
  );
}
