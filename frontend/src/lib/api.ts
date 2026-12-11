export type Importance = "must" | "nice_to_have";
export type Category = "technical" | "experience" | "education" | "language" | "soft_skill";
/** 0 = nicht erfüllt, 1 = teilweise, 2 = erfüllt, null = nicht bewertet */
export type Verdict = 0 | 1 | 2 | null;

export interface RequirementSummary {
  category: Category;
  importance: Importance;
  satisfied: Verdict;
}

export interface JobSummary {
  id: string;
  titel: string;
  unternehmen: string;
  ort: string;
  plz: string | null;
  datum: string;
  url: string | null;
  home_office: boolean | null;
  status: "new" | "matched";
  gefunden_am: string | null;
  match_score: number | null;
  saved: boolean;
  requirements: RequirementSummary[];
}

export interface Evidence {
  id: string;
  text: string;
  source: string;
  page: number | null;
}

export interface RequirementDetail extends RequirementSummary {
  id: number;
  text: string;
  reason: string | null;
  unverified: boolean;
  evidence: Evidence[];
  evidence_missing: number;
}

export interface JobDetail extends Omit<JobSummary, "requirements"> {
  beschreibung: string | null;
  requirements: RequirementDetail[];
}

export interface TaskEvent {
  phase: string;
  done: number;
  total: number;
  message: string;
  job_id: string | null;
  satisfied: Verdict;
  seq: number;
}

export interface Task {
  id: number;
  kind: "search" | "match" | "cv";
  status: "running" | "done" | "error";
  phase: string;
  done: number;
  total: number;
  message: string;
  started_at: string;
  finished_at: string | null;
  result: Record<string, number | string | null> | null;
  error: string | null;
  events: TaskEvent[];
}

export interface CvFile {
  name: string;
  size: number;
  modified: string;
}

export interface AppState {
  counts: {
    jobs_total: number;
    jobs_matched: number;
    jobs_unmatched: number;
    requirements_total: number;
    requirements_judged: number;
  };
  cv: { files: CvFile[]; chunks_indexed: number | null };
  task: Task | null;
}

export interface CvChunk extends Evidence {
  indexed: boolean;
}

export interface CvInfo {
  files: CvFile[];
  chunks: CvChunk[];
  chunks_indexed: number;
}

export interface SearchParams {
  query: string;
  location: string;
  umkreis: number;
  seit: number;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch {
    throw new ApiError(0, "Der Jobby-Server ist nicht erreichbar. Läuft „uvicorn jobby.api:app“?");
  }
  if (!response.ok) {
    let message = `Fehler ${response.status}`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      /* keep the status message */
    }
    throw new ApiError(response.status, message);
  }
  return response.json() as Promise<T>;
}

const json = (body: unknown): RequestInit => ({
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  state: () => request<AppState>("/api/state"),
  jobs: () => request<JobSummary[]>("/api/jobs"),
  job: (id: string) => request<JobDetail>(`/api/jobs/${encodeURIComponent(id)}`),
  setSaved: (id: string, saved: boolean) =>
    request<{ id: string; saved: boolean }>(`/api/jobs/${encodeURIComponent(id)}/saved`, {
      method: "PUT",
      ...json({ saved }),
    }),
  cv: () => request<CvInfo>("/api/cv"),
  uploadCv: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    form.append("confirm", "true");
    return request<Task>("/api/cv", { method: "POST", body: form });
  },
  search: (params: SearchParams) => request<Task>("/api/tasks/search", { method: "POST", ...json(params) }),
  match: () => request<Task>("/api/tasks/match", { method: "POST" }),
};
