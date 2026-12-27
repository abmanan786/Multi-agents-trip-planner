import { useReducedMotion } from 'framer-motion';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { COST_PARTS } from '@/utils/constants';
import { formatCurrency } from '@/utils/formatCurrency';

/** Donut of the backend's cost parts. The table beside it gives the same values as text. */
export function BudgetChart({ budget }) {
  const still = useReducedMotion();
  const data = COST_PARTS.filter(({ key }) => budget[key] > 0).map(({ key, label, color }) => ({ name: label, value: budget[key], color }));
  return (
    <div className="relative h-72" role="img" aria-label={`Cost chart. Total ${formatCurrency(budget.total_cost)}`}>
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="name" innerRadius="66%" outerRadius="96%" paddingAngle={2} cornerRadius={5} stroke="none" isAnimationActive={!still} animationDuration={600}>
            {data.map((part) => <Cell key={part.name} fill={part.color} />)}
          </Pie>
          <Tooltip
            formatter={(value) => formatCurrency(value)} wrapperStyle={{ zIndex: 10 }}
            contentStyle={{ background: 'var(--card)', borderColor: 'var(--border)', borderRadius: 12 }}
            itemStyle={{ color: 'var(--foreground)' }}
          />
        </PieChart>
      </ResponsiveContainer>
      <div aria-hidden className="pointer-events-none absolute inset-0 grid place-content-center text-center">
        <span className="text-sm text-muted-foreground">Total</span>
        <span className="font-display text-xl font-extrabold">{formatCurrency(budget.total_cost)}</span>
      </div>
    </div>
  );
}
