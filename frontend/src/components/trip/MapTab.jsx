import { BedDouble, MapPin } from 'lucide-react';
import { SectionCard } from '@/components/ui/card';
import { TripMap } from './TripMap';

export default function MapTab({ points }) {
  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-[2fr_1fr]">
      <TripMap points={points} />
      <SectionCard title="On this map" icon={MapPin}>
        <ul className="grid gap-3">
          {points.map((point) => {
            const hotel = point.type === 'hotel';
            const Icon = hotel ? BedDouble : MapPin;
            return (
              <li key={point.id} className="flex items-center gap-3">
                <span className={`grid size-8 shrink-0 place-items-center rounded-full text-white ${hotel ? 'bg-indigo' : 'bg-[#0D9488]'}`}><Icon aria-hidden className="size-4" /></span>
                <span>{point.name}</span>
              </li>
            );
          })}
        </ul>
        <p className="mt-5 text-sm text-muted-foreground">Positions are approximate. The map pictures need an internet connection.</p>
      </SectionCard>
    </div>
  );
}
