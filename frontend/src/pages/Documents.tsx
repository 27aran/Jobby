import { useCallback, useEffect, useRef, useState } from "react";
import type { DragEvent } from "react";
import { Check, FileText, Upload } from "lucide-react";
import { api, ApiError } from "../lib/api";
import type { CvInfo, Task } from "../lib/api";
import { useApp } from "../lib/appState";
import { formatBytes, formatDate, plural, reflow } from "../lib/format";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { Loader } from "../components/Loader";

const ACCEPTED = [".pdf", ".txt", ".md"];
const MAX_BYTES = 10 * 1024 * 1024;

const STEPS: { phase: string; label: string }[] = [
  { phase: "backup", label: "Datenbank sichern" },
  { phase: "reset", label: "Match-Ergebnisse zurücksetzen" },
  { phase: "index", label: "Abschnitte einbetten" },
];

function stepState(task: Task, phase: string): "done" | "active" | "todo" {
  const order = ["start", ...STEPS.map((s) => s.phase)];
  const current = task.status === "done" ? order.length : order.indexOf(task.phase);
  const mine = order.indexOf(phase);
  if (current > mine) return "done";
  if (current === mine) return "active";
  return "todo";
}

function SwitchProgress({ task }: { task: Task }) {
  const total = task.total || 0;
  const indexed = task.phase === "index" || task.status === "done" ? task.done : 0;
  return (
    <div className="switch" role="status" aria-live="polite">
      <ol className="steps">
        {STEPS.map((s) => {
          const st = stepState(task, s.phase);
          return (
            <li key={s.phase} className={`step step--${st}`}>
              <span className="step__mark" aria-hidden="true">
                {st === "done" ? <Check size={14} strokeWidth={2} /> : st === "active" ? <Loader tone="signal" /> : null}
              </span>
              <span className="step__label">{s.label}</span>
              {s.phase === "index" && total > 0 && (
                <span className="step__count">{indexed} / {total}</span>
              )}
            </li>
          );
        })}
      </ol>
      {total > 0 && (
        <div className="chunkboxes" aria-hidden="true">
          {Array.from({ length: total }, (_, i) => (
            <span key={i} className={`box box--lg ${i < indexed ? "box--met" : "box--pending"}`} />
          ))}
        </div>
      )}
    </div>
  );
}

export function Documents() {
  const { state, task, running, uploadCv, startMatch } = useApp();
  const [cv, setCv] = useState<CvInfo | null>(null);
  const [cvError, setCvError] = useState<string | null>(null);
  const [pending, setPending] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const cvTask = task?.kind === "cv" ? task : null;
  const switching = cvTask?.status === "running";

  const loadCv = useCallback(() => {
    api
      .cv()
      .then((info) => {
        setCv(info);
        setCvError(null);
      })
      .catch((e) => setCvError(e instanceof ApiError ? e.message : String(e)));
  }, []);

  // Reload the chunk list on mount and whenever a CV switch finishes
  useEffect(() => {
    loadCv();
  }, [loadCv, cvTask?.id, cvTask?.status]);

  const pick = (file: File | undefined) => {
    if (!file) return;
    const suffix = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
    if (!ACCEPTED.includes(suffix)) {
      setFileError("Nur PDF-, TXT- oder MD-Dateien werden unterstützt.");
      return;
    }
    if (file.size > MAX_BYTES) {
      setFileError("Die Datei ist größer als 10 MB.");
      return;
    }
    setFileError(null);
    setPending(file);
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    if (!running) pick(e.dataTransfer.files[0]);
  };

  const confirm = async () => {
    const file = pending;
    setPending(null);
    if (!file) return;
    try {
      await uploadCv(file);
    } catch (e) {
      setFileError(e instanceof ApiError ? e.message : String(e));
    }
    if (inputRef.current) inputRef.current.value = "";
  };

  const counts = state?.counts;
  const active = cv?.files[0] ?? state?.cv.files[0];
  const outOfSync = cv ? cv.chunks.some((c) => !c.indexed) : false;

  return (
    <div className="docs">
      <header className="pagehead">
        <h1 className="pagehead__title">Dein Lebenslauf</h1>
        <p className="pagehead__sub">
          Es ist immer genau ein Lebenslauf aktiv. Jobby prüft jede Anforderung gegen die Abschnitte unten.
        </p>
      </header>
      <div className="rule rule--static"><span className="rule__fill" /></div>

      <div className="docs__grid">
        <section className="docs__col" aria-labelledby="active-title">
          <h2 id="active-title" className="section-title">Aktiv</h2>
          {active ? (
            <div className="filecard">
              <span className="filecard__icon" aria-hidden="true"><FileText size={20} strokeWidth={1.5} /></span>
              <div className="filecard__body">
                <p className="filecard__name">{active.name}</p>
                <p className="filecard__meta">
                  {formatBytes(active.size)} · geändert {formatDate(active.modified)}
                  {state?.cv.chunks_indexed != null && ` · ${plural(state.cv.chunks_indexed, "Abschnitt", "Abschnitte")} im Index`}
                </p>
              </div>
            </div>
          ) : (
            <p className="muted">Noch kein Lebenslauf hinterlegt.</p>
          )}

          <h2 className="section-title section-title--spaced">Lebenslauf wechseln</h2>
          <div
            className={`drop${dragging ? " is-over" : ""}${running ? " is-disabled" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              if (!running) setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <span className="drop__icon" aria-hidden="true"><Upload size={20} strokeWidth={1.5} /></span>
            <p className="drop__title">Neue Datei hierher ziehen</p>
            <p className="drop__text">PDF, TXT oder MD, gleiches Layout wie bisher, höchstens 10 MB</p>
            <button className="btn btn--quiet" disabled={running} onClick={() => inputRef.current?.click()}>
              Datei auswählen
            </button>
            <input
              ref={inputRef}
              type="file"
              accept={ACCEPTED.join(",")}
              className="visually-hidden"
              tabIndex={-1}
              onChange={(e) => pick(e.target.files?.[0])}
            />
          </div>
          {fileError && <p className="field-error" role="alert">{fileError}</p>}
          {running && !switching && (
            <p className="muted drop-note">Während ein anderer Vorgang läuft, kann der Lebenslauf nicht gewechselt werden.</p>
          )}

          {cvTask && (switching || cvTask.status !== "running") && (
            <div className="switch-wrap">
              {cvTask.status === "error" ? (
                <p className="field-error" role="alert">Wechsel fehlgeschlagen: {cvTask.error}</p>
              ) : (
                <SwitchProgress task={cvTask} />
              )}
              {cvTask.status === "done" && (
                <div className="callout callout--flat">
                  <span>
                    {String(cvTask.result?.file ?? "Lebenslauf")} ist aktiv.{" "}
                    {plural(Number(cvTask.result?.jobs_reset ?? 0), "Stelle wartet", "Stellen warten")} auf den neuen Abgleich.
                  </span>
                  <button className="btn btn--primary btn--sm" disabled={running} onClick={() => void startMatch().catch(() => undefined)}>
                    Jetzt abgleichen
                  </button>
                </div>
              )}
            </div>
          )}
        </section>

        <section className="docs__col docs__col--wide" aria-labelledby="chunks-title">
          <div className="section-head">
            <h2 id="chunks-title" className="section-title">So hat Jobby ihn aufgeteilt</h2>
            {cv && <span className="section-count">{plural(cv.chunks.length, "Abschnitt", "Abschnitte")}</span>}
          </div>
          {outOfSync && !switching && (
            <p className="field-error">
              Der Profilordner passt nicht mehr zum Index. Lade die Datei hier erneut hoch, damit die Abschnitte neu eingebettet werden.
            </p>
          )}
          {cvError && <p className="field-error" role="alert">{cvError}</p>}
          {!cv && !cvError && <Loader label="Abschnitte werden geladen" />}
          {cv && cv.chunks.length === 0 && <p className="muted">Keine Abschnitte, der Profilordner ist leer.</p>}
          {cv && cv.chunks.length > 0 && (
            <ol className="chunks">
              {cv.chunks.map((c) => {
                const [heading, ...rest] = reflow(c.text).split("\n");
                return (
                  <li key={c.id} className="chunk">
                    <p className="chunk__head">{heading}</p>
                    {rest.length > 0 && <p className="chunk__text">{rest.join("\n")}</p>}
                  </li>
                );
              })}
            </ol>
          )}
        </section>
      </div>

      <ConfirmDialog
        open={pending !== null}
        title="Lebenslauf wechseln?"
        confirmLabel="Wechseln und Ergebnisse löschen"
        onCancel={() => setPending(null)}
        onConfirm={() => void confirm()}
      >
        <p>
          <strong>{pending?.name}</strong> ersetzt {active ? <strong>{active.name}</strong> : "den bisherigen Lebenslauf"}.
        </p>
        <p>
          Dabei werden alle Match-Ergebnisse gelöscht
          {counts ? ` (${counts.requirements_judged} Bewertungen, ${counts.jobs_matched} Scores)` : ""}. Stellen und
          extrahierte Anforderungen bleiben erhalten. Vorher wird die Datenbank gesichert, die alte Datei wird archiviert.
        </p>
      </ConfirmDialog>
    </div>
  );
}
