import { cn } from '@/lib/utils';

/* Small drawn header for trip cards. Purely decorative: an unknown destination gets the peaks. */
const KIND = { hunza: 'lake', skardu: 'peaks', naran: 'lake', swat: 'river', murree: 'pines', lahore: 'city', islamabad: 'city' };

const pine = (x, y, h) => `M${x} ${y - h}l${h * 0.3} ${h * 0.45}h${-h * 0.14}l${h * 0.26} ${h * 0.55}h${-h * 0.84}l${h * 0.26} ${-h * 0.55}h${-h * 0.14}Z`;

const FRONT = {
  peaks: <path fill="var(--ridge-near)" d="M0 112c90-22 180 4 400-22v50H0Z" />,
  lake: (
    <>
      <path fill="#2DD4BF" opacity="0.75" d="M0 110h400v30H0Z" />
      <path stroke="#fff" strokeWidth="2" strokeLinecap="round" opacity="0.7" d="M60 120h50M170 128h70M290 119h44" />
      <path fill="var(--ground)" d="M0 104c50-6 80 6 130 6H0ZM400 98c-60 0-80 12-130 12h130Z" />
    </>
  ),
  river: (
    <>
      <path fill="var(--ridge-near)" d="M0 98c90-22 180 14 400-16v58H0Z" />
      <path fill="none" stroke="#2DD4BF" strokeWidth="11" strokeLinecap="round" d="M214 92c-46 10 52 14 4 26s-60 10-80 30" />
    </>
  ),
  pines: (
    <>
      <path fill="var(--ridge-near)" d="M0 104c120-30 240 10 400-20v56H0Z" />
      <path fill="var(--ground)" d={[[30, 126, 44], [62, 132, 56], [98, 128, 40], [300, 124, 46], [334, 132, 60], [372, 126, 42]].map((p) => pine(...p)).join('')} />
    </>
  ),
  city: (
    <path fill="var(--ground)" d="M0 140v-26h34V96h26v18h36V84h8v-12l4-8 4 8v12h8v26h20c0-26 14-40 36-46 22 6 36 20 36 46h20V84h8V72l4-8 4 8v12h8v30h40V92h28v22h32v-10h44v36Z" />
  ),
};

export function DestinationArt({ destination, className }) {
  const kind = KIND[String(destination).toLowerCase()] ?? 'peaks';
  return (
    <svg viewBox="0 0 400 140" preserveAspectRatio="xMidYMax slice" aria-hidden className={cn('block w-full bg-linear-to-b from-(--sky-top) to-(--sky-low)', className)}>
      <circle cx="322" cy="34" r="13" fill="#F59E0B" className="dark:fill-slate-200" />
      {kind !== 'city' && (
        <>
          <path fill="var(--ridge-far)" d="m0 96 70-52 44 34 66-58 70 64 52-34 98 62v28H0Z" />
          <path fill="var(--snow)" d="m180 20 27 25-12-3-10 11-10-10-13 9-6-11Z" />
          <path fill="var(--ridge-mid)" d="m0 116 80-38 70 30 90-44 80 42 80-26v60H0Z" />
        </>
      )}
      {FRONT[kind]}
    </svg>
  );
}
