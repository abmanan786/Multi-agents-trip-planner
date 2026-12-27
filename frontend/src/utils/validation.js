import { z } from 'zod';
import { todayInPakistan } from './formatDate';

/** Builds the form rules from GET /api/options, so limits are never written twice. */
export function buildTripSchema(options) {
  const { days, travelers, max_interests: maxInterests } = options;
  const wholeNumber = (label, { min, max }) =>
    z.number({ error: `Enter the number of ${label}` }).int(`Enter a whole number of ${label}`)
      .min(min, `The minimum number of ${label} is ${min}`).max(max, `The maximum number of ${label} is ${max}`);

  return z.object({
    from: z.string().min(1, 'Choose a starting city'),
    to: z.string().min(1, 'Choose a destination'),
    start_date: z.string().min(1, 'Choose a start date')
      .refine((value) => !value || value >= todayInPakistan(), 'Start date cannot be in the past'),
    days: wholeNumber('days', days),
    travelers: wholeNumber('travelers', travelers),
    budget: z.number({ error: 'Enter your total budget' }).positive('Budget must be more than zero')
      .max(100_000_000, 'Budget cannot be more than PKR 100,000,000'),
    style: z.string().min(1, 'Choose a travel style'),
    interests: z.array(z.string()).min(1, 'Choose at least one interest')
      .max(maxInterests, `Choose up to ${maxInterests} interests`),
  }).refine((trip) => !trip.from || trip.from !== trip.to, {
    path: ['to'], message: 'Destination must be different from the starting city',
    // Show this together with other errors, not only when everything else is valid.
    when: ({ value }) => Boolean(value?.from && value?.to),
  });
}
