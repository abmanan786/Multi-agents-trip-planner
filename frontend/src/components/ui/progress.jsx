import { motion } from 'framer-motion';

/** Progress bar. value is a percentage from 0 to 100. */
export function Progress({ value, label, className = 'h-2.5' }) {
  return (
    <div
      role="progressbar" aria-label={label} aria-valuenow={Math.round(value)} aria-valuemin={0} aria-valuemax={100}
      className={`${className} overflow-hidden rounded-full bg-muted`}
    >
      <motion.div
        className="h-full rounded-full bg-primary"
        initial={false} animate={{ width: `${value}%` }} transition={{ duration: 0.5, ease: 'easeOut' }}
      />
    </div>
  );
}
