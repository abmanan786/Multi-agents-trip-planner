import { motion } from 'framer-motion';

export function TravelLoader() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[70vh] gap-4">
      <motion.div
        animate={{ x: [-25, 25, -25], y: [0, -12, 0], rotate: [0, 5, -5, 0] }}
        transition={{ duration: 2.5, repeat: Infinity, ease: "easeInOut" }}
        className="text-6xl"
      >
        ✈️
      </motion.div>
      <div className="flex gap-2">
        {[0, 1, 2].map((i) => (
          <motion.div
            key={i}
            className="w-2.5 h-2.5 rounded-full bg-blue-500"
            animate={{ scale: [1, 1.6, 1], opacity: [0.4, 1, 0.4] }}
            transition={{ duration: 1, repeat: Infinity, delay: i * 0.2 }}
          />
        ))}
      </div>
      <p className="text-sm text-muted-foreground">Loading your adventure...</p>
    </div>
  );
}