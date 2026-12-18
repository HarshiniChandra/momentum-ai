export function Loading({ error, retry }: { error?: string; retry: () => void }) {
  if (!error) return <p role="status">Loading…</p>;
  return (
    <div role="alert" className="card">
      <p>We couldn't load this. {error}</p>
      <button onClick={retry}>Try again</button>
    </div>
  );
}
