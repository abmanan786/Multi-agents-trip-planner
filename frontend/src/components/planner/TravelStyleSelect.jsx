import { Compass } from 'lucide-react';
import { STYLE_ICONS, STYLE_TEXT } from '@/utils/constants';
import { humanize } from '@/utils/text';

/** Three cards that are real radio buttons, so arrow keys and screen readers work. */
export function TravelStyleSelect({ styles, value, onChange, onBlur, ref }) {
  return (
    <div className="grid gap-3 sm:grid-cols-3">
      {styles.map((style, i) => {
        const Icon = STYLE_ICONS[style] ?? Compass;
        return (
          <label key={style} className="group relative cursor-pointer rounded-card border-2 bg-card p-4 transition-colors hover:border-primary/60 has-checked:border-primary has-checked:bg-primary/8 has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-primary">
            <input
              ref={i === 0 ? ref : undefined} type="radio" name="style" value={style} checked={value === style}
              onChange={() => onChange(style)} onBlur={onBlur} className="sr-only"
            />
            <Icon aria-hidden className="size-6 text-muted-foreground group-has-checked:text-primary-text" />
            <span className="mt-3 block font-display font-bold">{humanize(style)}</span>
            <span className="mt-1 block text-sm text-muted-foreground">{STYLE_TEXT[style]}</span>
          </label>
        );
      })}
    </div>
  );
}
