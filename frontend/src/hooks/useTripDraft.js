import { use } from 'react';
import { TripContext } from '@/context/TripContext';

export const useTripDraft = () => use(TripContext);
