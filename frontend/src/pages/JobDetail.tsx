import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ArrowUpRight, Bookmark, ChevronDown } from "lucide-react";
import { api, ApiError } from "../lib/api";
import type { JobDetail as Job, RequirementDetail } from "../lib/api";
import { useApp } from "../lib/appState";
import {
  CATEGORY_LABEL,
  GOOD_MATCH,
  formatDate,
  formatScoreExact,
  mustStats,
  postingUrl,
  reflow,
  relativeDay,
} from "../lib/format";
import { Boxes, verdictClass } from "../components/Boxes";
import { Loader } from "../components/Loader";
import { PostingText } from "../components/PostingText";

const VERDICT_TEXT: Record<string, string> = { "2": "Erfüllt", "1": "Teilweise", "0": "Nicht erfüllt" };

function RequirementRow({ req }: { req: RequirementDetail }) {
  const verdict = req.satisfied === null ? null : VERDICT_TEXT[String(req.satisfied)];
  return (
    <li className="req">
      <span className={verdictClass(req.satisfied)} aria-hidden="true" />
      <div className="req__body">
        <p className="req__text">{req.text}</p>
        <p className="req__meta">
          {CATEGORY_LABEL[req.category]}
          {req.unverified && <span className="tag tag--warn">Beleg nicht verifiziert</span>}
        </p>
        {req.reason && <p className="req__reason">{req.reason}</p>}
        {req.evidence.length > 0 && (
          <details className="evidence">
            <summary>
              <ChevronDown size={16} strokeWidth={1.75} className="evidence__chev" aria-hidden="true" />
              {req.evidence.length === 1 ? "Abschnitt aus deinem Lebenslauf" : `${req.evidence.length} Abschnitte aus deinem Lebenslauf`}
            </summary>
            <div className="evidence__list">
              {req.evidence.map((ev) => {
                const [heading, ...rest] = reflow(ev.text).split("\n");
                return (
                  <blockquote key={ev.id} className="quote">
                    <p className="quote__head">{heading}</p>
                    {rest.length > 0 && <p className="quote__text">{rest.join("\n")}</p>}
                    <footer className="quote__src">
                      {ev.source}
                      {ev.page ? `, Seite ${ev.page}` : ""}
                    </footer>
                  </blockquote>
                );
              })}
            </div>
          </details>
        )}
        {req.evidence_missing > 0 && (
          <p className="req__note">Belegstelle stammt aus einem früheren Lebenslauf und ist nicht mehr im Index.</p>
        )}
      </div>
      <span className={`verdict verdict--${req.satisfied ?? "none"}`}>{verdict ?? "Nicht bewertet"}</span>
    </li>
  );
}

function RequirementGroup({ title, note, reqs }: { title: string; note?: string; reqs: RequirementDetail[] }) {
  if (reqs.length === 0) return null;
  return (
    <section className="reqgroup" aria-label={title}>
      <header className="reqgroup__head">
        <h2 className="reqgroup__title">
          {title} <span className="reqgroup__count">{reqs.length}</span>
        </h2>
        {note && <p className="reqgroup__note">{note}</p>}
      </header>
      <ul className="reqlist">
        {reqs.map((r) => <RequirementRow key={r.id} req={r} />)}
      </ul>
    </section>
  );
}

export function JobDetail() {
  const { id = "" } = useParams();
  const { toggleSaved, jobs, task } = useApp();
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showPosting, setShowPosting] = useState(false);

  // The list knows the saved flag first (optimistic toggle); keep detail in sync with it
  const listEntry = jobs?.find((j) => j.id === id);
  const saved = listEntry?.saved ?? job?.saved ?? false;
  const listScore = listEntry?.match_score;

  useEffect(() => {
    let cancelled = false;
    setError(null);
    api
      .job(id)
      .then((j) => !cancelled && setJob(j))
      .catch((e) => !cancelled && setError(e instanceof ApiError ? e.message : String(e)));
    return () => {
      cancelled = true;
    };
    // refetch when the list reports a new score for this job (e.g. after matching)
  }, [id, listScore, task?.kind === "match" ? task.status : null]);

  if (error) {
    return (
      <div className="detail">
        <Link to="/" className="back"><ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" /> Alle Stellen</Link>
        <div className="empty">
          <p className="empty__title">{error}</p>
        </div>
      </div>
    );
  }

  if (!job) {
    return (
      <div className="detail detail--loading">
        <Loader label="Stelle wird geladen" />
      </div>
    );
  }

  const judged = job.requirements.filter((r) => r.category !== "soft_skill");
  const must = judged.filter((r) => r.importance === "must");
  const nice = judged.filter((r) => r.importance === "nice_to_have");
  const soft = job.requirements.filter((r) => r.category === "soft_skill");
  const stats = mustStats(job.requirements);
  const matched = job.status === "matched" && job.match_score !== null;
  const good = matched && (job.match_score ?? 0) >= GOOD_MATCH;

  return (
    <article className="detail">
      <Link to="/" className="back"><ArrowLeft size={16} strokeWidth={1.75} aria-hidden="true" /> Alle Stellen</Link>

      <header className="detail__head">
        <div className="detail__intro">
          <h1 className="detail__title">{job.titel}</h1>
          <p className="detail__meta">
            {job.unternehmen} · {job.ort}
            {job.home_office === true && " · Home-Office möglich"}
            {job.home_office === false && " · Vor Ort"}
          </p>
          <p className="detail__dates">
            Veröffentlicht {relativeDay(job.datum)}
            {relativeDay(job.datum) !== formatDate(job.datum) && ` (${formatDate(job.datum)})`}
            {job.gefunden_am && ` · gefunden ${relativeDay(job.gefunden_am)}`}
          </p>
          <div className="detail__actions">
            <button
              className={`btn btn--quiet save-toggle${saved ? " is-on" : ""}`}
              aria-pressed={saved}
              onClick={() => void toggleSaved(job.id, !saved)}
            >
              <Bookmark size={16} strokeWidth={1.75} aria-hidden="true" />
              {saved ? "Gemerkt" : "Merken"}
            </button>
            <a className="btn btn--quiet" href={postingUrl(job)} target="_blank" rel="noreferrer">
              Zur Ausschreibung
              <ArrowUpRight size={16} strokeWidth={1.75} aria-hidden="true" />
            </a>
          </div>
        </div>

        <div className={`detail__score${good ? " is-good" : ""}`}>
          <p className="bigscore">
            <span className="bigscore__value">{formatScoreExact(job.match_score)}</span>
            {matched && <span className="bigscore__unit">%</span>}
          </p>
          <p className="detail__scorelabel">
            {matched ? (stats.total > 0 ? `${stats.met} von ${stats.total} Muss erfüllt` : "Match") : "Noch nicht abgeglichen"}
          </p>
          <Boxes requirements={job.requirements} size="lg" />
          <ul className="legend" aria-label="Legende">
            <li><span className="box box--met" aria-hidden="true" /> erfüllt</li>
            <li><span className="box box--partial" aria-hidden="true" /> teilweise</li>
            <li><span className="box box--missed" aria-hidden="true" /> nicht erfüllt</li>
          </ul>
        </div>
      </header>

      <div
        className={`rule rule--static${matched ? " rule--score" : ""}`}
        style={{ ["--p" as string]: matched ? (job.match_score ?? 0) / 100 : 0 }}
        aria-hidden="true"
      >
        <span className="rule__fill" />
      </div>

      <div className="detail__reqs">
        <RequirementGroup title="Muss-Anforderungen" note="zählen dreifach" reqs={must} />
        <RequirementGroup title="Wünschenswert" note="zählen doppelt" reqs={nice} />
        <RequirementGroup title="Soft Skills" note="werden nicht bewertet und zählen nicht zum Score" reqs={soft} />
        {job.requirements.length === 0 && (
          <div className="empty empty--inline">
            <p className="empty__title">Für diese Stelle wurden noch keine Anforderungen extrahiert.</p>
            <p className="empty__text">Das passiert beim nächsten Abgleich automatisch.</p>
          </div>
        )}
      </div>

      {job.beschreibung && (
        <section className="posting-wrap" aria-labelledby="posting-title">
          <h2 id="posting-title" className="reqgroup__title">Ausschreibung</h2>
          <div className={`posting-clip${showPosting ? " is-open" : ""}`}>
            <PostingText text={job.beschreibung} />
          </div>
          <button className="btn btn--quiet" onClick={() => setShowPosting((s) => !s)} aria-expanded={showPosting}>
            {showPosting ? "Weniger zeigen" : "Ganze Ausschreibung zeigen"}
          </button>
        </section>
      )}
    </article>
  );
}
