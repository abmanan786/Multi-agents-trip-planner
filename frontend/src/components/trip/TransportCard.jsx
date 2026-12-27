import { Route } from 'lucide-react';
import { SectionCard } from '@/components/ui/card';
import { TRANSPORT_ICONS } from '@/utils/constants';
import { formatCurrency } from '@/utils/formatCurrency';
import { formatTripTime } from '@/utils/formatDate';
import { humanize } from '@/utils/text';
import { FactList } from './FactList';

function Leg({ title, from, to, departure, arrival, icon: Icon }) {
  return (
    <div className="rounded-xl bg-muted p-4">
      <p className="text-sm text-muted-foreground">{title}</p>
      <div className="mt-1 flex items-center gap-3 font-display text-lg font-bold">
        {humanize(from)}
        <span aria-hidden className="flex-1 border-t-2 border-dashed border-primary/50" />
        <Icon aria-hidden className="size-5 text-primary-text" />
        <span aria-hidden className="flex-1 border-t-2 border-dashed border-primary/50" />
        <span className="sr-only">to</span>
        {humanize(to)}
      </div>
      <div className="mt-1 flex justify-between gap-4 text-sm">
        <span>{formatTripTime(departure)}</span><span className="text-right">{formatTripTime(arrival)}</span>
      </div>
    </div>
  );
}

export function TransportCard({ transport }) {
  const icon = TRANSPORT_ICONS[transport.mode] ?? Route;
  return (
    <SectionCard title="Transport recommendation" icon={icon}>
      <div className="mb-5 grid gap-3">
        <Leg title="Outbound" from={transport.from} to={transport.to} departure={transport.outbound_departure} arrival={transport.outbound_arrival} icon={icon} />
        <Leg title="Return" from={transport.to} to={transport.from} departure={transport.return_departure} arrival={transport.return_arrival} icon={icon} />
      </div>
      <FactList facts={[
        ['Mode', humanize(transport.mode)],
        ['Travel time, one way', `${transport.estimated_hours} hours`],
        ['Fare per person, one way', formatCurrency(transport.price_per_person)],
        ['Round trip, all travelers', formatCurrency(transport.round_trip_cost)],
      ]} />
    </SectionCard>
  );
}
