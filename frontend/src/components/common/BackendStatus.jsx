import { useEffect, useState } from 'react';
import { cn } from '@/lib/utils';
import { fetchHealth } from '@/services/optionsService';

/** Small line in the footer: is the backend running, and in which mode? */
export function BackendStatus() {
  const [health, setHealth] = useState({ state: 'checking' });

  useEffect(() => {
    let active = true;
    const check = () => fetchHealth().then(
      (data) => active && setHealth({ state: data.status === 'ok' ? 'online' : 'offline', mode: data.llm_mode }),
      () => active && setHealth({ state: 'offline' }),
    );
    check();
    window.addEventListener('focus', check); // checked again when the user returns to this tab
    return () => {
      active = false;
      window.removeEventListener('focus', check);
    };
  }, []);

  const text = {
    checking: 'Checking the planning server',
    offline: 'Planning server is not reachable',
    online: health.mode === 'live' ? 'Planning server is running with live AI' : 'Planning server is running in mock mode (rules, no AI model)',
  }[health.state];

  return (
    <p className="flex items-center gap-2 text-sm text-muted-foreground" aria-live="polite">
      <span aria-hidden className={cn('size-2.5 rounded-full', { checking: 'bg-amber', online: 'bg-success', offline: 'bg-danger' }[health.state])} />
      {text}
    </p>
  );
}
