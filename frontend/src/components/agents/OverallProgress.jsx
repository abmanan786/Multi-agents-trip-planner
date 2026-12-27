import { Progress } from '@/components/ui/progress';
import { STAGE_LABELS } from '@/utils/constants';
import { humanize } from '@/utils/text';

export function OverallProgress({ plan }) {
  return (
    <div>
      <div className="mb-3 flex items-end justify-between gap-4">
        <div>
          <p aria-live="polite" className="font-display text-xl font-bold">{STAGE_LABELS[plan.stage] ?? humanize(plan.stage)}</p>
          <p className="text-muted-foreground">{plan.completed_agents.length} of {plan.agents.length} agents finished</p>
        </div>
        <p className="font-display text-3xl font-extrabold tabular-nums">{plan.progress_percent}%</p>
      </div>
      <Progress value={plan.progress_percent} label="Planning progress" className="h-3" />
    </div>
  );
}
