import { useState } from 'react';
import { Luggage } from 'lucide-react';
import { SectionCard } from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
import { Progress } from '@/components/ui/progress';
import { cn } from '@/lib/utils';
import { readStored, writeStored } from '@/utils/storage';

/** Ticks are remembered in this browser only; the saved plan is not changed. */
export function PackingChecklist({ planId, items }) {
  const storageKey = `tripmind-packing-${planId}`;
  const [packed, setPacked] = useState(() => readStored('localStorage', storageKey, []).filter((item) => items.includes(item)));

  const toggle = (item) => {
    const next = packed.includes(item) ? packed.filter((other) => other !== item) : [...packed, item];
    setPacked(next);
    writeStored('localStorage', storageKey, next);
  };

  return (
    <SectionCard title="Packing checklist" icon={Luggage} action={<span className="text-sm font-semibold text-muted-foreground" aria-live="polite">{packed.length} of {items.length} packed</span>}>
      <Progress value={items.length ? (packed.length / items.length) * 100 : 0} label="Packing progress" />
      <ul className="mt-3">
        {items.map((item) => {
          const checked = packed.includes(item);
          return (
            <li key={item}>
              <label className="flex min-h-11 cursor-pointer items-center gap-3 rounded-lg px-1 hover:bg-muted">
                <Checkbox checked={checked} onCheckedChange={() => toggle(item)} />
                <span className={cn(checked && 'text-muted-foreground line-through')}>{item}</span>
              </label>
            </li>
          );
        })}
      </ul>
    </SectionCard>
  );
}
