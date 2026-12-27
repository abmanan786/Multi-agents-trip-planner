import { CircleSlash } from 'lucide-react';
import { Link } from 'react-router-dom';
import { AgentIcon } from '@/components/agents/AgentIcon';
import { PageContainer, PageHeading } from '@/components/common/PageContainer';
import { StepList } from '@/components/common/StepList';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { usePageTitle } from '@/hooks/usePageTitle';
import { AGENTS } from '@/utils/constants';

const PROCESS = [
  { title: 'You enter the trip details', text: 'The backend checks the request and saves it before planning starts.' },
  { title: 'The Coordinator understands the request', text: 'It writes instructions for the specialist agents.' },
  { title: 'The Transport and Hotel Agent selects options', text: 'It may choose only routes and hotels that exist in the sample dataset.' },
  { title: 'The Activities Agent creates the itinerary', text: 'It considers interests, opening hours and the time you really spend at the destination.' },
  { title: 'The Weather Agent adds weather and packing advice', text: 'It uses estimated monthly weather for your dates.' },
  { title: 'Python calculates all expenses', text: 'The AI never does the maths, so the total is always exact.' },
  { title: 'The Budget Agent reviews the budget', text: 'If the plan is too expensive, it asks the other agents for cheaper options.' },
  { title: 'The Coordinator prepares the final plan', text: 'It writes the title and summary, and the plan is saved in My Trips.' },
];

const SAVINGS = [
  { title: 'Hotel downgrade', text: 'Move down one hotel tier.' },
  { title: 'Cheaper transport', text: 'Choose a route with a lower fare and adjust the itinerary to its travel time.' },
  { title: 'Free activities', text: 'Replace expensive paid activities with free ones.' },
  { title: 'Lower food tier', text: 'Plan with a cheaper daily food rate.' },
];

const STACK = [
  ['React', 'User interface'], ['Vite', 'Development and build tool'], ['Tailwind CSS', 'Styling'], ['FastAPI', 'Backend API'],
  ['Python', 'Planning rules and cost calculation'], ['CrewAI', 'Runs the five AI agents in live mode'], ['Gemini / Groq', 'AI model in live mode'],
  ['SQLite', 'Saved trips'], ['Leaflet', 'Interactive map'], ['Recharts', 'Budget chart'],
];

const LIMITS = [
  'Travel information comes from a sample dataset.', 'Prices are estimates in PKR.', 'Hotel availability is not checked in real time.',
  'Transport cannot be booked in real time.', 'There are no online payments.', 'A plan is a suggestion and does not guarantee a booking.',
];

function Section({ title, intro, children }) {
  return (
    <section className="mt-20">
      <h2 className="text-2xl font-extrabold sm:text-3xl">{title}</h2>
      {intro && <p className="mt-3 max-w-2xl text-lg text-muted-foreground">{intro}</p>}
      <div className="mt-8">{children}</div>
    </section>
  );
}

function AgentDetails({ id }) {
  const agent = AGENTS[id];
  return (
    <Card as="li" className="grid gap-5 p-5 sm:p-6 md:grid-cols-[1.1fr_1.3fr_1.3fr]" style={{ borderLeft: `5px solid ${agent.color}` }}>
      <div className="flex items-start gap-4">
        <AgentIcon agent={id} />
        <div><h3 className="text-lg font-bold">{agent.name}</h3><p className="text-muted-foreground">{agent.role}</p></div>
      </div>
      <div>
        <h4 className="font-semibold">Responsibilities</h4>
        <ul className="mt-1.5 list-disc pl-5 text-muted-foreground">{agent.responsibilities.map((item) => <li key={item}>{item}</li>)}</ul>
      </div>
      <dl className="grid content-start gap-3">
        <div><dt className="font-semibold">Receives</dt><dd className="text-muted-foreground">{agent.input}</dd></div>
        <div><dt className="font-semibold">Produces</dt><dd className="text-muted-foreground">{agent.output}</dd></div>
      </dl>
    </Card>
  );
}

export default function HowItWorks() {
  usePageTitle('How it works');
  return (
    <PageContainer className="pt-12">
      <PageHeading title="How TripMind AI Works">
        Your request passes through five agents. They choose from a known dataset, and Python checks every rupee.
      </PageHeading>
      <div className="mt-10 max-w-3xl"><StepList steps={PROCESS} /></div>

      <Section title="Five specialized agents">
        <ul className="grid gap-4">{Object.keys(AGENTS).map((id) => <AgentDetails key={id} id={id} />)}</ul>
      </Section>

      <Section title="Budget optimization" intro="When a plan costs more than your budget, the system saves money in this order. It works in up to three rounds, calculates the cost again after every change and stops as soon as the plan fits. If even the cheapest plan is too expensive, it tells you the minimum budget.">
        <div className="max-w-2xl"><StepList steps={SAVINGS} /></div>
      </Section>

      <Section title="Technology stack">
        <dl className="grid gap-x-10 sm:grid-cols-2">
          {STACK.map(([name, use]) => <div key={name} className="flex justify-between gap-4 border-b py-3"><dt className="font-semibold">{name}</dt><dd className="text-right text-muted-foreground">{use}</dd></div>)}
        </dl>
        <p className="mt-5 max-w-2xl text-muted-foreground">
          The backend has two modes. Live mode uses the CrewAI agents with an AI model. Mock mode follows the same steps with rules, so it works without an AI key. Every plan shows which mode was used.
        </p>
      </Section>

      <Section title="Prototype limitations" intro="TripMind AI is a university prototype.">
        <ul className="grid gap-3 sm:grid-cols-2">
          {LIMITS.map((text) => <li key={text} className="flex items-start gap-3"><CircleSlash aria-hidden className="mt-0.5 size-5 shrink-0 text-amber-text" />{text}</li>)}
        </ul>
        <Button asChild size="lg" className="mt-10"><Link to="/plan">Plan My Trip</Link></Button>
      </Section>
    </PageContainer>
  );
}
