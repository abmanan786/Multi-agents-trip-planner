import { fieldStyles } from '@/components/ui/field';
import { cn } from '@/lib/utils';
import { formatAmount, parseAmount } from '@/utils/formatCurrency';

/** Shows 80,000 while the form value stays the plain number 80000. */
export function BudgetInput({ id, value, onChange, onBlur, invalid, describedBy, ref }) {
  return (
    <div className="relative">
      <span aria-hidden className="absolute inset-y-0 left-4 flex items-center font-semibold text-muted-foreground">PKR</span>
      <input
        ref={ref} id={id} type="text" inputMode="numeric" autoComplete="off" placeholder="80,000"
        value={formatAmount(value)} onBlur={onBlur} onChange={(e) => onChange(parseAmount(e.target.value))}
        aria-invalid={invalid || undefined} aria-describedby={describedBy}
        className={cn(fieldStyles, 'pl-16 font-display text-lg font-bold')}
      />
    </div>
  );
}
