import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import { api, ApiError } from "./api";
import type { AppState, JobSummary, SearchParams, Task } from "./api";

export interface Notice {
  id: number;
  tone: "info" | "error";
  text: string;
}

interface AppContextValue {
  state: AppState | null;
  jobs: JobSummary[] | null;
  connectionError: string | null;
  task: Task | null;
  running: boolean;
  notices: Notice[];
  dismissNotice: (id: number) => void;
  refresh: () => Promise<void>;
  startSearch: (params: SearchParams) => Promise<void>;
  startMatch: () => Promise<void>;
  uploadCv: (file: File) => Promise<void>;
  toggleSaved: (id: string, saved: boolean) => Promise<void>;
}

const AppContext = createContext<AppContextValue | null>(null);

const POLL_RUNNING_MS = 800;
const POLL_JOBS_RUNNING_MS = 1600;
const POLL_IDLE_MS = 20000;

function describeResult(task: Task): string {
  const r = task.result ?? {};
  if (task.kind === "search") {
    const removed = Number(r.removed ?? 0);
    return `Suche fertig: ${r.found ?? 0} gefunden, ${r.saved ?? 0} neu${removed ? `, ${removed} aus früheren Suchen entfernt` : ""}`;
  }
  if (task.kind === "match") {
    const failed = Number(r.failed ?? 0);
    return `Abgleich fertig: ${r.matched ?? 0} Stellen bewertet${failed ? `, ${failed} mit Fehler` : ""}`;
  }
  return `Lebenslauf aktiv: ${r.chunks_indexed ?? 0} Abschnitte indexiert, ${r.jobs_deleted ?? 0} alte Stellen gelöscht`;
}

export function AppStateProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AppState | null>(null);
  const [jobs, setJobs] = useState<JobSummary[] | null>(null);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  const [notices, setNotices] = useState<Notice[]>([]);
  const lastTaskStatus = useRef<string | null>(null);
  const noticeId = useRef(0);

  const notify = useCallback((tone: Notice["tone"], text: string) => {
    noticeId.current += 1;
    const id = noticeId.current;
    setNotices((list) => [...list.slice(-2), { id, tone, text }]);
    window.setTimeout(() => setNotices((list) => list.filter((n) => n.id !== id)), tone === "error" ? 9000 : 6000);
  }, []);

  const dismissNotice = useCallback((id: number) => {
    setNotices((list) => list.filter((n) => n.id !== id));
  }, []);

  const loadJobs = useCallback(async () => {
    try {
      setJobs(await api.jobs());
    } catch (e) {
      setConnectionError(e instanceof ApiError ? e.message : String(e));
    }
  }, []);

  const loadState = useCallback(async () => {
    try {
      const next = await api.state();
      setState(next);
      setConnectionError(null);

      const status = next.task ? `${next.task.id}:${next.task.status}` : null;
      const previous = lastTaskStatus.current;
      lastTaskStatus.current = status;
      // A task we watched while running has just finished
      if (next.task && previous === `${next.task.id}:running` && next.task.status !== "running") {
        if (next.task.status === "done") notify("info", describeResult(next.task));
        else notify("error", `Vorgang abgebrochen: ${next.task.error ?? "unbekannter Fehler"}`);
        void loadJobs();
      }
      return next;
    } catch (e) {
      setConnectionError(e instanceof ApiError ? e.message : String(e));
      return null;
    }
  }, [loadJobs, notify]);

  const refresh = useCallback(async () => {
    await Promise.all([loadState(), loadJobs()]);
  }, [loadState, loadJobs]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const running = state?.task?.status === "running";
  const runningKind = running ? state?.task?.kind : null;

  // State polling: fast while a task runs, slow otherwise
  useEffect(() => {
    const id = window.setInterval(() => void loadState(), running ? POLL_RUNNING_MS : POLL_IDLE_MS);
    return () => window.clearInterval(id);
  }, [running, loadState]);

  // While searching or matching, refresh the job list so new cards and filled boxes appear live
  useEffect(() => {
    if (runningKind !== "match" && runningKind !== "search") return;
    const id = window.setInterval(() => void loadJobs(), POLL_JOBS_RUNNING_MS);
    return () => window.clearInterval(id);
  }, [runningKind, loadJobs]);

  const startTask = useCallback(
    async (start: () => Promise<Task>) => {
      try {
        const task = await start();
        lastTaskStatus.current = `${task.id}:running`;
        setState((s) => (s ? { ...s, task } : s));
      } catch (e) {
        notify("error", e instanceof ApiError ? e.message : String(e));
        throw e;
      }
    },
    [notify],
  );

  const startSearch = useCallback((params: SearchParams) => startTask(() => api.search(params)), [startTask]);
  const startMatch = useCallback(() => startTask(() => api.match()), [startTask]);
  const uploadCv = useCallback((file: File) => startTask(() => api.uploadCv(file)), [startTask]);

  const toggleSaved = useCallback(
    async (id: string, saved: boolean) => {
      setJobs((list) => list?.map((j) => (j.id === id ? { ...j, saved } : j)) ?? list);
      try {
        await api.setSaved(id, saved);
      } catch (e) {
        setJobs((list) => list?.map((j) => (j.id === id ? { ...j, saved: !saved } : j)) ?? list);
        notify("error", e instanceof ApiError ? e.message : String(e));
      }
    },
    [notify],
  );

  const value = useMemo<AppContextValue>(
    () => ({
      state,
      jobs,
      connectionError,
      task: state?.task ?? null,
      running,
      notices,
      dismissNotice,
      refresh,
      startSearch,
      startMatch,
      uploadCv,
      toggleSaved,
    }),
    [state, jobs, connectionError, running, notices, dismissNotice, refresh, startSearch, startMatch, uploadCv, toggleSaved],
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppStateProvider");
  return ctx;
}
