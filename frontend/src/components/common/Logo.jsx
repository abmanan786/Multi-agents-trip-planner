/** Mountain and sun mark with the product name. */
export function Logo() {
  return (
    <span className="flex items-center gap-2.5 font-display text-lg font-extrabold tracking-tight">
      <svg viewBox="0 0 32 32" aria-hidden className="size-9">
        <rect width="32" height="32" rx="9" fill="#0D9488" />
        <path d="M4 24 12 11l4.5 7L20 13l8 11Z" fill="#fff" />
        <circle cx="23" cy="8.5" r="2.5" fill="#F59E0B" />
      </svg>
      TripMind AI
    </span>
  );
}
