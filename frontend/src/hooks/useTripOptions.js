import { useCallback, useEffect, useState } from 'react';
import { fetchOptions } from '@/services/optionsService';

// Options do not change while the backend runs, so one successful answer is reused.
let cached = null;

/** Allowed cities, interests, styles and limits from the backend. */
export function useTripOptions() {
  const [state, setState] = useState({ options: cached, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (cached) return undefined;
    let active = true;
    fetchOptions().then(
      (options) => {
        cached = options;
        if (active) setState({ options, error: null });
      },
      (error) => active && setState({ options: null, error }),
    );
    return () => { active = false; };
  }, [attempt]);

  const retry = useCallback(() => {
    setState({ options: null, error: null });
    setAttempt((n) => n + 1);
  }, []);

  return { ...state, loading: !state.options && !state.error, retry };
}
