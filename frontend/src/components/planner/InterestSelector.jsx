import { Check, Compass } from 'lucide-react';
import { INTEREST_ICONS } from '@/utils/constants';
import { humanize } from '@/utils/text';

/** Chips that are real checkboxes. When the maximum is reached, the other chips are disabled. */
export function InterestSelector({ interests, max, value, onChange, onBlur, ref }) {
  const toggle = (interest) =>
    onChange(value.includes(interest) ? value.filter((item) => item !== interest) : [...value, interest]);

  return (
    <div className="flex flex-wrap gap-2.5">
      {interests.map((interest, i) => {
        const checked = value.includes(interest);
        const Icon = checked ? Check : (INTEREST_ICONS[interest] ?? Compass);
        return (
          <label
            key={interest}
            className="flex min-h-11 cursor-pointer items-center gap-2 rounded-full border-2 bg-card px-4 font-medium transition-colors hover:border-primary/60 has-checked:border-primary has-checked:bg-primary has-checked:text-primary-foreground has-disabled:cursor-not-allowed has-disabled:opacity-45 has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-primary"
          >
            <input
              ref={i === 0 ? ref : undefined} type="checkbox" checked={checked} disabled={!checked && value.length >= max}
              onChange={() => toggle(interest)} onBlur={onBlur} className="sr-only"
            />
            <Icon aria-hidden className="size-4.5" />
            {humanize(interest)}
          </label>
        );
      })}
    </div>
  );
}
