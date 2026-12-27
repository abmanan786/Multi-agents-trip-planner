import { CircleAlert } from 'lucide-react';

/** Shared look of text inputs, date inputs and dropdowns. */
export const fieldStyles =
  'h-12 w-full rounded-xl border bg-card px-4 text-base text-foreground transition-colors placeholder:text-muted-foreground hover:border-primary/60 aria-invalid:border-danger disabled:opacity-60';

/** Red message under a field. The id connects it to the input for screen readers. */
export function FieldError({ id, message }) {
  if (!message) return null;
  return (
    <p id={id} role="alert" className="mt-2 flex items-start gap-1.5 text-sm font-medium text-danger-text">
      <CircleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />
      {message}
    </p>
  );
}

/** Label + control + hint + error. */
export function Field({ id, label, hint, error, children }) {
  return (
    <div>
      <label htmlFor={id} className="mb-2 block font-semibold">{label}</label>
      {children}
      {hint && !error && <p id={`${id}-hint`} className="mt-2 text-sm text-muted-foreground">{hint}</p>}
      <FieldError id={`${id}-error`} message={error} />
    </div>
  );
}

/** Group version for cards and chips, where one label belongs to many inputs. */
export function FieldGroup({ id, label, hint, error, children }) {
  return (
    <fieldset aria-describedby={error ? `${id}-error` : undefined}>
      <legend className="mb-2 font-semibold">{label}</legend>
      {hint && <p className="-mt-1 mb-3 text-sm text-muted-foreground">{hint}</p>}
      {children}
      <FieldError id={`${id}-error`} message={error} />
    </fieldset>
  );
}
