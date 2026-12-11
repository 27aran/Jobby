import { Link } from "react-router-dom";
import { ArrowRight, Bookmark } from "lucide-react";
import type { JobSummary } from "../lib/api";
import { GOOD_MATCH, formatScore, isNew, mustStats, relativeDay } from "../lib/format";
import { Boxes } from "./Boxes";
import { useApp } from "../lib/appState";
import { Loader } from "./Loader";

function mustCaption(job: JobSummary): string {
  const s = mustStats(job.requirements);
  if (job.requirements.length === 0) return "Anforderungen noch nicht extrahiert";
  if (s.total === 0) return "Keine Muss-Anforderungen";
  if (s.pending === s.total) return `${s.total} Muss-Anforderungen, noch nicht bewertet`;
  const partial = s.partial > 0 ? ` · ${s.partial} teilweise` : "";
  return `${s.met} von ${s.total} Muss erfüllt${partial}`;
}

function workplace(job: JobSummary): string {
  if (job.home_office === true) return "Home-Office";
  if (job.home_office === false) return "Vor Ort";
  return "Arbeitsort offen";
}

export function JobCard({ job, index = 0, live = false }: { job: JobSummary; index?: number; live?: boolean }) {
  const { toggleSaved } = useApp();
  const matched = job.status === "matched" && job.match_score !== null;
  const good = matched && (job.match_score ?? 0) >= GOOD_MATCH;

  return (
    <article
      className={`card${good ? " card--good" : ""}${matched ? "" : " card--pending"}${live ? " card--live" : ""}`}
      style={{ ["--i" as string]: Math.min(index, 8) }}
    >
      <div className="card__head">
        <p className="score">
          {matched && (
            <>
              <span className="score__value">{formatScore(job.match_score)}</span>
              <span className="score__unit">%</span>
            </>
          )}
          <span className="score__label">
            {live ? (
              <>
                <Loader tone="signal" /> wird geprüft
              </>
            ) : matched ? "Match" : "Noch nicht abgeglichen"}
          </span>
        </p>
        <div className="card__flags">
          {isNew(job) && <span className="flag-new">Neu</span>}
          <button
            className={`icon-btn save-btn${job.saved ? " is-on" : ""}`}
            aria-pressed={job.saved}
            aria-label={job.saved ? `${job.titel} nicht mehr merken` : `${job.titel} merken`}
            onClick={() => void toggleSaved(job.id, !job.saved)}
          >
            <Bookmark size={18} strokeWidth={1.75} />
          </button>
        </div>
      </div>

      <h3 className="card__title">
        <Link to={`/stelle/${encodeURIComponent(job.id)}`} className="card__link">{job.titel}</Link>
      </h3>
      <p className="card__meta">
        {job.unternehmen} · {job.ort}
      </p>

      <div className="card__reqs">
        <Boxes requirements={job.requirements} />
        <p className="card__caption">{mustCaption(job)}</p>
      </div>

      <div className="card__foot">
        <span>
          {workplace(job)} · {relativeDay(job.datum)}
        </span>
        <ArrowRight className="card__arrow" size={18} strokeWidth={1.75} aria-hidden="true" />
      </div>
    </article>
  );
}

export function JobCardSkeleton() {
  return (
    <div className="card card--skeleton" aria-hidden="true">
      <span className="sk sk--score" />
      <span className="sk sk--title" />
      <span className="sk sk--meta" />
      <span className="sk sk--boxes" />
      <span className="sk sk--foot" />
    </div>
  );
}
