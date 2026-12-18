export function ProgressRing({ value, target }: { value: number; target: number }) {
  const length = 2 * Math.PI * 34;
  const done = Math.min(value / target, 1);
  return (
    <svg className="ring" viewBox="0 0 80 80" role="img" aria-label={`${value} of ${target} minutes`}>
      <circle cx="40" cy="40" r="34" className="ring-track" />
      <circle cx="40" cy="40" r="34" className="ring-fill" transform="rotate(-90 40 40)"
              strokeDasharray={length} strokeDashoffset={length * (1 - done)} />
      <text x="40" y="45" textAnchor="middle">{value}m</text>
    </svg>
  );
}
