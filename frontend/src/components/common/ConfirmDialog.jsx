import { LoaderCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Dialog } from '@/components/ui/dialog';

/** Asks before something that cannot be undone. It cannot be closed while the action runs. */
export function ConfirmDialog({ open, title, description, confirmLabel, busyLabel, cancelLabel, busy, onConfirm, onCancel }) {
  return (
    <Dialog open={open} onOpenChange={(next) => !next && !busy && onCancel()} title={title} description={description}>
      <Button variant="outline" onClick={onCancel} disabled={busy}>{cancelLabel}</Button>
      <Button variant="danger" onClick={onConfirm} disabled={busy}>
        {busy && <LoaderCircle aria-hidden className="animate-spin" />}
        {busy ? busyLabel : confirmLabel}
      </Button>
    </Dialog>
  );
}
