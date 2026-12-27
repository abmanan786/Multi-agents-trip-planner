import { useNavigate } from 'react-router-dom';
import { MapPinOff } from 'lucide-react';
import { ErrorMessage } from '@/components/common/ErrorMessage';
import { PageContainer, PageHeading } from '@/components/common/PageContainer';
import { SampleNotice } from '@/components/common/SampleNotice';
import { Skeleton } from '@/components/common/Skeleton';
import { StateMessage } from '@/components/common/StateMessage';
import { TripForm } from '@/components/planner/TripForm';
import { Button } from '@/components/ui/button';
import { usePageTitle } from '@/hooks/usePageTitle';
import { useTripDraft } from '@/hooks/useTripDraft';
import { useTripOptions } from '@/hooks/useTripOptions';
import { createTrip } from '@/services/tripService';
import { SAMPLE_NOTICE } from '@/utils/constants';

function FormSkeleton() {
  return (
    <div role="status" aria-label="Loading the form" className="grid gap-6 rounded-card border bg-card p-5 sm:grid-cols-2 sm:p-8">
      {Array.from({ length: 6 }, (_, i) => <Skeleton key={i} className="h-20" />)}
      <Skeleton className="h-36 sm:col-span-2" />
      <Skeleton className="h-24 sm:col-span-2" />
    </div>
  );
}

export default function PlanTrip() {
  usePageTitle('Plan a trip');
  const { options, loading, error, retry } = useTripOptions();
  const { draft, setDraft } = useTripDraft();
  const navigate = useNavigate();

  async function submit(values) {
    setDraft(values); // kept, so the form is still filled if planning fails
    const { plan_id: planId } = await createTrip(values);
    navigate(`/trip/${planId}`);
  }

  return (
    <PageContainer className="max-w-4xl pt-12">
      <PageHeading title="Let's Plan Your Next Adventure">
        Tell us about your journey and our AI agents will prepare a personalized travel plan.
      </PageHeading>
      <div className="mt-8">
        {loading && <FormSkeleton />}
        {error && <ErrorMessage title="The trip form could not be loaded" error={error} onRetry={retry} />}
        {options && (options.destinations.length && options.origins.length ? (
          <>
            <TripForm options={options} draft={draft} onSubmit={submit} />
            <SampleNotice className="mt-5">{SAMPLE_NOTICE} No booking or payment is made.</SampleNotice>
          </>
        ) : (
          <StateMessage icon={MapPinOff} title="No destinations available" text="The planning server has no destinations at the moment. Check the backend data, then load the form again.">
            <Button onClick={() => window.location.reload()}>Load again</Button>
          </StateMessage>
        ))}
      </div>
    </PageContainer>
  );
}
