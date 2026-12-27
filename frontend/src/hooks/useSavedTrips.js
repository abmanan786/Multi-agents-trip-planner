import { useCallback, useEffect, useState } from 'react';
import { deleteTrip, fetchTrips } from '@/services/tripService';

/** The saved trips list with refresh and delete. */
export function useSavedTrips() {
  const [trips, setTrips] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => fetchTrips().then(
    (list) => { setTrips(list); setError(null); },
    (problem) => setError(problem),
  ).finally(() => setLoading(false)), []);

  useEffect(() => { load(); }, [load]);

  const refresh = useCallback(() => {
    setLoading(true);
    return load();
  }, [load]);

  const remove = useCallback(async (planId) => {
    try {
      await deleteTrip(planId);
    } catch (problem) {
      if (!problem.isNotFound) throw problem; // already deleted elsewhere is fine
    }
    setTrips((list) => list.filter((trip) => trip.plan_id !== planId));
  }, []);

  return { trips, error, loading, refresh, remove };
}
