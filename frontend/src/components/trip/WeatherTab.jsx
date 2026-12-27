import { CloudSun } from 'lucide-react';
import { SampleNotice } from '@/components/common/SampleNotice';
import { SectionCard } from '@/components/ui/card';
import { WEATHER_SOURCES } from '@/utils/constants';
import { humanize } from '@/utils/text';
import { FactList } from './FactList';
import { PackingChecklist } from './PackingChecklist';
import { TravelTips } from './TravelTips';
import { WeatherCard } from './WeatherCard';

export function WeatherTab({ result }) {
  const { weather } = result;
  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
      <SampleNotice className="lg:col-span-2">{weather.note}</SampleNotice>
      <SectionCard title="Weather summary" icon={CloudSun} className="lg:col-span-2">
        <p className="mb-5 max-w-3xl text-lg">{weather.summary}</p>
        <FactList facts={[
          ['Source', WEATHER_SOURCES[weather.source] ?? humanize(weather.source)],
          ['Type', weather.is_estimated ? 'Estimate' : 'Measured'],
          ['Season', weather.season_note],
        ]} />
      </SectionCard>
      <ul className="grid gap-4 sm:grid-cols-2 lg:col-span-2 lg:grid-cols-3">
        {weather.daily.map((day) => <WeatherCard key={day.date} day={day} />)}
      </ul>
      <PackingChecklist planId={result.plan_id} items={result.packing_list} />
      <TravelTips tips={result.travel_tips} />
    </div>
  );
}
