import type { RequirementSummary, Verdict } from "../lib/api";
import { judgeable } from "../lib/format";

export function verdictClass(v: Verdict): string {
  if (v === 2) return "box box--met";
  if (v === 1) return "box box--partial";
  if (v === 0) return "box box--missed";
  return "box box--pending";
}

export function verdictLabel(v: Verdict): string {
  if (v === 2) return "erfüllt";
  if (v === 1) return "teilweise erfüllt";
  if (v === 0) return "nicht erfüllt";
  return "noch nicht bewertet";
}

/** One square per judgeable requirement: must first, a gap, then nice-to-have. */
export function Boxes({ requirements, size = "md" }: { requirements: RequirementSummary[]; size?: "md" | "lg" }) {
  const { must, nice } = judgeable(requirements);
  const label = (list: RequirementSummary[]) =>
    [2, 1, 0, null]
      .map((v) => ({ v, n: list.filter((r) => r.satisfied === v).length }))
      .filter((x) => x.n > 0)
      .map((x) => `${x.n} ${verdictLabel(x.v as Verdict)}`)
      .join(", ");

  return (
    <div className={`boxes boxes--${size}`}>
      {must.length > 0 && (
        <span className="boxes__group" role="img" aria-label={`Muss-Anforderungen: ${label(must)}`}>
          {must.map((r, i) => <span key={i} className={verdictClass(r.satisfied)} />)}
        </span>
      )}
      {nice.length > 0 && (
        <span className="boxes__group boxes__group--nice" role="img" aria-label={`Wünschenswert: ${label(nice)}`}>
          {nice.map((r, i) => <span key={i} className={verdictClass(r.satisfied)} />)}
        </span>
      )}
    </div>
  );
}
