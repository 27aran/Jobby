import { NavLink, Outlet, Link, useLocation } from "react-router-dom";
import { FileText, X } from "lucide-react";
import { useApp } from "../lib/appState";

export function Shell() {
  const { state, jobs, notices, dismissNotice, connectionError } = useApp();
  const savedCount = jobs?.filter((j) => j.saved).length ?? 0;
  const cvFile = state?.cv.files[0];
  const onJobPage = useLocation().pathname.startsWith("/stelle/");

  return (
    <div className="app">
      <a className="skip-link" href="#main">Zum Inhalt springen</a>
      <header className="topbar">
        <div className="topbar__inner">
          <Link to="/" className="brand" aria-label="Jobby, zur Übersicht">
            <span className="brand__mark" aria-hidden="true" />
            <span className="brand__name">Jobby</span>
          </Link>
          <nav className="nav" aria-label="Hauptnavigation">
            <NavLink to="/" end className={({ isActive }) => `nav__link${isActive || onJobPage ? " active" : ""}`}>
              Für dich
            </NavLink>
            <NavLink to="/gemerkt" className="nav__link">
              Gemerkt
              {savedCount > 0 && <span className="nav__count">{savedCount}</span>}
            </NavLink>
            <NavLink to="/dokumente" className="nav__link">Dokumente</NavLink>
          </nav>
          <Link to="/dokumente" className="cv-chip" title={cvFile ? `Aktiver Lebenslauf: ${cvFile.name}` : "Kein Lebenslauf aktiv"}>
            <span className="cv-chip__text">
              <span className="cv-chip__label">{cvFile ? "Lebenslauf" : "Kein Lebenslauf"}</span>
              {cvFile && <span className="cv-chip__name">{cvFile.name}</span>}
            </span>
            <span className="cv-chip__icon" aria-hidden="true">
              <FileText size={16} strokeWidth={1.75} />
            </span>
          </Link>
        </div>
      </header>

      {connectionError && (
        <div className="offline" role="alert">
          <div className="offline__inner">{connectionError}</div>
        </div>
      )}

      <main id="main" className="page">
        <Outlet />
      </main>

      <div className="notices" aria-live="polite">
        {notices.map((n) => (
          <div key={n.id} className={`notice notice--${n.tone}`} role={n.tone === "error" ? "alert" : "status"}>
            <span>{n.text}</span>
            <button className="icon-btn" onClick={() => dismissNotice(n.id)} aria-label="Hinweis schließen">
              <X size={16} strokeWidth={1.75} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
