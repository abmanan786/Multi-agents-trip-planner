import { ChartPie, CircleCheck, History, ReceiptText, TriangleAlert } from 'lucide-react';
import { SectionCard } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { formatCurrency } from '@/utils/formatCurrency';
import { BudgetBreakdown } from './BudgetBreakdown';
import { BudgetChart } from './BudgetChart';
import { OptimizationHistory } from './OptimizationHistory';

function BudgetStatus({ budget }) {
  const ok = budget.within_budget;
  const Icon = ok ? CircleCheck : TriangleAlert;
  const amounts = [
    ['Estimated total cost', budget.total_cost], ['Your budget', budget.budget], ['Shortfall', budget.shortfall],
    ['Minimum estimated budget', budget.minimum_estimated_budget], ['Cost per person', budget.cost_per_person],
  ];
  return (
    <section role={ok ? undefined : 'alert'} className={cn('rounded-card border-2 p-5 sm:p-6', ok ? 'border-success/50 bg-success/8' : 'border-danger bg-danger/8')}>
      <h3 className={cn('flex items-center gap-2.5 text-xl font-extrabold', ok ? 'text-success-text' : 'text-danger-text')}>
        <Icon aria-hidden className="size-6" />{ok ? 'This plan fits your budget' : 'This plan is over your budget'}
      </h3>
      <p className="mt-2 max-w-3xl">{budget.explanation}</p>
      <dl className="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 md:grid-cols-5">
        {amounts.map(([label, amount]) => (
          <div key={label}><dt className="text-sm text-muted-foreground">{label}</dt><dd className="font-display text-lg font-bold">{formatCurrency(amount)}</dd></div>
        ))}
      </dl>
    </section>
  );
}

export default function BudgetTab({ budget }) {
  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
      <div className="lg:col-span-2"><BudgetStatus budget={budget} /></div>
      <SectionCard title="Where the money goes" icon={ChartPie}><BudgetChart budget={budget} /></SectionCard>
      <SectionCard title="Cost breakdown" icon={ReceiptText}><BudgetBreakdown budget={budget} /></SectionCard>
      <SectionCard title="Budget optimization" icon={History} className="min-w-0 lg:col-span-2"><OptimizationHistory budget={budget} /></SectionCard>
    </div>
  );
}
