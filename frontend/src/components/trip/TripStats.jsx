import { CircleCheck, TriangleAlert, User, Wallet } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { formatCurrency } from '@/utils/formatCurrency';

function Stat({ icon: Icon, label, value, note, tone = 'bg-primary/12 text-primary-text' }) {
  return (
    <Card className="flex items-center gap-4 p-5">
      <span className={cn('grid size-12 shrink-0 place-items-center rounded-2xl', tone)}><Icon aria-hidden className="size-6" /></span>
      <div>
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className="font-display text-2xl font-extrabold">{value}</p>
        <p className="text-sm text-muted-foreground">{note}</p>
      </div>
    </Card>
  );
}

export function TripStats({ budget }) {
  const ok = budget.within_budget;
  return (
    <div className="grid gap-4 md:grid-cols-3">
      <Stat icon={Wallet} label="Total estimated cost" value={formatCurrency(budget.total_cost)} note={`Your budget: ${formatCurrency(budget.budget)}`} />
      <Stat icon={User} label="Cost per person" value={formatCurrency(budget.cost_per_person)} note="Estimated from sample prices" />
      <Stat
        icon={ok ? CircleCheck : TriangleAlert} label="Budget status" value={ok ? 'Within budget' : 'Over budget'}
        note={ok ? 'The complete plan fits your budget' : `Shortfall: ${formatCurrency(budget.shortfall)}`}
        tone={ok ? 'bg-success/12 text-success-text' : 'bg-danger/12 text-danger-text'}
      />
    </div>
  );
}
