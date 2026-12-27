import axios from 'axios';

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/+$/, '');

/** The only error type that components see. message is always safe to show. */
export class ApiError extends Error {
  constructor(message, { status = 0, code = 'unknown', fields = [] } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status; // 0 means that no answer arrived
    this.code = code;
    this.fields = fields; // [{ field, message }] from the backend's validation
  }

  get isNotFound() { return this.status === 404; }
  get isOffline() { return this.status === 0; }
}

export const api = axios.create({ baseURL: API_BASE_URL, timeout: 15_000 });

/** Turns every Axios problem into an ApiError with a helpful message. */
function toApiError(error) {
  if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
    return new ApiError('The server took too long to answer. Try again.', { code: 'timeout' });
  }
  if (!error.response) {
    return new ApiError(`Cannot reach the TripMind server at ${API_BASE_URL}. Make sure the backend is running, then try again.`, { code: 'network' });
  }
  const { status, data } = error.response;
  const known = data?.error;
  if (known?.message) {
    return new ApiError(known.message, { status, code: known.code, fields: known.details ?? [] });
  }
  return new ApiError(status >= 500 ? 'The server had a problem. Try again in a moment.' : 'The request could not be completed.', { status });
}

api.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(axios.isCancel(error) ? error : toApiError(error)),
);

/** Protects the UI from an answer that is not what the backend documents. */
export function assertResponse(condition) {
  if (!condition) throw new ApiError('The server sent an unexpected answer. Check that the correct backend is running.', { code: 'invalid_response' });
}
