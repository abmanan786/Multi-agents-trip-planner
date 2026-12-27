import { Hotel, Star } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { SectionCard } from '@/components/ui/card';
import { formatCurrency } from '@/utils/formatCurrency';
import { humanize } from '@/utils/text';
import { FactList } from './FactList';

export function HotelCard({ hotel }) {
  return (
    <SectionCard title="Hotel recommendation" icon={Hotel}>
      <p className="font-display text-xl font-bold">{hotel.name}</p>
      <div className="mt-2 mb-5 flex flex-wrap gap-2">
        <Badge tone="indigo">{humanize(hotel.tier)} tier</Badge>
        <Badge tone="amber" icon={Star}>{hotel.rating} out of 5</Badge>
      </div>
      <FactList facts={[
        ['Price per night, per room', formatCurrency(hotel.price_per_night)],
        ['Nights', hotel.nights],
        ['Rooms', hotel.rooms],
        ['Total hotel cost', formatCurrency(hotel.total_cost)],
        ['Coordinates', `${hotel.latitude}, ${hotel.longitude}`],
      ]} />
    </SectionCard>
  );
}
