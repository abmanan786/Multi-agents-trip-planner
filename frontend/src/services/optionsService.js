import { api, assertResponse } from './api';

/** GET /api/options */
export async function fetchOptions() {
  const { data } = await api.get('/api/options');
  assertResponse(
    ['origins', 'destinations', 'interests', 'travel_styles'].every((key) => Array.isArray(data?.[key]))
      && data.days && data.travelers,
  );
  return data;
}

/** GET /health */
export async function fetchHealth() {
  const { data } = await api.get('/health', { timeout: 5_000 });
  assertResponse(data?.status);
  return data;
}
