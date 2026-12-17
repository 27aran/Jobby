import { Link } from "react-router-dom";
import type { Task } from "../lib/api";
import { verdictClass, verdictLabel } from "./Boxes";
import { Loader } from "./Loader";

const KIND_LABEL: Record<Task["kind"], string> = {
  search: "Stellensuche",
  match: "Abgleich",
  cv: "Lebenslauf-Wechsel",
};

function phaseText(task: Task): string {
  switch (task.phase) {
    case "start":
      return task.kind === "match" ? "Sprachmodell wird geladen" : "Startet";
    case "search":
      return task.message || "Suche bei der Bundesagentur für Arbeit";
    case "details":
      return `Ausschreibung ${task.done} von ${task.total}: ${task.message}`;
    case "extract":
      return `Anforderungen werden extrahiert: ${task.message}`;
    case "job_start":
    case "job_done":
      return task.total ? `Stelle ${Math.min(task.done + 1, task.total)} von ${task.total}: ${task.message}` : task.message;
    case "check":
      return task.total
        ? `Stelle ${Math.min(task.done + 1, task.total)} von ${task.total} · prüft „${task.message}“`
        : `prüft „${task.message}“`;
    case "backup":
      return "Datenbank wird gesichert";
    case "reset":
      return "Stellen des bisherigen Lebenslaufs werden gelöscht";
    case "index":
      return `Abschnitt ${task.done} von ${task.total} wird eingebettet`;
    default:
      return task.message;
  }
}

/** Fraction 0..1, or null when the total is not known yet. */
export function taskFraction(task: Task | null): number | null {
  if (!task) return null;
  if (task.status !== "running") return 1;
  if (!task.total) return null;
  return Math.min(1, task.done / task.total);
}

/** The black rule under the header. Idle: a short red segment. Running: the red segment is the progress. */
export function Rule({ task }: { task: Task | null }) {
  const running = task?.status === "running";
  const fraction = running ? taskFraction(task) : null;
  return (
    <div
      className={`rule${running ? " rule--running" : ""}${running && fraction === null ? " rule--indeterminate" : ""}`}
      role={running ? "progressbar" : undefined}
      aria-label={running ? KIND_LABEL[task!.kind] : undefined}
      aria-valuemin={running && fraction !== null ? 0 : undefined}
      aria-valuemax={running && fraction !== null ? 100 : undefined}
      aria-valuenow={running && fraction !== null ? Math.round(fraction * 100) : undefined}
    >
      <span className="rule__fill" style={{ ["--p" as string]: fraction ?? 0 }} />
    </div>
  );
}

/** Live line under the rule while a task runs: what is happening and the latest verdicts streaming in. */
export function TaskLine({ task }: { task: Task | null }) {
  if (!task || task.status !== "running") return null;
  const verdicts = task.events.filter((e) => e.phase === "check").slice(-14);
  const last = verdicts[verdicts.length - 1];

  return (
    <div className="taskline" role="status" aria-live="polite">
      <Loader tone="signal" />
      <span className="taskline__kind">{KIND_LABEL[task.kind]}</span>
      <span className="taskline__text">{phaseText(task)}</span>
      {verdicts.length > 0 && (
        <span className="taskline__feed" aria-hidden="true">
          {verdicts.map((e) => (
            <span key={`${task.id}-${e.seq}`} className={`${verdictClass(e.satisfied)} box--sm box--arrive`} />
          ))}
        </span>
      )}
      {last && (
        <span className="visually-hidden">
          Zuletzt: „{last.message}“ {verdictLabel(last.satisfied)}
        </span>
      )}
      {task.kind === "cv" && (
        <Link className="taskline__link" to="/dokumente">Details</Link>
      )}
    </div>
  );
}
