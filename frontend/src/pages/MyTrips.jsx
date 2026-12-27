import { useState } from 'react';
import { Luggage, RefreshCw } from 'lucide-react';
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import { ErrorMessage } from '@/components/common/ErrorMessage';
import { PageContainer, PageHeading } from '@/components/common/PageContainer';
import { StateMessage } from '@/components/common/StateMessage';
import { DeleteTripDialog } from '@/components/trips/DeleteTripDialog';
import { TripList, TripListSkeleton } from '@/components/trips/TripList';
import { Button } from '@/components/ui/button';
import { usePageTitle } from '@/hooks/usePageTitle';
import { useSavedTrips } from '@/hooks/useSavedTrips';

export default function MyTrips() {
  usePageTitle('My trips');
  const { trips, error, loading, refresh, remove } = useSavedTrips();
  const [toDelete, setToDelete] = useState(null);

  let content;
  if (error) content = <ErrorMessage title="Saved trips could not be loaded" error={error} onRetry={refresh} />;
  else if (!trips) content = <TripListSkeleton />;
  else if (!trips.length) {
    content = (
      <StateMessage icon={Luggage} title="No saved trips yet" text="Every plan you create is saved here automatically.">
        <Button asChild><Link to="/plan">Plan My Trip</Link></Button>
      </StateMessage>
    );
  } else content = <TripList trips={trips} onDelete={setToDelete} />;

  return (
    <PageContainer className="pt-12">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <PageHeading title="My Trips">Open a saved plan again or remove the ones you no longer need.</PageHeading>
        <Button variant="outline" onClick={() => refresh().then(() => toast('List refreshed'))} disabled={loading}>
          <RefreshCw aria-hidden className={loading ? 'animate-spin' : ''} />Refresh
        </Button>
      </div>
      {content}
      <DeleteTripDialog trip={toDelete} onDelete={remove} onClose={() => setToDelete(null)} />
    </PageContainer>
  );
}
