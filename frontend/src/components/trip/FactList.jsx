/** Label and value pairs. facts: [[label, value], ...] */
export function FactList({ facts }) {
  return (
    <dl className="divide-y">
      {facts.map(([label, value]) => (
        <div key={label} className="flex items-baseline justify-between gap-6 py-2.5 first:pt-0 last:pb-0">
          <dt className="text-muted-foreground">{label}</dt>
          <dd className="text-right font-semibold">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
