import { useState } from "react";
import type { FormEvent } from "react";
import { Search } from "lucide-react";
import type { SearchParams } from "../lib/api";
import { useApp } from "../lib/appState";

const STORAGE_KEY = "jobby.search";
const DEFAULT_SEARCH: SearchParams = { query: "AI Engineer", location: "Stuttgart", umkreis: 25, seit: 30 };

export function loadSearch(): SearchParams {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return { ...DEFAULT_SEARCH, ...JSON.parse(raw) };
  } catch {
    /* ignore broken storage */
  }
  return DEFAULT_SEARCH;
}

export function searchSummary(p: SearchParams): string {
  return `${p.query} · ${p.location} + ${p.umkreis} km`;
}

export function SearchPanel({
  open,
  initial,
  onClose,
  onSubmitted,
}: {
  open: boolean;
  initial: SearchParams;
  onClose: () => void;
  onSubmitted: (params: SearchParams) => void;
}) {
  const { startSearch, running } = useApp();
  const [params, setParams] = useState<SearchParams>(initial);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const clean = { ...params, query: params.query.trim(), location: params.location.trim() };
    if (!clean.query || !clean.location) return;
    setSubmitting(true);
    try {
      await startSearch(clean);
      localStorage.setItem(STORAGE_KEY, JSON.stringify(clean));
      onSubmitted(clean);
    } catch {
      /* the provider already shows the error */
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={`reveal${open ? " is-open" : ""}`} inert={!open}>
      <div className="reveal__inner">
        <form className="search" onSubmit={submit} onKeyDown={(e) => e.key === "Escape" && onClose()}>
          <label className="field field--grow">
            <span className="field__label">Suchbegriff</span>
            <input
              className="input"
              value={params.query}
              onChange={(e) => setParams({ ...params, query: e.target.value })}
              placeholder="z. B. AI Engineer"
              maxLength={120}
              required
            />
          </label>
          <label className="field">
            <span className="field__label">Ort</span>
            <input
              className="input"
              value={params.location}
              onChange={(e) => setParams({ ...params, location: e.target.value })}
              placeholder="z. B. Stuttgart"
              maxLength={120}
              required
            />
          </label>
          <label className="field field--narrow">
            <span className="field__label">Umkreis</span>
            <select className="input" value={params.umkreis} onChange={(e) => setParams({ ...params, umkreis: Number(e.target.value) })}>
              {[0, 10, 25, 50, 100].map((km) => (
                <option key={km} value={km}>{km === 0 ? "Nur der Ort" : `${km} km`}</option>
              ))}
            </select>
          </label>
          <label className="field field--narrow">
            <span className="field__label">Veröffentlicht</span>
            <select className="input" value={params.seit} onChange={(e) => setParams({ ...params, seit: Number(e.target.value) })}>
              {[1, 7, 14, 30, 60].map((d) => (
                <option key={d} value={d}>{d === 1 ? "seit gestern" : `letzte ${d} Tage`}</option>
              ))}
            </select>
          </label>
          <div className="search__actions">
            <button type="button" className="btn btn--quiet" onClick={onClose}>Abbrechen</button>
            <button type="submit" className="btn btn--primary" disabled={running || submitting}>
              <Search size={16} strokeWidth={1.75} aria-hidden="true" />
              Stellen suchen
            </button>
          </div>
        </form>
        <p className="search__note">
          Quelle: Jobsuche der Bundesagentur für Arbeit. Bereits gespeicherte Stellen werden übersprungen, neue Stellen danach abgeglichen.
        </p>
      </div>
    </div>
  );
}
