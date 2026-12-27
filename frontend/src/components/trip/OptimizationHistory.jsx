import { humanize, plural } from '@/utils/text';
import { formatCurrency } from '@/utils/formatCurrency';

const ACTIONS = { hotel: 'Hotel', transport: 'Transport', activity: 'Activity', food: 'Food' };

/** What the agents changed to reduce the cost. */
export function OptimizationHistory({ budget }) {
  if (!budget.optimization_steps.length) {
    return <p className="text-muted-foreground">{budget.within_budget ? 'The first plan already fit the budget, so nothing had to be changed.' : 'No cheaper option was available.'}</p>;
  }
  return (
    <>
      <p className="mb-4 text-muted-foreground">
        {plural(budget.optimization_steps.length, 'change')} in {plural(budget.optimization_rounds, 'round')} (maximum 3 rounds). Python calculated the cost again after every change.
      </p>
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Optimization history">
        <table className="w-full min-w-[38rem] text-left">
          <thead>
            <tr className="border-b text-sm text-muted-foreground">
              {['Round', 'Action', 'What changed', 'Cost before', 'Cost after'].map((name, i) => <th key={name} scope="col" className={i > 2 ? 'py-2 pl-4 text-right font-semibold' : 'py-2 pr-4 font-semibold'}>{name}</th>)}
            </tr>
          </thead>
          <tbody>
            {budget.optimization_steps.map((step, i) => (
              <tr key={i} className="border-b last:border-0">
                <td className="py-3 pr-4">{step.round}</td>
                <td className="py-3 pr-4 font-semibold">{ACTIONS[step.action] ?? step.action}</td>
                <td className="py-3 pr-4">{humanize(step.change)}</td>
                <td className="py-3 pl-4 text-right whitespace-nowrap text-muted-foreground tabular-nums">{formatCurrency(step.total_before)}</td>
                <td className="py-3 pl-4 text-right font-semibold whitespace-nowrap tabular-nums">{formatCurrency(step.total_after)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
