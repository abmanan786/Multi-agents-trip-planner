import { useEffect } from 'react';

/** Browser tab title. It is also the suggested file name when a plan is saved as PDF. */
export function usePageTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} | TripMind AI` : 'TripMind AI: plan your trip with AI agents';
  }, [title]);
}
