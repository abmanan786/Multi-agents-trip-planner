import { useCallback, useEffect, useReducer } from 'react';
import { openProgressStream } from '@/services/progressService';
import { fetchTrip } from '@/services/tripService';

const POLL_MS = 2_000;
const isActive = (plan) => plan.status === 'pending' || plan.status === 'running';

const INITIAL = {
  plan: null, // latest answer of GET /api/plans/{id}: the only source for status, stage and agents
  events: [], // messages from the stream, shown as an activity log
  error: null, // the plan could not be loaded at all
  connection: 'loading', // loading | live | polling | retrying | finished
};

function reducer(state, action) {
  switch (action.type) {
    case 'reset':
      return INITIAL;
    case 'plan':
      return {
        ...state, plan: action.plan, error: null,
        connection: isActive(action.plan) ? action.connection : 'finished',
      };
    case 'event':
      return state.events.some((e) => e.id === action.event.id)
        ? state
        : { ...state, events: [...state.events, action.event] };
    case 'error':
      // During planning a short network problem keeps the last known progress on screen.
      return state.plan && !action.error.isNotFound
        ? { ...state, connection: 'retrying' }
        : { ...state, plan: null, error: action.error };
    default:
      return state;
  }
}

/**
 * Follows one plan until it is finished.
 *
 * 1. Load the plan. If it is already finished, nothing else is opened.
 * 2. Otherwise open the SSE stream. Each event triggers one reload of the plan, so the
 *    screen always shows what the backend has confirmed.
 * 3. If the stream breaks, it is closed and the plan is polled every two seconds instead.
 */
export function useTripProgress(planId) {
  const [state, dispatch] = useReducer(reducer, INITIAL);
  const [attempt, retryNow] = useReducer((n) => n + 1, 0);

  useEffect(() => {
    const abort = new AbortController();
    let closeStream = null;
    let timer = null;
    let loading = false;
    let reloadAgain = false;
    let mode = 'live';
    let streamEnded = false;
    dispatch({ type: 'reset' });

    async function load() {
      if (loading) { // events can arrive faster than answers: remember to load once more
        reloadAgain = true;
        return null;
      }
      loading = true;
      let result;
      try {
        do {
          reloadAgain = false;
          result = await fetchTrip(planId, abort.signal);
          if (abort.signal.aborted) return null;
          dispatch({ type: 'plan', plan: result, connection: mode });
        } while (reloadAgain);
      } catch (error) {
        if (abort.signal.aborted) return null;
        dispatch({ type: 'error', error });
        result = error.isNotFound ? { status: 'gone' } : null;
        // The stream is already over, so no further event would load the final plan.
        if (!result && streamEnded) queueMicrotask(startPolling);
      } finally {
        loading = false;
      }
      return result;
    }

    async function poll() {
      const plan = await load();
      // null means a temporary problem, so polling continues.
      if (!abort.signal.aborted && (!plan || isActive(plan))) timer = setTimeout(poll, POLL_MS);
    }

    function startPolling() {
      if (abort.signal.aborted || mode === 'polling') return;
      mode = 'polling';
      poll();
    }

    function onEvent(event) {
      streamEnded = event.event_type === 'plan_completed' || event.event_type === 'plan_failed';
      dispatch({ type: 'event', event });
      load();
    }

    load().then((plan) => {
      if (abort.signal.aborted || !plan || !isActive(plan)) return;
      if (typeof EventSource === 'undefined') startPolling();
      else closeStream = openProgressStream(planId, { onEvent, onError: startPolling });
    });

    return () => {
      abort.abort();
      closeStream?.();
      clearTimeout(timer);
    };
  }, [planId, attempt]);

  return { ...state, retry: useCallback(() => retryNow(), []) };
}
