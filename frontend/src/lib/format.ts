import type { JobSummary, RequirementSummary } from "./api";

/** Score ab dem eine Stelle als „passt gut“ gilt (gewichteter Anteil belegter Anforderungen). */
export const GOOD_MATCH = 60;
/** Wie viele Tage eine gefundene Stelle als „neu“ gilt. */
export const NEW_DAYS = 3;

const DAY = 24 * 60 * 60 * 1000;

function parseDay(iso: string): Date {
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return new Date(y, m - 1, d);
}

function startOfToday(): Date {
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), now.getDate());
}

export function daysAgo(iso: string | null): number | null {
  if (!iso) return null;
  return Math.round((startOfToday().getTime() - parseDay(iso).getTime()) / DAY);
}

export function relativeDay(iso: string | null): string {
  const days = daysAgo(iso);
  if (days === null || !iso) return "";
  if (days <= 0) return "heute";
  if (days === 1) return "gestern";
  if (days < 7) return `vor ${days} Tagen`;
  if (days < 60) {
    const weeks = Math.round(days / 7);
    return weeks === 1 ? "vor 1 Woche" : `vor ${weeks} Wochen`;
  }
  return formatDate(iso);
}

export function formatDate(iso: string): string {
  return parseDay(iso).toLocaleDateString("de-DE", { day: "numeric", month: "short", year: "numeric" });
}

export function formatScore(score: number | null): string {
  if (score === null) return "–";
  return Math.round(score).toString();
}

export function formatScoreExact(score: number | null): string {
  if (score === null) return "–";
  return score.toLocaleString("de-DE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / 1024 / 1024).toLocaleString("de-DE", { maximumFractionDigits: 1 })} MB`;
}

export function isNew(job: JobSummary): boolean {
  const days = daysAgo(job.gefunden_am);
  return days !== null && days < NEW_DAYS;
}

/** Bewertbare Anforderungen (ohne Soft Skills), Muss vor Wunsch, stabile Reihenfolge. */
export function judgeable(reqs: RequirementSummary[]) {
  const must = reqs.filter((r) => r.category !== "soft_skill" && r.importance === "must");
  const nice = reqs.filter((r) => r.category !== "soft_skill" && r.importance === "nice_to_have");
  return { must, nice };
}

export function mustStats(reqs: RequirementSummary[]) {
  const { must } = judgeable(reqs);
  return {
    total: must.length,
    met: must.filter((r) => r.satisfied === 2).length,
    partial: must.filter((r) => r.satisfied === 1).length,
    pending: must.filter((r) => r.satisfied === null).length,
  };
}

export function allMustMet(job: JobSummary): boolean {
  const s = mustStats(job.requirements);
  return job.status === "matched" && s.total > 0 && s.met === s.total;
}

export function plural(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}

/**
 * PDF text extraction breaks lines where the page wrapped them. For display, join a line to the
 * previous one only when it clearly continues it: it starts lowercase or with a parenthesis.
 * Lines that start with a capital stay separate, because they may be a new category of the CV.
 */
export function reflow(text: string): string {
  const lines = text.split("\n");
  const out: string[] = [];
  for (const raw of lines) {
    const line = raw.trim();
    const prev = out[out.length - 1];
    const continues = prev !== undefined && line !== "" && prev !== "" && /^[a-zäöüß(]/.test(line);
    if (continues) out[out.length - 1] = `${prev} ${line}`;
    else out.push(line);
  }
  return out.join("\n");
}

export const CATEGORY_LABEL: Record<string, string> = {
  technical: "Technik",
  experience: "Erfahrung",
  education: "Ausbildung",
  language: "Sprache",
  soft_skill: "Soft Skill",
};

export function postingUrl(job: { id: string; url: string | null }): string {
  return job.url ?? `https://www.arbeitsagentur.de/jobsuche/jobdetail/${encodeURIComponent(job.id)}`;
}
