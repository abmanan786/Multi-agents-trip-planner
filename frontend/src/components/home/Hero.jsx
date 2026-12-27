import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { LandscapeScene } from '@/components/common/LandscapeScene';
import { PageContainer } from '@/components/common/PageContainer';
import { Button } from '@/components/ui/button';

export function Hero() {
  return (
    <section className="relative overflow-hidden border-b border-border/70 bg-linear-to-b from-(--sky-top) to-(--sky-low)">
      <div className="absolute top-10 right-[7%] size-40 rounded-full border border-primary/20 sm:size-72" aria-hidden />
      <div className="absolute top-24 right-[12%] size-20 rounded-full bg-primary/10 blur-2xl sm:size-36" aria-hidden />
      <PageContainer className="relative z-10 pt-14 sm:pt-20 lg:pt-24">
        <motion.div className="max-w-3xl" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, ease: 'easeOut' }}>
          <p className="mb-5 inline-flex rounded-full border border-primary/25 bg-card/75 px-4 py-2 text-sm font-bold text-primary-text backdrop-blur">
            Premium AI travel planning
          </p>
          <h1 className="max-w-3xl text-[2.75rem] leading-[1.02] font-extrabold tracking-[-0.045em] sm:text-7xl">
            Your journey,<br />crafted beautifully.
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-8 text-foreground/75">
            Let five specialized AI agents organize your journey, find suitable hotels and transport, create daily
            itineraries and optimize your travel budget.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Button asChild size="lg"><Link to="/plan">Plan My Trip</Link></Button>
            <Button asChild size="lg" variant="outline"><Link to="/how-it-works">Explore How It Works</Link></Button>
          </div>
        </motion.div>
      </PageContainer>
      <LandscapeScene className="mx-auto mt-2 max-w-[90rem] sm:-mt-6 lg:-mt-20 xl:-mt-32" />
    </section>
  );
}
