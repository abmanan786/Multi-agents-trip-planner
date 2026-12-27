import { CalendarDays, FolderOpen, Trash2, Users } from 'lucide-react';
import { Link } from 'react-router-dom';
import { DestinationArt } from '@/components/common/DestinationArt';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { PLAN_STATUS } from '@/utils/constants';
import { formatCurrency } from '@/utils/formatCurrency';
import { formatDate, formatTimestamp } from '@/utils/formatDate';
import { humanize, plural } from '@/utils/text';

export function TripCard({ trip, onDelete }) {
  const status = PLAN_STATUS[trip.status] ?? { label: humanize(trip.status), tone: 'neutral' };
  return (
    <Card as="article" className="flex h-full flex-col overflow-hidden">
      <DestinationArt destination={trip.to} className="h-28" />
      <div className="flex flex-1 flex-col p-5">
        <div className="flex flex-wrap gap-2">
          <Badge tone={status.tone}>{status.label}</Badge>
          {trip.within_budget !== null && <Badge tone={trip.within_budget ? 'success' : 'danger'}>{trip.within_budget ? 'Within budget' : 'Over budget'}</Badge>}
        </div>
        <h2 className="mt-3 text-xl font-bold">{trip.title}</h2>
        <p className="mt-1 font-medium">{humanize(trip.from)} to {humanize(trip.to)}</p>
        <ul className="mt-3 grid gap-1.5 text-[0.95rem] text-muted-foreground">
          <li className="flex items-center gap-2"><CalendarDays aria-hidden className="size-4" />{formatDate(trip.start_date)}, {plural(trip.days, 'day')}</li>
          <li className="flex items-center gap-2"><Users aria-hidden className="size-4" />{plural(trip.travelers, 'traveler')}</li>
        </ul>
        <div className="mt-4 mb-5 border-t border-dashed pt-4">
          <p className="text-sm text-muted-foreground">Estimated cost</p>
          <p className="font-display text-xl font-extrabold">{trip.total_cost === null ? 'Not calculated yet' : formatCurrency(trip.total_cost)}</p>
          <p className="mt-1 text-sm text-muted-foreground">Created {formatTimestamp(trip.created_at)}</p>
        </div>
        <div className="mt-auto flex gap-2">
          <Button asChild className="flex-1"><Link to={`/trip/${trip.plan_id}`}><FolderOpen aria-hidden />Open trip</Link></Button>
          <Button variant="outline" size="icon" onClick={() => onDelete(trip)} aria-label={`Delete ${trip.title}`} title="Delete trip" className="text-danger-text hover:border-danger"><Trash2 aria-hidden /></Button>
        </div>
      </div>
    </Card>
  );
}
