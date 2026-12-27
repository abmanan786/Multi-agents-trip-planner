import { Minus, Plus } from 'lucide-react';
import { Button } from '@/components/ui/button';

/** Number field with minus and plus buttons. The value can also be typed. */
export function NumberStepper({ id, value, onChange, onBlur, min, max, unit, invalid, describedBy, ref }) {
  const step = (change) => onChange(Math.min(max, Math.max(min, (Number(value) || min) + change)));
  return (
    <div className="flex h-12 items-center rounded-xl border bg-card has-aria-invalid:border-danger">
      <Button variant="ghost" size="icon" onClick={() => step(-1)} disabled={value <= min} aria-label={`Fewer ${unit}`}><Minus aria-hidden /></Button>
      <input
        ref={ref} id={id} type="number" inputMode="numeric" min={min} max={max} value={value ?? ''} onBlur={onBlur}
        onChange={(e) => onChange(e.target.value === '' ? undefined : Number(e.target.value))}
        aria-invalid={invalid || undefined} aria-describedby={describedBy}
        className="h-full w-full min-w-0 bg-transparent text-center text-lg font-semibold [appearance:textfield] [&::-webkit-inner-spin-button]:appearance-none"
      />
      <Button variant="ghost" size="icon" onClick={() => step(1)} disabled={value >= max} aria-label={`More ${unit}`}><Plus aria-hidden /></Button>
    </div>
  );
}
