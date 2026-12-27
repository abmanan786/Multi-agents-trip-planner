import { DayTimeline } from './DayTimeline';

export function ItineraryTab({ days }) {
  return <div className="mx-auto grid max-w-3xl grid-cols-1 gap-5">{days.map((day) => <DayTimeline key={day.day} day={day} />)}</div>;
}
