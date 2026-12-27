import { motion } from 'framer-motion';
import { CalendarDays, Users } from 'lucide-react';
import Tilt from 'react-parallax-tilt';
import { useNavigate } from 'react-router-dom';
import { DestinationArt } from '@/components/common/DestinationArt';
import { PageContainer } from '@/components/common/PageContainer';
import { Badge } from '@/components/ui/badge';
import { useTripDraft } from '@/hooks/useTripDraft';
import { EXAMPLE_TRIPS } from '@/utils/constants';
import { formatCurrency } from '@/utils/formatCurrency';
import { humanize, plural } from '@/utils/text';

export function SampleTrips() {
  const { setDraft } = useTripDraft();
  const navigate = useNavigate();

  const applyPreset = (values) => {
    setDraft(values);
    navigate('/plan');
  };

  return (
    <section aria-labelledby="examples-title">
      <PageContainer className="py-20">
        <h2 id="examples-title" className="text-3xl font-extrabold sm:text-4xl">
          Start from an example
        </h2>
        <p className="mt-3 max-w-xl text-lg text-muted-foreground">
          Pick one to fill the form. You can change everything before planning starts.
        </p>

        <ul className="mt-10 grid gap-6 md:grid-cols-3">
          {EXAMPLE_TRIPS.map(({ id, title, text, values }, index) => (
            <motion.li
              key={id}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: index * 0.15, ease: 'easeOut' }}
              className="h-full"
            >
              {/* ✨ 3D Tilt Wrapper */}
              <Tilt
                tiltMaxAngleX={8}
                tiltMaxAngleY={8}
                perspective={1000}
                scale={1.02}
                transitionSpeed={1400}
                glareEnable={true}
                glareMaxOpacity={0.15}
                glareColor="#ffffff"
                glarePosition="all"
                glareBorderRadius="1rem"
                className="h-full rounded-card overflow-hidden"
              >
                <button
                  type="button"
                  onClick={() => applyPreset(values)}
                  className="flex h-full w-full flex-col overflow-hidden rounded-card border bg-card text-left shadow-card transition-all duration-300 hover:border-primary hover:shadow-xl"
                >
                  <DestinationArt destination={id} className="h-36 w-full object-cover" />

                  <span className="flex flex-1 flex-col p-5">
                    <span className="font-display text-xl font-bold">{title}</span>
                    <span className="mt-1 text-muted-foreground">{text}</span>
                    <span className="mt-4 font-semibold">
                      {values.from} to {values.to}
                    </span>

                    <span className="mt-2 flex gap-4 text-sm text-muted-foreground">
                      <span className="flex items-center gap-1.5">
                        <CalendarDays aria-hidden className="size-4" />
                        {plural(values.days, 'day')}
                      </span>
                      <span className="flex items-center gap-1.5">
                        <Users aria-hidden className="size-4" />
                        {plural(values.travelers, 'traveler')}
                      </span>
                    </span>

                    <span className="mt-4 mb-5 flex flex-wrap gap-2">
                      <Badge tone="primary">{humanize(values.style)}</Badge>
                      {values.interests.map((interest) => (
                        <Badge key={interest}>{humanize(interest)}</Badge>
                      ))}
                    </span>

                    <span className="mt-auto flex items-end justify-between gap-3 border-t border-dashed pt-4">
                      <span>
                        <span className="block text-sm text-muted-foreground">Budget</span>
                        <span className="font-display text-lg font-bold">
                          {formatCurrency(values.budget)}
                        </span>
                      </span>
                      <span className="font-semibold text-primary-text group-hover:underline">
                        Use this trip →
                      </span>
                    </span>
                  </span>
                </button>
              </Tilt>
            </motion.li>
          ))}
        </ul>
      </PageContainer>
    </section>
  );
}