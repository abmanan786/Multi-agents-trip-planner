import { Bot, CalendarDays, CloudSun, History, Map, Wallet } from 'lucide-react';
import { PageContainer } from '@/components/common/PageContainer';

const FEATURES = [
  { icon: Bot, title: 'Multi-Agent AI Planning', text: 'Five agents each handle one part of the trip and share their results.' },
  { icon: Wallet, title: 'Smart Budget Optimization', text: 'If the plan costs too much, the agents look for cheaper options in up to three rounds.' },
  { icon: CalendarDays, title: 'Personalized Itinerary', text: 'Morning, afternoon and evening plans that follow your interests and opening hours.' },
  { icon: Map, title: 'Interactive Travel Map', text: 'See your hotel and every place you will visit on one map.' },
  { icon: CloudSun, title: 'Weather and Packing Tips', text: 'Estimated weather for each day and a checklist you can tick off.' },
  { icon: History, title: 'Saved Trip History', text: 'Every plan is saved, so you can open it again or delete it later.' },
];

export function Features() {
  return (
    <section aria-labelledby="features-title">
      <PageContainer className="py-24">
        <p className="mb-3 text-sm font-bold uppercase tracking-[0.18em] text-primary-text">Everything, considered</p>
        <h2 id="features-title" className="max-w-xl text-4xl font-extrabold sm:text-5xl">One form gives you the complete plan</h2>
        <ul className="mt-10 grid gap-x-10 gap-y-9 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <li key={title} className="border-t-2 border-primary/50 pt-5">
              <Icon aria-hidden className="size-7 text-primary-text" strokeWidth={1.8} />
              <h3 className="mt-4 text-lg font-bold">{title}</h3>
              <p className="mt-1.5 text-muted-foreground">{text}</p>
            </li>
          ))}
        </ul>
      </PageContainer>
    </section>
  );
}
