import { AnimatePresence, motion } from 'framer-motion';
import { Skeleton } from '@/components/common/Skeleton';
import { TripCard } from './TripCard';

const GRID = 'grid gap-5 sm:grid-cols-2 lg:grid-cols-3';

export function TripList({ trips, onDelete }) {
  return (
    <ul className={GRID}>
      <AnimatePresence initial={false}>
        {trips.map((trip) => (
          <motion.li key={trip.plan_id} layout exit={{ opacity: 0, scale: 0.95 }} transition={{ duration: 0.2 }}>
            <TripCard trip={trip} onDelete={onDelete} />
          </motion.li>
        ))}
      </AnimatePresence>
    </ul>
  );
}

export function TripListSkeleton() {
  return <div role="status" aria-label="Loading saved trips" className={GRID}>{[0, 1, 2].map((i) => <Skeleton key={i} className="h-96 rounded-card" />)}</div>;
}
