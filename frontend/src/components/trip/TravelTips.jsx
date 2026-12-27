import { Lightbulb } from 'lucide-react';
import { SectionCard } from '@/components/ui/card';

export function TravelTips({ tips }) {
  return (
    <SectionCard title="Travel tips" icon={Lightbulb}>
      <ul className="grid gap-3">
        {tips.map((tip) => <li key={tip} className="rounded-xl bg-muted px-4 py-3">{tip}</li>)}
      </ul>
    </SectionCard>
  );
}
