import { motion } from 'framer-motion';
import { AgentIcon } from '@/components/agents/AgentIcon';
import { PageContainer } from '@/components/common/PageContainer';
import { Card } from '@/components/ui/card';
import { AGENTS } from '@/utils/constants';

export function AgentShowcase() {
  return (
    <section aria-labelledby="agents-title" className="border-y bg-muted/60">
      <PageContainer className="py-24">
        <p className="mb-3 text-sm font-bold uppercase tracking-[0.18em] text-primary-text">The crew</p>
        <h2 id="agents-title" className="text-4xl font-extrabold sm:text-5xl">Meet your travel team</h2>
        <p className="mt-3 max-w-xl text-lg text-muted-foreground">Each agent has one job. The Coordinator brings their work together.</p>
        <ul className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
          {Object.entries(AGENTS).map(([key, agent], i) => (
            <motion.li key={key} whileHover={{ y: -4 }} transition={{ duration: 0.15 }} className={i < 2 ? 'lg:col-span-3' : i === 4 ? 'sm:col-span-2' : 'lg:col-span-2'}>
              <Card className="flex h-full items-start gap-4 p-5 transition-shadow hover:shadow-[0_18px_44px_-24px_rgb(24_50_44/0.32)]" style={{ borderTop: `4px solid ${agent.color}` }}>
                <AgentIcon agent={key} />
                <div>
                  <h3 className="text-lg font-bold">{agent.name}</h3>
                  <p className="mt-1 text-muted-foreground">{agent.short}</p>
                </div>
              </Card>
            </motion.li>
          ))}
        </ul>
      </PageContainer>
    </section>
  );
}
