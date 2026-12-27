import { LandscapeScene } from '@/components/common/LandscapeScene';
import { PageContainer } from '@/components/common/PageContainer';
import { Card } from '@/components/ui/card';
import { AgentCard } from './AgentCard';
import { OverallProgress } from './OverallProgress';

const CONNECTION_TEXT = {
  live: 'Live updates are on.',
  polling: 'Live updates are not available, so progress is checked every two seconds.',
  retrying: 'Connection to the server was lost. Trying again every two seconds.',
};

/** Planning screen. Everything on it was reported by the backend. */
export function AgentProgress({ plan, events, connection }) {
  const statuses = Object.fromEntries(plan.agents.map((agent) => [agent.name, agent.status]));
  return (
    <>
      <section className="relative overflow-hidden bg-linear-to-b from-(--sky-top) to-(--sky-low)">
        <PageContainer className="relative z-10 pt-10 text-center">
          <h1 className="mx-auto max-w-3xl text-3xl font-extrabold sm:text-[2.6rem] sm:leading-tight">Your AI Travel Team is Planning Your Journey</h1>
          <p className="mx-auto mt-3 max-w-xl text-foreground/80 sm:text-lg">
            Five specialized agents are working together to create your personalized travel experience.
          </p>
        </PageContainer>
        <LandscapeScene progress={plan.progress_percent} statuses={statuses} className="mx-auto -mt-4 max-w-5xl sm:mt-0" />
      </section>
      <PageContainer className="relative z-10 -mt-8">
        <Card className="p-5 sm:p-6">
          <OverallProgress plan={plan} />
          <p role="status" className="mt-3 text-sm text-muted-foreground">{CONNECTION_TEXT[connection]}</p>
        </Card>
        <ul className="mt-5 grid gap-4 md:grid-cols-2">
          {plan.agents.map((agent) => <AgentCard key={agent.name} agent={agent} />)}
          <Card as="li" className="flex flex-col p-4 sm:p-5">
            <h2 className="font-bold">Activity log</h2>
            {events.length ? (
              <ol className="mt-2 grid h-20 content-start gap-1 overflow-y-auto text-sm text-muted-foreground" tabIndex={0} aria-label="Messages from the agents, newest first">
                {events.toReversed().map((event) => <li key={event.id}>{event.message}</li>)}
              </ol>
            ) : <p className="mt-1 text-muted-foreground">Messages from the agents appear here.</p>}
          </Card>
        </ul>
      </PageContainer>
    </>
  );
}
