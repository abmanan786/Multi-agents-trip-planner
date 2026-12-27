import { createContext, useCallback, useMemo, useState } from 'react';
import { readStored, writeStored } from '@/utils/storage';

export const TripContext = createContext(null);
const STORAGE_KEY = 'tripmind-draft';

/**
 * Remembers the trip form while the user moves between pages: an example trip chosen on
 * the home page, or the last request when planning failed. It is kept for this browser tab only.
 */
export function TripProvider({ children }) {
  const [draft, setDraftState] = useState(() => readStored('sessionStorage', STORAGE_KEY, null));

  const setDraft = useCallback((values) => {
    setDraftState(values);
    writeStored('sessionStorage', STORAGE_KEY, values);
  }, []);

  const value = useMemo(() => ({ draft, setDraft }), [draft, setDraft]);
  return <TripContext value={value}>{children}</TripContext>;
}
