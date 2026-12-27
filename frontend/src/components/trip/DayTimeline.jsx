import { BedDouble, Clock, Luggage, MapPin, Sun, Sunrise, Sunset, Ticket } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Card } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { formatCurrency } from '@/utils/formatCurrency';
import { formatDate } from '@/utils/formatDate';
import { humanize } from '@/utils/text';

const SLOTS = [['morning', Sunrise], ['afternoon', Sun], ['evening', Sunset]];
const OTHER_TYPES = {
  travel: { icon: Luggage, label: 'Travel' },
  free_time: { icon: BedDouble, label: 'Free time' },
};

function Activity({ activity }) {
  return (
    <>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <h4 className="text-lg font-bold">{activity.place_name}</h4>
        <Badge tone="primary">{humanize(activity.category)}</Badge>
      </div>
      <ul className="mt-2 flex flex-wrap gap-x-5 gap-y-1.5 text-[0.95rem] text-muted-foreground">
        <li className="flex items-center gap-1.5"><Clock aria-hidden className="size-4" />{activity.start_time} to {activity.end_time} ({activity.estimated_duration_hours} h)</li>
        <li className="flex items-center gap-1.5">
          <Ticket aria-hidden className="size-4" />
          {activity.entry_fee > 0 ? `${formatCurrency(activity.entry_fee)} each, ${formatCurrency(activity.entry_fee_total)} in total` : 'Free entry'}
        </li>
        <li className="flex items-center gap-1.5"><MapPin aria-hidden className="size-4" />{activity.latitude}, {activity.longitude}</li>
      </ul>
    </>
  );
}

function OtherSlot({ activity }) {
  const { icon: Icon, label } = OTHER_TYPES[activity.type] ?? { icon: Clock, label: humanize(activity.type) };
  return (
    <p className="flex items-center gap-2 text-muted-foreground">
      <Icon aria-hidden className="size-4.5" />{activity.place_name || label}
    </p>
  );
}

export function DayTimeline({ day }) {
  return (
    <Card as="article" className="overflow-hidden">
      <header className="flex flex-wrap items-baseline gap-x-3 border-b bg-muted/60 px-5 py-4 sm:px-6">
        <h3 className="text-xl font-extrabold">Day {day.day}</h3>
        <p className="text-muted-foreground">{formatDate(day.date)}</p>
      </header>
      <ol className="px-5 py-6 sm:px-6">
        {SLOTS.map(([slot, Icon], i) => {
          const activity = day[slot];
          const isVisit = activity.type === 'activity';
          return (
            <li key={slot} className="relative flex gap-4 pb-7 last:pb-0">
              {i < SLOTS.length - 1 && <span aria-hidden className="absolute top-11 bottom-1 left-5 border-l-2 border-dashed border-primary/45" />}
              <span className={cn('grid size-10 shrink-0 place-items-center rounded-full', isVisit ? 'bg-primary text-primary-foreground' : 'border-2 border-dashed bg-card text-muted-foreground')}>
                <Icon aria-hidden className="size-5" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold text-muted-foreground">{humanize(slot)}</p>
                {isVisit ? <Activity activity={activity} /> : <OtherSlot activity={activity} />}
              </div>
            </li>
          );
        })}
      </ol>
    </Card>
  );
}
