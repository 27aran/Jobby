import { useMemo, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { Search } from "lucide-react";
import { useApp } from "../lib/appState";
import type { JobSummary, Task } from "../lib/api";
import { GOOD_MATCH, allMustMet, isNew, plural } from "../lib/format";
import { JobCard, JobCardSkeleton } from "../components/JobCard";
import { Rule, TaskLine } from "../components/TaskStatus";
import { SearchPanel, loadSearch, searchSummary } from "../components/SearchPanel";
import { Loader } from "../components/Loader";

type Filter = "all" | "must" | "remote" | "new";

const FILTERS: { id: Filter; label: string; test: (j: JobSummary) => boolean }[] = [
  { id: "all", label: "Alle", test: () => true },
  { id: "must", label: "Alle Muss erfüllt", test: allMustMet },
  { id: "remote", label: "Home-Office", test: (j) => j.home_office === true },
  { id: "new", label: "Neu", test: isNew },
];

/** The headline as two deliberate lines, so it always sets as a two-line block on wide screens. */
function headlineLines(jobs: JobSummary[], hasCv: boolean, task: Task | null): [string, string] {
  const matched = jobs.filter((j) => j.status === "matched");
  const good = matched.filter((j) => (j.match_score ?? 0) >= GOOD_MATCH).length;
  const waiting = jobs.length - matched.length;

  if (task?.status === "running" && task.kind === "match") {
    return [`Jobby prüft ${plural(waiting, "Stelle", "Stellen")}`, "gegen deinen Lebenslauf."];
  }
  if (task?.status === "running" && task.kind === "search") return ["Jobby sucht neue", "Stellen für dich."];
  if (!hasCv) return ["Lade zuerst deinen", "Lebenslauf hoch."];
  if (jobs.length === 0) return ["Noch keine Stellen.", "Starte die erste Suche."];
  if (matched.length === 0) return [plural(waiting, "Stelle wartet", "Stellen warten"), "auf den Abgleich."];
  if (good === 0) return ["Noch passt keine", "Stelle richtig gut."];
  return [good === 1 ? "1 Stelle passt gut" : `${good} Stellen passen gut`, "zu deinem Lebenslauf."];
}

function Headline({ jobs, hasCv, task }: { jobs: JobSummary[]; hasCv: boolean; task: Task | null }) {
  const [first, second] = headlineLines(jobs, hasCv, task);
  return (
    <>
      <span className="hero__line">{first}</span> <span className="hero__line">{second}</span>
    </>
  );
}

export function ForYou() {
  const { jobs, state, task, running, startMatch } = useApp();
  const [filter, setFilter] = useState<Filter>("all");
  // Dokumente sends the user here with the search open after a CV switch
  const openSearch = (useLocation().state as { openSearch?: boolean } | null)?.openSearch === true;
  const [searchOpen, setSearchOpen] = useState(openSearch);
  const [search, setSearch] = useState(loadSearch);

  const hasCv = (state?.cv.files.length ?? 0) > 0;
  const counts = state?.counts;
  const unmatched = counts?.jobs_unmatched ?? 0;

  const visible = useMemo(() => {
    const test = FILTERS.find((f) => f.id === filter)!.test;
    return (jobs ?? []).filter(test);
  }, [jobs, filter]);

  const liveJobId = task?.status === "running" && task.kind === "match" ? task.events.at(-1)?.job_id : null;

  return (
    <div className="foryou">
      <section className="hero" aria-labelledby="hero-title">
        <div className="hero__text">
          <h1 id="hero-title" className="hero__title">
            {jobs && state ? <Headline jobs={jobs} hasCv={hasCv} task={task} /> : <span className="hero__placeholder">Stellen werden geladen</span>}
          </h1>
          <p className="hero__sub">
            Gut heißt: mindestens {GOOD_MATCH} % der gewichteten Anforderungen mit einem Satz aus deinem Lebenslauf belegt.
          </p>
        </div>
        <dl className="figures">
          <div className="figure">
            <dt>{counts?.jobs_matched === 1 ? "Stelle" : "Stellen"} geprüft</dt>
            <dd>{counts ? counts.jobs_matched : "–"}</dd>
          </div>
          <div className="figure">
            <dt>{counts?.requirements_judged === 1 ? "Anforderung" : "Anforderungen"} bewertet</dt>
            <dd>{counts ? counts.requirements_judged : "–"}</dd>
          </div>
        </dl>
      </section>

      <Rule task={task} />
      <TaskLine task={task} />

      <div className="toolbar">
        <div className="tabs" role="tablist" aria-label="Stellen filtern">
          {FILTERS.map((f) => {
            const n = (jobs ?? []).filter(f.test).length;
            return (
              <button
                key={f.id}
                role="tab"
                aria-selected={filter === f.id}
                className="tab"
                onClick={() => setFilter(f.id)}
              >
                {f.label}
                <span className="tab__count">{n}</span>
              </button>
            );
          })}
        </div>
        <button
          className={`search-trigger${searchOpen ? " is-open" : ""}`}
          aria-expanded={searchOpen}
          onClick={() => setSearchOpen((o) => !o)}
        >
          <Search size={16} strokeWidth={1.75} aria-hidden="true" />
          <span>{searchSummary(search)}</span>
        </button>
      </div>

      <SearchPanel
        open={searchOpen}
        initial={search}
        onClose={() => setSearchOpen(false)}
        onSubmitted={(p) => {
          setSearch(p);
          setSearchOpen(false);
        }}
      />

      {unmatched > 0 && hasCv && !(running && task?.kind === "match") && (
        <div className="callout">
          <span>
            {plural(unmatched, "Stelle ist", "Stellen sind")} noch nicht mit deinem Lebenslauf abgeglichen.
          </span>
          <button
            className="btn btn--primary btn--sm"
            disabled={running}
            onClick={() => void startMatch().catch(() => undefined)}
          >
            Jetzt abgleichen
          </button>
        </div>
      )}

      {jobs === null ? (
        <div className="grid" aria-busy="true">
          <span className="visually-hidden">Stellen werden geladen</span>
          {Array.from({ length: 6 }, (_, i) => <JobCardSkeleton key={i} />)}
        </div>
      ) : visible.length === 0 ? (
        <div className="empty">
          {jobs.length === 0 ? (
            running && task?.kind === "search" ? (
              <>
                <Loader label="Suche läuft" />
                <p className="empty__title">Die Suche läuft. Neue Stellen erscheinen hier, sobald sie gespeichert sind.</p>
              </>
            ) : (
              <>
                <p className="empty__title">Hier erscheinen deine Stellen, sortiert nach Passung.</p>
                <p className="empty__text">
                  {hasCv ? "Suche nach einer Position und einem Ort, Jobby holt die Ausschreibungen und gleicht sie ab." : (
                    <>Zuerst brauchst du einen Lebenslauf unter <Link to="/dokumente">Dokumente</Link>.</>
                  )}
                </p>
                {hasCv && (
                  <button className="btn btn--primary" onClick={() => setSearchOpen(true)}>
                    <Search size={16} strokeWidth={1.75} aria-hidden="true" />
                    Erste Suche starten
                  </button>
                )}
              </>
            )
          ) : (
            <>
              <p className="empty__title">Keine Stelle in diesem Filter.</p>
              <button className="btn btn--quiet" onClick={() => setFilter("all")}>Alle Stellen zeigen</button>
            </>
          )}
        </div>
      ) : (
        <div className="grid">
          {visible.map((job, i) => (
            <JobCard key={job.id} job={job} index={i} live={job.id === liveJobId} />
          ))}
        </div>
      )}
    </div>
  );
}
