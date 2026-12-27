import { Logo } from '@/components/common/Logo';
import { SAMPLE_NOTICE, WEATHER_SOURCES } from '@/utils/constants';
import { formatCurrency } from '@/utils/formatCurrency';
import { formatDate, formatShortDate, formatTimestamp, formatTripTime } from '@/utils/formatDate';
import { humanize, plural } from '@/utils/text';
import { BudgetBreakdown } from './BudgetBreakdown';
import { FactList } from './FactList';

function Section({ title, children, keep = false }) {
  return (
    <section className={`mt-7 ${keep ? 'print-keep' : ''}`}>
      <h2 className="print-heading mb-3 border-b-2 border-primary pb-1.5 text-lg font-extrabold">{title}</h2>
      {children}
    </section>
  );
}

function slotText(activity) {
  if (activity.type !== 'activity') return activity.place_name;
  const fee = activity.entry_fee > 0 ? `${formatCurrency(activity.entry_fee_total)} entry for all travelers` : 'free entry';
  return `${activity.place_name} (${humanize(activity.category)}), ${activity.start_time} to ${activity.end_time}, ${fee}`;
}

/** Paper version of the plan: hidden on screen, the only visible part when printing. */
export function PrintReport({ result }) {
  const { request, hotel, transport, budget, weather, days } = result;
  return (
    <article className="hidden print:block">
      <header className="flex items-start justify-between border-b pb-4">
        <Logo />
        <p className="text-right text-sm text-muted-foreground">Travel plan<br />Created {formatTimestamp(result.created_at)}</p>
      </header>
      <h1 className="mt-5 text-2xl font-extrabold">{result.title}</h1>
      <p className="mt-1 font-semibold">
        {humanize(request.from)} to {humanize(request.to)}, {formatDate(request.start_date)} to {formatDate(days.at(-1).date)}
      </p>
      <p>{plural(request.days, 'day')}, {plural(request.travelers, 'traveler')}, {humanize(request.style)} style, interests: {request.interests.join(', ')}</p>
      <p className="mt-3">{result.summary}</p>
      <p className="mt-3 rounded-lg bg-muted px-3 py-2 text-sm"><strong>Sample data:</strong> {SAMPLE_NOTICE} This is not a booking.</p>

      <Section title="Transport and hotel" keep>
        <div className="grid grid-cols-2 gap-8">
          <FactList facts={[
            ['Transport', humanize(transport.mode)], ['Outbound departure', formatTripTime(transport.outbound_departure)],
            ['Outbound arrival', formatTripTime(transport.outbound_arrival)], ['Return departure', formatTripTime(transport.return_departure)],
            ['Return arrival', formatTripTime(transport.return_arrival)], ['Fare per person, one way', formatCurrency(transport.price_per_person)],
          ]} />
          <FactList facts={[
            ['Hotel', hotel.name], ['Tier and rating', `${humanize(hotel.tier)}, ${hotel.rating} of 5`],
            ['Stay', `${plural(hotel.nights, 'night')}, ${plural(hotel.rooms, 'room')}`], ['Price per night', formatCurrency(hotel.price_per_night)],
            ['Total hotel cost', formatCurrency(hotel.total_cost)],
          ]} />
        </div>
      </Section>

      <Section title="Day-by-day itinerary">
        {days.map((day) => (
          <div key={day.day} className="print-keep mb-3 rounded-lg border p-3">
            <h3 className="font-bold">Day {day.day}, {formatDate(day.date)}</h3>
            <dl className="mt-1.5 grid grid-cols-[6rem_1fr] gap-y-1">
              {['morning', 'afternoon', 'evening'].map((slot) => (
                <div key={slot} className="contents"><dt className="text-muted-foreground">{humanize(slot)}</dt><dd>{slotText(day[slot])}</dd></div>
              ))}
            </dl>
          </div>
        ))}
      </Section>

      <Section title="Budget" keep>
        <BudgetBreakdown budget={budget} />
        <p className="mt-3">
          <strong className={budget.within_budget ? 'text-success-text' : 'text-danger-text'}>{budget.within_budget ? 'Within budget.' : 'Over budget.'}</strong>{' '}
          Your budget: {formatCurrency(budget.budget)}. Cost per person: {formatCurrency(budget.cost_per_person)}. {budget.explanation}
        </p>
      </Section>

      <Section title="Locations" keep>
        <ul className="columns-2 gap-8 text-sm">
          {result.map_points.map((p) => <li key={p.id}>{p.name} ({p.latitude}, {p.longitude})</li>)}
        </ul>
      </Section>

      <Section title="Weather" keep>
        <p>{weather.summary}</p>
        <table className="mt-3 w-full text-left">
          <thead><tr className="border-b text-sm text-muted-foreground">{['Date', 'Low / high', 'Rain chance', 'Condition'].map((h) => <th key={h} className="py-1 font-semibold">{h}</th>)}</tr></thead>
          <tbody>
            {weather.daily.map((d) => (
              <tr key={d.date} className="border-b"><td className="py-1">{formatShortDate(d.date)}</td><td>{d.min_temp_c} / {d.max_temp_c} °C</td><td>{d.rain_chance_percent}%</td><td>{d.condition}</td></tr>
            ))}
          </tbody>
        </table>
        <p className="mt-2 text-sm text-muted-foreground">Source: {WEATHER_SOURCES[weather.source] ?? weather.source} (estimated).</p>
      </Section>

      <Section title="Packing checklist" keep>
        <ul className="columns-2 gap-8">
          {result.packing_list.map((item) => <li key={item} className="flex items-center gap-2 py-0.5"><span className="size-3.5 shrink-0 rounded-sm border-2 border-muted-foreground" />{item}</li>)}
        </ul>
      </Section>

      <Section title="Travel tips" keep>
        <ul className="list-disc pl-5">{result.travel_tips.map((tip) => <li key={tip}>{tip}</li>)}</ul>
      </Section>
    </article>
  );
}
