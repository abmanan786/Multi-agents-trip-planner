import { Reveal } from '@/components/Reveal';
import { AgentShowcase } from '@/components/home/AgentShowcase';
import { Features } from '@/components/home/Features';
import { Hero } from '@/components/home/Hero';
import { HowItWorksPreview } from '@/components/home/HowItWorksPreview';
import { SampleTrips } from '@/components/home/SampleTrips';
import { usePageTitle } from '@/hooks/usePageTitle';

export default function Home() {
  usePageTitle();
  return (
    <div className="-mb-20">
      {/* Hero section page load hote hi samne aayega */}
      <Hero />

      {/* Baqi sections scroll karne par smooth reveal honge */}
      <Reveal y={40}>
        <Features />
      </Reveal>

      <Reveal y={40}>
        <AgentShowcase />
      </Reveal>

      <Reveal y={40}>
        <SampleTrips />
      </Reveal>

      <Reveal y={40}>
        <HowItWorksPreview />
      </Reveal>
    </div>
  );
}