import { AnimatePresence, motion } from 'framer-motion';
import { Check, CircleDashed, LoaderCircle, X } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { AGENTS } from '@/utils/constants';
import { cn } from '@/lib/utils';
import { AgentIcon } from './AgentIcon';

const STATUS = {
  idle: { label: 'Waiting', icon: CircleDashed, style: 'text-muted-foreground' },
  working: { label: 'Working', icon: LoaderCircle, style: 'text-indigo-text', spin: true },
  done: { label: 'Done', icon: Check, style: 'text-success-text' },
  failed: { label: 'Failed', icon: X, style: 'text-danger-text' },
};

/** One agent with the status and message that the backend reported. */
export function AgentCard({ agent }) {
  const status = STATUS[agent.status] ?? STATUS.idle;
  const info = AGENTS[agent.name];
  const Icon = status.icon;
  return (
    <Card
      as="li"
      className={cn('flex items-start gap-4 border-2 p-4 transition-[border-color,opacity] duration-300 sm:p-5', agent.status === 'idle' && 'opacity-65')}
      style={agent.status === 'working' ? { borderColor: info.color } : undefined}
    >
      <AgentIcon agent={agent.name} />
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center justify-between gap-x-3">
          <h3 className="font-bold">{info.name}</h3>
          <AnimatePresence mode="wait" initial={false}>
            <motion.span
              key={agent.status} initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }}
              transition={{ duration: 0.15 }} className={cn('flex items-center gap-1.5 text-sm font-semibold', status.style)}
            >
              <Icon aria-hidden className={cn('size-4', status.spin && 'animate-spin')} />{status.label}
            </motion.span>
          </AnimatePresence>
        </div>
        <p className="mt-1 text-muted-foreground">{agent.message || 'Has not started yet'}</p>
      </div>
    </Card>
  );
}
