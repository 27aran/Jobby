import { Link } from "react-router-dom";
import { useApp } from "../lib/appState";
import { JobCard, JobCardSkeleton } from "../components/JobCard";

export function Saved() {
  const { jobs } = useApp();
  const saved = jobs?.filter((j) => j.saved) ?? null;

  return (
    <div className="saved">
      <header className="pagehead">
        <h1 className="pagehead__title">Gemerkt</h1>
        <p className="pagehead__sub">
          {saved && saved.length > 0
            ? `${saved.length} ${saved.length === 1 ? "Stelle" : "Stellen"}, sortiert nach Passung`
            : "Stellen, die du dir genauer ansehen willst"}
        </p>
      </header>
      <div className="rule rule--static"><span className="rule__fill" /></div>

      {saved === null ? (
        <div className="grid">{Array.from({ length: 3 }, (_, i) => <JobCardSkeleton key={i} />)}</div>
      ) : saved.length === 0 ? (
        <div className="empty">
          <p className="empty__title">Noch nichts gemerkt.</p>
          <p className="empty__text">
            Tippe auf das Lesezeichen einer Stelle unter <Link to="/">Für dich</Link>, um sie hier zu sammeln.
          </p>
        </div>
      ) : (
        <div className="grid">
          {saved.map((job, i) => <JobCard key={job.id} job={job} index={i} />)}
        </div>
      )}
    </div>
  );
}
