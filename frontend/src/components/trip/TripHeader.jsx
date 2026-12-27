import { CalendarDays, Compass, Download, FolderOpen, MapPin, Users } from 'lucide-react';
import { Link } from 'react-router-dom';
import { PageContainer } from '@/components/common/PageContainer';
import { Button } from '@/components/ui/button';
import { formatDate } from '@/utils/formatDate';
import { humanize, plural } from '@/utils/text';

export function TripHeader({ result }) {
  const { request, days } = result;
  const facts = [
    [MapPin, `${humanize(request.from)} to ${humanize(request.to)}`],
    [CalendarDays, `${formatDate(request.start_date)} to ${formatDate(days.at(-1).date)} (${plural(request.days, 'day')})`],
    [Users, plural(request.travelers, 'traveler')],
    [Compass, `${humanize(request.style)} style`],
  ];
  return (
    <header className="border-b bg-linear-to-b from-(--sky-top) to-(--sky-low)">
      <PageContainer className="pt-10 pb-24">
        <h1 className="max-w-3xl text-3xl font-extrabold sm:text-5xl">{result.title}</h1>
        <ul className="mt-5 flex flex-wrap gap-x-6 gap-y-2.5 font-medium">
          {facts.map(([Icon, text]) => <li key={text} className="flex items-center gap-2"><Icon aria-hidden className="size-4.5 shrink-0 text-primary-text" />{text}</li>)}
        </ul>
        <p className="mt-5 max-w-3xl text-lg text-foreground/85">{result.summary}</p>
        <div className="mt-7 flex flex-wrap gap-3">
          <Button onClick={() => window.print()}><Download aria-hidden />Download PDF</Button>
          <Button asChild variant="outline"><Link to="/my-trips"><FolderOpen aria-hidden />My Trips</Link></Button>
        </div>
      </PageContainer>
    </header>
  );
}
