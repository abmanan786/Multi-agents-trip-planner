import { useEffect, useMemo } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { MapContainer, Marker, Popup, TileLayer, useMap } from 'react-leaflet';

/** Middle of Pakistan: shown only if a plan has no points. */
const DEFAULT_CENTER = [30.4, 69.4];

/** Drawn with HTML, so Leaflet's image files (which often break in bundlers) are not needed. */
function createIcon(shape, color, size) {
  const svg = `<svg viewBox="0 0 24 24" width="${size * 0.55}" height="${size * 0.55}" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${shape}</svg>`;
  return L.divIcon({
    className: '', iconSize: [size, size], iconAnchor: [size / 2, size / 2], popupAnchor: [0, -size / 2],
    html: `<span style="display:grid;place-items:center;width:${size}px;height:${size}px;border-radius:50%;background:${color};border:3px solid #fff;box-shadow:0 2px 8px rgb(0 0 0/.4)">${svg}</span>`,
  });
}
const ICONS = {
  hotel: createIcon('<path d="M3 19v-6h18v6M5 13V7h14v6M9 13v-3h6v3"/>', '#6366F1', 44),
  place: createIcon('<path d="M19 10c0 5-7 11-7 11s-7-6-7-11a7 7 0 0 1 14 0Z"/><circle cx="12" cy="10" r="2.4"/>', '#0D9488', 34),
};

/** Shows all markers and keeps the map correct when its size changes. */
function FitToPoints({ points }) {
  const map = useMap();
  useEffect(() => {
    const fit = () => {
      map.invalidateSize();
      if (points.length) map.fitBounds(points.map((p) => [p.latitude, p.longitude]), { padding: [44, 44], maxZoom: 14 });
    };
    fit();
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(map.getContainer());
    return () => observer.disconnect();
  }, [map, points]);
  return null;
}

export function TripMap({ points }) {
  // Places first, hotel last: the hotel marker stays on top when markers overlap.
  const ordered = useMemo(() => [...points].sort((a, b) => (a.type === 'hotel') - (b.type === 'hotel')), [points]);
  return (
    <MapContainer center={DEFAULT_CENTER} zoom={5} scrollWheelZoom={false} className="h-[22rem] w-full rounded-card border sm:h-[30rem]">
      <TileLayer
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" maxZoom={19}
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      />
      <FitToPoints points={ordered} />
      {ordered.map((point) => (
        <Marker
          key={point.id} position={[point.latitude, point.longitude]} icon={ICONS[point.type] ?? ICONS.place}
          title={point.name} alt={point.name} zIndexOffset={point.type === 'hotel' ? 1000 : 0}
        >
          <Popup><strong className="block font-display text-base">{point.name}</strong>{point.type === 'hotel' ? 'Your hotel (sample)' : 'Place in your itinerary'}</Popup>
        </Marker>
      ))}
    </MapContainer>
  );
}
