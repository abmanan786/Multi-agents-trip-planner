import { RefreshCw, ServerCrash, WifiOff } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { StateMessage } from './StateMessage';

/** Full error state for a failed request, with a working retry button. */
export function ErrorMessage({ title, error, onRetry, children }) {
  return (
    <div role="alert">
      <StateMessage icon={error.isOffline ? WifiOff : ServerCrash} tone="danger" title={title} text={error.message}>
        {onRetry && <Button onClick={onRetry}><RefreshCw aria-hidden />Try again</Button>}
        {children}
      </StateMessage>
    </div>
  );
}
