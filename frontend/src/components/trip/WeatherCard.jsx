import { Cloud, CloudRain, CloudSun, Droplets, Snowflake, Sun, Umbrella } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { formatDate } from '@/utils/formatDate';

/** Words in the backend's condition text and their icon. The first match is used. */
const ICONS = [[/snow/i, Snowflake], [/rain/i, CloudRain], [/shower/i, CloudSun], [/hot|clear|dry/i, Sun], [/./, Cloud]];

function WeatherIcon({ condition, ...props }) {
  const [, Icon] = ICONS.find(([pattern]) => pattern.test(condition)) ?? [null, Cloud];
  return <Icon aria-hidden {...props} />;
}

export function WeatherCard({ day }) {
  return (
    <Card as="li" className="p-5">
      <div className="flex items-start justify-between gap-3">
        <p className="font-semibold">{formatDate(day.date)}</p>
        <WeatherIcon condition={day.condition} className="size-8 shrink-0 text-amber" strokeWidth={1.8} />
      </div>
      <p className="mt-2 font-display text-2xl font-extrabold">{day.max_temp_c}°C <span className="text-lg font-semibold text-muted-foreground"><span className="sr-only">highest, </span>/ {day.min_temp_c}°C<span className="sr-only"> lowest</span></span></p>
      <p className="mt-1 text-muted-foreground">{day.condition}</p>
      <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-sm">
        <li className="flex items-center gap-1.5"><Umbrella aria-hidden className="size-4 text-primary-text" />{day.rain_chance_percent}% chance of rain</li>
        <li className="flex items-center gap-1.5"><Droplets aria-hidden className="size-4 text-primary-text" />{day.rainfall_mm} mm</li>
      </ul>
    </Card>
  );
}
