import { FileWarning, SearchX, TriangleAlert } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { AgentProgress } from '@/components/agents/AgentProgress';
import { ErrorMessage } from '@/components/common/ErrorMessage';
import { PageContainer } from '@/components/common/PageContainer';
import { Skeleton } from '@/components/common/Skeleton';
import { StateMessage } from '@/components/common/StateMessage';
import { PrintReport } from '@/components/trip/PrintReport';
import { TripHeader } from '@/components/trip/TripHeader';
import { TripStats } from '@/components/trip/TripStats';
import { TripTabs } from '@/components/trip/TripTabs';
import { Button } from '@/components/ui/button';
import { usePageTitle } from '@/hooks/usePageTitle';
import { useTripProgress } from '@/hooks/useTripProgress';
import { isCompleteResult } from '@/services/tripService';

const PlanAgain = ({ children }) => <Button asChild><Link to="/plan">{children}</Link></Button>;
const GoHome = () => <Button asChild variant="outline"><Link to="/">Go to home page</Link></Button>;

function LoadingTrip() {
  return (
    <PageContainer className="grid gap-5 pt-10">
      <span role="status" className="sr-only">Loading your trip</span>
      <Skeleton className="h-12 max-w-xl" /><Skeleton className="h-24" />
      <div className="grid gap-4 md:grid-cols-3"><Skeleton className="h-28" /><Skeleton className="h-28" /><Skeleton className="h-28" /></div>
      <Skeleton className="h-80" />
    </PageContainer>
  );
}

function CompletedTrip({ result }) {
  return (
    <>
      <div className="print:hidden">
        <TripHeader result={result} />
        <PageContainer className="-mt-14 grid grid-cols-1 gap-6">
          <TripStats budget={result.budget} />
          <TripTabs result={result} />
        </PageContainer>
      </div>
      <PrintReport result={result} />
    </>
  );
}

export default function TripResult() {
  const { planId } = useParams();
  const { plan, events, error, connection, retry } = useTripProgress(planId);
  usePageTitle(plan?.result?.title ?? (plan ? 'Planning your trip' : 'Trip'));

  if (error) {
    return (
      <PageContainer>
        {error.isNotFound ? (
          <StateMessage icon={SearchX} title="This trip does not exist" text="It may have been deleted, or the link is not complete.">
            <Button asChild><Link to="/my-trips">Open My Trips</Link></Button><GoHome />
          </StateMessage>
        ) : <ErrorMessage title="Your trip could not be loaded" error={error} onRetry={retry}><GoHome /></ErrorMessage>}
      </PageContainer>
    );
  }
  if (!plan) return <LoadingTrip />;
  if (plan.status === 'failed') {
    return (
      <PageContainer role="alert">
        <StateMessage icon={TriangleAlert} tone="danger" title="The plan could not be finished" text={plan.error || 'Something went wrong while the agents were working.'}>
          <PlanAgain>Edit and try again</PlanAgain><GoHome />
        </StateMessage>
      </PageContainer>
    );
  }
  if (plan.status === 'completed') {
    if (isCompleteResult(plan.result)) return <CompletedTrip result={plan.result} />;
    return (
      <PageContainer>
        <StateMessage icon={FileWarning} tone="danger" title="This plan is incomplete" text="The server saved the plan without all its details. Load it again or create a new plan.">
          <Button onClick={retry}>Load again</Button><PlanAgain>Plan a new trip</PlanAgain>
        </StateMessage>
      </PageContainer>
    );
  }
  return <AgentProgress plan={plan} events={events} connection={connection} />;
}
