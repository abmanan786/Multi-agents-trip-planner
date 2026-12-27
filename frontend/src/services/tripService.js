import { api, assertResponse } from './api';

/** POST /api/plan. Returns { plan_id, status, message }. */
export async function createTrip(trip) {
  const { data } = await api.post('/api/plan', trip);
  assertResponse(data?.plan_id);
  return data;
}

/** GET /api/plans/{id}. The finished plan is inside data.result. */
export async function fetchTrip(planId, signal) {
  const { data } = await api.get(`/api/plans/${encodeURIComponent(planId)}`, { signal });
  assertResponse(data?.status && Array.isArray(data.agents));
  return data;
}

/** GET /api/plans */
export async function fetchTrips() {
  const { data } = await api.get('/api/plans');
  assertResponse(Array.isArray(data));
  return data;
}

/** DELETE /api/plans/{id} */
export async function deleteTrip(planId) {
  const { data } = await api.delete(`/api/plans/${encodeURIComponent(planId)}`);
  return data;
}

/** True when a completed plan has every section that the result page shows. */
export function isCompleteResult(result) {
  return Boolean(
    result?.title && result.request && result.hotel && result.transport && result.budget && result.weather?.daily
    && ['days', 'packing_list', 'travel_tips', 'map_points', 'assumptions'].every((key) => Array.isArray(result[key])),
  );
}
