import { lazy, Suspense, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { CalendarDays, CloudSun, LayoutDashboard, Map, Wallet } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import { Skeleton } from '@/components/common/Skeleton';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { ItineraryTab } from './ItineraryTab';
import { OverviewTab } from './OverviewTab';
import { WeatherTab } from './WeatherTab';

// The chart and map libraries are large, so they load only when their tab is opened.
const BudgetTab = lazy(() => import('./BudgetTab'));
const MapTab = lazy(() => import('./MapTab'));

const TABS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard, render: (r) => <OverviewTab result={r} /> },
  { id: 'itinerary', label: 'Itinerary', icon: CalendarDays, render: (r) => <ItineraryTab days={r.days} /> },
  { id: 'budget', label: 'Budget', icon: Wallet, render: (r) => <BudgetTab budget={r.budget} /> },
  { id: 'map', label: 'Map', icon: Map, render: (r) => <MapTab points={r.map_points} /> },
  { id: 'weather', label: 'Weather', icon: CloudSun, render: (r) => <WeatherTab result={r} /> },
];

/** The open tab is part of the address (?tab=budget), so a refresh keeps it. */
export function TripTabs({ result }) {
  const [params, setParams] = useSearchParams();
  const active = TABS.some((tab) => tab.id === params.get('tab')) ? params.get('tab') : 'overview';

  // On a phone the row of tabs scrolls: keep the open tab visible, also after a refresh.
  const listRef = useRef(null);
  useEffect(() => {
    const list = listRef.current;
    const tab = list.querySelector('[data-state=active]');
    list.scrollTo({ left: tab.offsetLeft - (list.clientWidth - tab.offsetWidth) / 2, behavior: 'smooth' });
  }, [active]);

  return (
    <Tabs value={active} onValueChange={(tab) => setParams({ tab }, { replace: true, preventScrollReset: true })}>
      <TabsList ref={listRef} aria-label="Trip details">
        {TABS.map(({ id, label, icon: Icon }) => (
          <TabsTrigger key={id} value={id}>
            <Icon aria-hidden />{label}
          </TabsTrigger>
        ))}
      </TabsList>
      {TABS.map(({ id, render }) => (
        <TabsContent key={id} value={id} className="mt-6 rounded-card">
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.2 }}>
            <Suspense fallback={<Skeleton className="h-96 rounded-card" />}>{render(result)}</Suspense>
          </motion.div>
        </TabsContent>
      ))}
    </Tabs>
  );
}
