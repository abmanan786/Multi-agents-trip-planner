import { COST_PARTS } from '@/utils/constants';
import { formatCurrency } from '@/utils/formatCurrency';
import { humanize, plural } from '@/utils/text';

/** How each amount was calculated, in words. The calculation itself happens in Python. */
const explain = (budget) => ({
  hotel_cost: `${plural(budget.nights, 'night')}, ${plural(budget.rooms, 'room')}`,
  transport_cost: 'Outbound and return, all travelers',
  food_cost: `${humanize(budget.food_tier)} meals, all days`,
  local_transport_cost: 'Local travel, all days',
  activities_cost: 'Entry fees, all travelers',
  buffer_cost: 'For small unexpected costs',
});

/** Cost table, shared by the Budget tab and the PDF report. */
export function BudgetBreakdown({ budget }) {
  const notes = explain(budget);
  return (
    <table className="w-full text-left">
      <thead className="sr-only"><tr><th scope="col">Cost</th><th scope="col">Amount</th></tr></thead>
      <tbody>
        {COST_PARTS.map(({ key, label, color }) => (
          <tr key={key} className="border-b">
            <th scope="row" className="py-2.5 font-medium">
              <span className="flex items-start gap-3">
                <span aria-hidden className="mt-1.5 size-3 shrink-0 rounded-full" style={{ background: color }} />
                <span>{label}<span className="block text-sm font-normal text-muted-foreground">{notes[key]}</span></span>
              </span>
            </th>
            <td className="py-2.5 pl-3 text-right align-top font-semibold whitespace-nowrap tabular-nums">{formatCurrency(budget[key])}</td>
          </tr>
        ))}
      </tbody>
      <tfoot className="font-display text-lg font-extrabold">
        <tr><th scope="row" className="pt-4">Total estimated cost</th><td className="pt-4 pl-3 text-right whitespace-nowrap tabular-nums">{formatCurrency(budget.total_cost)}</td></tr>
      </tfoot>
    </table>
  );
}
