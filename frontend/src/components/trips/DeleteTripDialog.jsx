import { useState } from 'react';
import { toast } from 'sonner';
import { ConfirmDialog } from '@/components/common/ConfirmDialog';

/** trip: the trip to delete, or null when the dialog is closed. */
export function DeleteTripDialog({ trip, onDelete, onClose }) {
  const [busy, setBusy] = useState(false);

  async function confirm() {
    setBusy(true);
    try {
      await onDelete(trip.plan_id);
      toast.success('Trip deleted');
      onClose();
    } catch (error) {
      toast.error(`The trip was not deleted. ${error.message}`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <ConfirmDialog
      open={Boolean(trip)} busy={busy} title="Delete this trip?"
      description={trip ? `"${trip.title}" will be removed from your saved trips. This cannot be undone.` : ''}
      confirmLabel="Delete trip" busyLabel="Deleting" cancelLabel="Keep trip" onConfirm={confirm} onCancel={onClose}
    />
  );
}
