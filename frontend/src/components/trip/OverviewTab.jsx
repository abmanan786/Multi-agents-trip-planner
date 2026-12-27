import { Info, ListChecks } from 'lucide-react';
import { SampleNotice } from '@/components/common/SampleNotice';
import { Badge } from '@/components/ui/badge';
import { SectionCard } from '@/components/ui/card';
import { AgentIcon } from '@/components/agents/AgentIcon';
import { AGENTS, SAMPLE_NOTICE } from '@/utils/constants';
import { FactList } from './FactList';
import { HotelCard } from './HotelCard';
import { TransportCard } from './TransportCard';

export function OverviewTab({ result }) {
  const live = result.planning_mode === 'live';
  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
      <SampleNotice className="lg:col-span-2">{SAMPLE_NOTICE}</SampleNotice>
      <SectionCard title="Trip summary" className="lg:col-span-2"><p className="max-w-3xl text-lg">{result.summary}</p></SectionCard>
      <TransportCard transport={result.transport} />
      <HotelCard hotel={result.hotel} />
      <SectionCard title="How this plan was made" icon={ListChecks}>
        <FactList facts={[
          ['Planning mode', live ? 'Live (AI model)' : 'Mock (rules, no AI model)'],
          ...(live ? [['Rules used as fallback', result.fallback_used ? 'Yes, for some steps' : 'No']] : []),
          ['Planning time', `${result.generation_seconds.toFixed(1)} seconds`],
        ]} />
        <ul className="mt-5 grid gap-3 border-t pt-5">
          {result.agents.map((agent) => (
            <li key={agent.name} className="flex items-center gap-3">
              <AgentIcon agent={agent.name} className="size-9 rounded-xl" />
              <span className="min-w-0 flex-1">
                <span className="block font-semibold">{AGENTS[agent.name].name}</span>
                <span className="block text-sm text-muted-foreground">{agent.message}</span>
              </span>
              <Badge tone={agent.source === 'ai' ? 'indigo' : 'neutral'}>{agent.source === 'ai' ? 'AI' : 'Rules'}</Badge>
            </li>
          ))}
        </ul>
      </SectionCard>
      <SectionCard title="Assumptions" icon={Info}>
        <ul className="grid list-disc gap-2.5 pl-5 marker:text-primary">
          {result.assumptions.map((item) => <li key={item}>{item}</li>)}
        </ul>
      </SectionCard>
    </div>
  );
}
