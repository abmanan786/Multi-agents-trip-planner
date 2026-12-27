import { useMemo, useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { CircleAlert, LoaderCircle } from 'lucide-react';
import { Controller, useForm, useWatch } from 'react-hook-form';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Field, FieldGroup, fieldStyles } from '@/components/ui/field';
import { Select } from '@/components/ui/select';
import { todayInPakistan } from '@/utils/formatDate';
import { buildTripSchema } from '@/utils/validation';
import { BudgetInput } from './BudgetInput';
import { InterestSelector } from './InterestSelector';
import { NumberStepper } from './NumberStepper';
import { TravelStyleSelect } from './TravelStyleSelect';

const FIELDS = ['from', 'to', 'start_date', 'days', 'travelers', 'budget', 'style', 'interests'];

/** Uses the remembered values, but only those that the backend still offers. */
function startValues(options, draft) {
  const known = (list, value) => (list.includes(value) ? value : '');
  return {
    from: known(options.origins.map((c) => c.name), draft?.from),
    to: known(options.destinations.map((c) => c.name), draft?.to),
    start_date: draft?.start_date >= todayInPakistan() ? draft.start_date : '',
    days: draft?.days ?? Math.max(options.days.min, 3),
    travelers: draft?.travelers ?? Math.max(options.travelers.min, 2),
    budget: draft?.budget,
    style: known(options.travel_styles, draft?.style) || known(options.travel_styles, 'balanced'),
    interests: (draft?.interests ?? []).filter((item) => options.interests.includes(item)),
  };
}

/** onSubmit(values) returns a promise and rejects with an ApiError. */
export function TripForm({ options, draft, onSubmit }) {
  const [formError, setFormError] = useState('');
  const resolver = useMemo(() => zodResolver(buildTripSchema(options)), [options]);
  const { control, register, handleSubmit, setError, formState: { errors, isSubmitting } } = useForm({
    resolver, defaultValues: startValues(options, draft), mode: 'onTouched',
  });
  const [from, to] = useWatch({ control, name: ['from', 'to'] });

  const submit = handleSubmit(async (values) => {
    setFormError('');
    try {
      await onSubmit(values);
    } catch (error) {
      // The backend checks everything again; its messages appear beside the same fields.
      const known = (error.fields ?? []).filter((item) => FIELDS.includes(item.field));
      known.forEach((item, i) => setError(item.field, { type: 'server', message: item.message }, { shouldFocus: i === 0 }));
      const other = (error.fields ?? []).filter((item) => !FIELDS.includes(item.field)).map((item) => item.message);
      setFormError([error.message, ...other].join('. ').replaceAll('..', '.'));
    }
  });

  /** Common props that connect a control with its label, hint and error message. */
  const connect = (name) => ({
    id: name, invalid: Boolean(errors[name]),
    describedBy: errors[name] ? `${name}-error` : undefined,
  });
  const cityOptions = (cities, other) => cities.map((c) => ({ value: c.name, label: c.name, disabled: c.name === other }));

  return (
    <Card as="form" onSubmit={submit} noValidate aria-label="Trip details" className="p-5 sm:p-8">
      <div className="grid gap-x-5 gap-y-6 sm:grid-cols-2">
        <Field id="from" label="Starting city" error={errors.from?.message}>
          <Controller control={control} name="from" render={({ field }) => (
            <Select {...field} {...connect('from')} options={cityOptions(options.origins, to)} placeholder="Choose a city" />
          )} />
        </Field>
        <Field id="to" label="Destination" error={errors.to?.message}>
          <Controller control={control} name="to" render={({ field }) => (
            <Select {...field} {...connect('to')} options={cityOptions(options.destinations, from)} placeholder="Choose a destination" />
          )} />
        </Field>
        <Field id="start_date" label="Start date" error={errors.start_date?.message}>
          <input
            {...register('start_date')} id="start_date" type="date" min={todayInPakistan()} className={fieldStyles}
            aria-invalid={Boolean(errors.start_date) || undefined} aria-describedby={errors.start_date ? 'start_date-error' : undefined}
          />
        </Field>
        <Field id="budget" label="Total budget" hint="For all travelers together, in Pakistani rupees." error={errors.budget?.message}>
          <Controller control={control} name="budget" render={({ field }) => (
            <BudgetInput {...field} {...connect('budget')} describedBy={errors.budget ? 'budget-error' : 'budget-hint'} />
          )} />
        </Field>
        <Field id="days" label="Number of days" error={errors.days?.message}>
          <Controller control={control} name="days" render={({ field }) => (
            <NumberStepper {...field} {...connect('days')} {...options.days} unit="days" />
          )} />
        </Field>
        <Field id="travelers" label="Number of travelers" error={errors.travelers?.message}>
          <Controller control={control} name="travelers" render={({ field }) => (
            <NumberStepper {...field} {...connect('travelers')} {...options.travelers} unit="travelers" />
          )} />
        </Field>
        <div className="sm:col-span-2">
          <FieldGroup id="style" label="Travel style" error={errors.style?.message}>
            <Controller control={control} name="style" render={({ field }) => (
              <TravelStyleSelect {...field} styles={options.travel_styles} />
            )} />
          </FieldGroup>
        </div>
        <div className="sm:col-span-2">
          <FieldGroup id="interests" label="Interests" hint={`Choose 1 to ${options.max_interests}.`} error={errors.interests?.message}>
            <Controller control={control} name="interests" render={({ field }) => (
              <InterestSelector {...field} interests={options.interests} max={options.max_interests} />
            )} />
          </FieldGroup>
        </div>
      </div>

      {formError && (
        <p role="alert" className="mt-7 flex items-start gap-2.5 rounded-xl bg-danger/10 px-4 py-3 font-medium text-danger-text">
          <CircleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />{formError}
        </p>
      )}
      <Button type="submit" size="lg" className="mt-7 w-full" disabled={isSubmitting}>
        {isSubmitting && <LoaderCircle aria-hidden className="animate-spin" />}
        {isSubmitting ? 'Sending your request' : 'Create My Plan'}
      </Button>
    </Card>
  );
}
