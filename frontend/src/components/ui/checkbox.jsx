import * as CheckboxPrimitive from '@radix-ui/react-checkbox';
import { Check } from 'lucide-react';

export function Checkbox(props) {
  return (
    <CheckboxPrimitive.Root
      className="grid size-5.5 shrink-0 place-items-center rounded-md border-2 border-muted-foreground/50 bg-card transition-colors data-[state=checked]:border-primary data-[state=checked]:bg-primary"
      {...props}
    >
      <CheckboxPrimitive.Indicator>
        <Check aria-hidden className="size-4 text-primary-foreground" strokeWidth={3.5} />
      </CheckboxPrimitive.Indicator>
    </CheckboxPrimitive.Root>
  );
}
