/** Numbered steps joined by a line, for real sequences only. */
export function StepList({ steps }) {
  return (
    <ol>
      {steps.map(({ title, text }, i) => (
        <li key={title} className="relative flex gap-5 pb-8 last:pb-0">
          {i < steps.length - 1 && <span aria-hidden className="absolute top-10 bottom-0 left-5 border-l-2 border-dashed border-primary/50" />}
          <span className="grid size-10 shrink-0 place-items-center rounded-full bg-primary font-display font-bold text-primary-foreground">{i + 1}</span>
          <div className="pt-1.5">
            <h3 className="text-lg font-bold">{title}</h3>
            <p className="mt-1 text-muted-foreground">{text}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}
