/** Three squares filling in turn: the app's only looping motion, used while something is actually running. */
export function Loader({ label, tone = "ink" }: { label?: string; tone?: "ink" | "signal" }) {
  return (
    <span className={`loader loader--${tone}`} role={label ? "status" : undefined} aria-label={label}>
      <span /><span /><span />
    </span>
  );
}
