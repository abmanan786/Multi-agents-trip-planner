import { useLayoutEffect, useRef, useState } from 'react';
import { Check, X } from 'lucide-react';
import { AGENTS } from '@/utils/constants';
import { cn } from '@/lib/utils';

/* The mountain road is TripMind's main visual: five agents are five stops on one journey.
   On the home page it is a picture; during planning the road fills with the real progress. */

const LAYOUTS = {
  wide: {
    viewBox: '0 0 1440 440', shift: 0, sun: [1130, 62],
    road: 'M0 411 C130 411 260 338 400 346 S640 414 800 356 S1010 262 1140 284 S1330 246 1440 246',
  },
  compact: {
    viewBox: '0 0 600 440', shift: -520, sun: [505, 60],
    road: 'M-20 414 C70 404 110 338 200 346 S320 408 390 356 S500 268 630 284',
  },
};
/* The picture is 1440 wide. On wider screens mirrored copies continue it on both sides,
   so the mountains never have to be enlarged or cut. */
const MIRRORS = ['translate(0 0)', 'scale(-1 1)', 'translate(2880 0) scale(-1 1)'];
const STOPS = [0.12, 0.31, 0.5, 0.69, 0.88];

function Pin({ x, y, agent, status, size }) {
  const { icon: Icon, color } = AGENTS[agent];
  const idle = status === 'idle';
  const Mark = status === 'done' ? Check : status === 'failed' ? X : Icon;
  const fill = status === 'failed' ? 'var(--danger)' : idle ? 'var(--card)' : color;
  return (
    <g transform={`translate(${x} ${y - size * 1.55})`}>
      {status === 'working' && <circle r={size} fill={color} className="origin-center animate-ping opacity-50 [transform-box:fill-box]" />}
      <path d={`M${-size * 0.45} ${size * 0.75} L0 ${size * 1.55} L${size * 0.45} ${size * 0.75}Z`} fill={fill} />
      <circle r={size} fill={fill} stroke="var(--card)" strokeWidth="3" />
      <PinIcon Icon={Mark} size={size} color={idle ? color : '#ffffff'} />
    </g>
  );
}

function PinIcon({ Icon, size, color }) {
  return <Icon x={-size * 0.55} y={-size * 0.55} width={size * 1.1} height={size * 1.1} color={color} strokeWidth={2.4} />;
}

/** Mountains and ground, back to front. */
function Ridges({ shift }) {
  return (
    <g transform={`translate(${shift} 0)`}>
      <path fill="var(--ridge-far)" d="M0 262 120 168l80 52L330 92l100 92 90-56 120 96L780 64l120 122 100-74 120 92L1250 96l110 82 80-42v304H0Z" />
      <path fill="var(--snow)" d="m330 92 47 43-19-4-17 17-15-16-18 15-17-7ZM780 64l46 47-20-5-16 19-17-17-19 16-17-9ZM1250 96l44 33-17-1-14 16-16-13-18 13-14-10Z" />
      <path fill="var(--ridge-mid)" d="m0 326 160-94 120 66 140-88 140 96 140-66 160 78 150-104 150 88 130-78 150 72v144H0Z" />
      <path fill="var(--ridge-near)" d="M0 366c200-58 360-32 520-10s340-46 520-62 280-22 400-58v204H0Z" />
      <path fill="var(--ground)" d="M0 424c240-34 420-6 640-8s420-72 800-72v96H0Z" />
    </g>
  );
}

function Scene({ layout, progress, statuses, showSun, className }) {
  const { viewBox, shift, sun, road } = LAYOUTS[layout];
  const roadRef = useRef(null);
  const [stops, setStops] = useState([]);

  useLayoutEffect(() => {
    const path = roadRef.current;
    const length = path.getTotalLength();
    setStops(STOPS.map((share) => path.getPointAtLength(length * share)));
  }, []);

  return (
    <svg viewBox={viewBox} aria-hidden className={cn('mx-auto w-full overflow-visible', className)}>
      {showSun && (
        <>
          <circle cx={sun[0]} cy={sun[1]} r="30" fill="#F59E0B" className="dark:hidden" />
          <circle cx={sun[0]} cy={sun[1]} r="24" fill="#E5E7EB" className="hidden dark:block" />
        </>
      )}
      {(layout === 'wide' ? MIRRORS : MIRRORS.slice(0, 1)).map((mirror) => (
        <g key={mirror} transform={mirror}><Ridges shift={shift} /></g>
      ))}
      {layout === 'wide' && MIRRORS.slice(1).map((mirror) => (
        <path key={mirror} transform={mirror} d={road} fill="none" stroke="var(--road)" strokeWidth="9" opacity="0.92" />
      ))}
      <path ref={roadRef} d={road} fill="none" stroke="var(--road)" strokeWidth="9" opacity="0.92" />
      <path
        d={road} fill="none" stroke="#F59E0B" strokeWidth="9" strokeLinecap="round" pathLength="100"
        strokeDasharray={`${progress} 200`} className="transition-[stroke-dasharray] duration-700 ease-out"
        opacity={progress > 0 ? 1 : 0}
      />
      {stops.map((point, i) => {
        const agent = Object.keys(AGENTS)[i];
        return <Pin key={agent} x={point.x} y={point.y} agent={agent} status={statuses?.[agent] ?? 'shown'} size={layout === 'wide' ? 25 : 27} />;
      })}
    </svg>
  );
}

/** progress: 0-100. statuses: { agentName: idle | working | done | failed }; leave out for a plain picture. */
export function LandscapeScene({ progress = 0, statuses, className }) {
  const scene = { progress, statuses, showSun: !statuses }; // no sun behind the text of the planning screen
  return (
    <div className={className}>
      <Scene layout="compact" {...scene} className="block sm:hidden" />
      <Scene layout="wide" {...scene} className="hidden sm:block" />
    </div>
  );
}
