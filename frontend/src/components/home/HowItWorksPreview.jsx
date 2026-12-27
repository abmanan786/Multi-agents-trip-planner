import { Link } from 'react-router-dom';
import { PageContainer } from '@/components/common/PageContainer';
import { StepList } from '@/components/common/StepList';
import { Button } from '@/components/ui/button';

const STEPS = [
  { title: 'Enter Trip Details', text: 'Cities, date, days, travelers, budget, style and interests.' },
  { title: 'Coordinator Understands Your Requirements', text: 'It turns your request into clear instructions for each specialist.' },
  { title: 'Specialized Agents Generate Recommendations', text: 'Transport, hotel, daily activities, weather and packing list.' },
  { title: 'Budget Agent Reviews and Optimizes the Plan', text: 'Python calculates the cost. If it is too high, cheaper options are chosen.' },
  { title: 'Receive Your Complete Travel Plan', text: 'Read it online, explore the map or save it as a PDF.' },
];

export function HowItWorksPreview() {
  return (
    <section aria-labelledby="steps-title" className="border-t bg-muted/60">
      <PageContainer className="grid gap-10 py-20 lg:grid-cols-[1fr_1.4fr]">
        <div>
          <h2 id="steps-title" className="text-3xl font-extrabold sm:text-4xl">From form to finished plan in five steps</h2>
          <Button asChild variant="outline" className="mt-6"><Link to="/how-it-works">See the full process</Link></Button>
        </div>
        <StepList steps={STEPS} />
      </PageContainer>
    </section>
  );
}
