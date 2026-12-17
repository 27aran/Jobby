"""HTTP API for the Jobby web frontend.

Run:  uvicorn jobby.api:app --port 8000
The frontend (frontend/, Vite) proxies /api to this server in development.
If frontend/dist exists, it is served from / as well.
"""
import datetime
import shutil
import tempfile
import threading
from contextlib import asynccontextmanager
from collections import deque
from dataclasses import dataclass, field, asdict
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from jobby.cli import apply_cv_switch, fetch_new_jobs, match_new_jobs
from jobby.config import ROOT, settings
from jobby.models import ProgressEvent
from jobby.rag.chunk import chunk_document
from jobby.rag.ingest import SUPPORTED_SUFFIXES, load_documents
from jobby.rag.store import count_chunks, get_chunks_by_ids, list_indexed_chunks, load_profile_chunks
from jobby.storage.db import get_counts, get_job, get_requirements, init_db, list_jobs, set_saved

UNVERIFIED_PREFIX = "[Beleg nicht verifiziert]"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
FRONTEND_DIST = ROOT / "frontend" / "dist"

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()  # also adds the "saved" column to older databases
    yield


app = FastAPI(title="Jobby API", lifespan=lifespan)


# ---------- Background tasks (one at a time) ----------

@dataclass
class TaskState:
    id: int
    kind: str                       # "search" | "match" | "cv"
    status: str = "running"         # "running" | "done" | "error"
    phase: str = "start"
    done: int = 0
    total: int = 0
    message: str = ""
    started_at: str = ""
    finished_at: str | None = None
    result: dict | None = None
    error: str | None = None
    seq: int = 0                    # running event number, gives the UI stable keys
    events: deque = field(default_factory=lambda: deque(maxlen=40))


_task_lock = threading.Lock()
_task: TaskState | None = None
_task_counter = 0


def _now() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def _task_to_dict(task: TaskState | None) -> dict | None:
    if task is None:
        return None
    data = asdict(task)
    data["events"] = list(task.events)
    return data


def _start_task(kind: str, work) -> dict:
    """Runs work(progress) in a thread. Refuses to start while another task is running."""
    global _task, _task_counter
    with _task_lock:
        if _task is not None and _task.status == "running":
            raise HTTPException(409, f"Es läuft bereits ein Vorgang ({_task.kind})")
        _task_counter += 1
        task = TaskState(id=_task_counter, kind=kind, started_at=_now())
        _task = task

    def log(event: ProgressEvent) -> None:
        task.seq += 1
        task.events.append({**asdict(event), "seq": task.seq})

    def progress(event: ProgressEvent) -> None:
        task.phase = event.phase
        task.message = event.message
        if event.phase == "check":
            # requirement-level progress inside one job: keep the job-level counter, log the verdict
            log(event)
            return
        task.done = event.done
        task.total = event.total
        if event.phase in {"details", "job_start", "job_done", "index"}:
            log(event)

    def run() -> None:
        try:
            task.result = work(progress)
            task.status = "done"
        except Exception as e:  # noqa: BLE001 - surfaced to the UI
            task.error = str(e) or e.__class__.__name__
            task.status = "error"
        finally:
            task.finished_at = _now()

    threading.Thread(target=run, daemon=True).start()
    return _task_to_dict(task)


def _ensure_idle() -> None:
    if _task is not None and _task.status == "running":
        raise HTTPException(409, f"Es läuft bereits ein Vorgang ({_task.kind})")


# ---------- Request bodies ----------

class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=120)
    location: str = Field(min_length=1, max_length=120)
    umkreis: int = Field(default=25, ge=0, le=200)
    seit: int = Field(default=7, ge=1, le=100)


class SavedRequest(BaseModel):
    saved: bool


# ---------- Helpers ----------

def _cv_files() -> list[dict]:
    folder = settings.profile_dir
    if not folder.exists():
        return []
    files = []
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
            stat = path.stat()
            files.append({
                "name": path.name,
                "size": stat.st_size,
                "modified": datetime.datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
            })
    return files


def _safe_count_chunks() -> int | None:
    try:
        return count_chunks()
    except Exception:  # noqa: BLE001 - index may be locked or missing
        return None


# ---------- Endpoints ----------

@app.get("/api/state")
def state() -> dict:
    return {
        "counts": get_counts(),
        "cv": {"files": _cv_files(), "chunks_indexed": _safe_count_chunks()},
        "task": _task_to_dict(_task),
    }


@app.get("/api/tasks/current")
def current_task() -> dict | None:
    return _task_to_dict(_task)


@app.get("/api/jobs")
def jobs() -> list[dict]:
    return list_jobs()


@app.get("/api/jobs/{job_id}")
def job_detail(job_id: str) -> dict:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(404, "Stelle nicht gefunden")

    reqs = get_requirements(job_id)
    all_ids = [chunk_id for req in reqs for chunk_id in req.evidence_chunks]
    try:
        chunks = get_chunks_by_ids(all_ids)
    except Exception:
        chunks = {}

    requirements = []
    for req in reqs:
        reason = req.llm_reason
        unverified = bool(reason and reason.startswith(UNVERIFIED_PREFIX))
        if unverified:
            reason = reason[len(UNVERIFIED_PREFIX):].strip()
        requirements.append({
            "id": req.id,
            "text": req.text,
            "category": req.category,
            "importance": req.importance,
            "satisfied": req.satisfied,
            "reason": reason,
            "unverified": unverified,
            "evidence": [
                {"id": cid, "text": chunks[cid].text, "source": chunks[cid].source, "page": chunks[cid].page}
                for cid in req.evidence_chunks if cid in chunks
            ],
            "evidence_missing": sum(1 for cid in req.evidence_chunks if cid not in chunks),
        })
    job["requirements"] = requirements
    return job


@app.put("/api/jobs/{job_id}/saved")
def job_saved(job_id: str, body: SavedRequest) -> dict:
    try:
        set_saved(job_id, body.saved)
    except ValueError:
        raise HTTPException(404, "Stelle nicht gefunden")
    return {"id": job_id, "saved": body.saved}


@app.get("/api/cv")
def cv() -> dict:
    try:
        indexed_ids = {chunk.id for chunk in list_indexed_chunks()}
    except Exception:  # noqa: BLE001
        indexed_ids = set()
    chunks = load_profile_chunks() if settings.profile_dir.exists() else []
    return {
        "files": _cv_files(),
        "chunks": [
            {"id": c.id, "text": c.text, "source": c.source, "page": c.page, "indexed": c.id in indexed_ids}
            for c in chunks
        ],
        "chunks_indexed": len(indexed_ids),
    }


@app.post("/api/cv")
async def upload_cv(file: UploadFile = File(...), confirm: bool = Form(False)) -> dict:
    """Replaces the active CV and starts the switch (backup, reset match results, re-index).
    Requires confirm=true because all match results are deleted."""
    _ensure_idle()
    if not confirm:
        raise HTTPException(400, "Bestätigung fehlt: Der Wechsel löscht alle Match-Ergebnisse.")

    name = Path(file.filename or "").name
    suffix = Path(name).suffix.lower()
    if not name or suffix not in SUPPORTED_SUFFIXES:
        raise HTTPException(415, "Nur PDF-, TXT- oder MD-Dateien werden unterstützt.")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Die Datei ist größer als 10 MB.")
    if not content:
        raise HTTPException(400, "Die Datei ist leer.")

    # Read and chunk the new CV in a staging folder first: nothing changes if it yields no chunks
    staging = Path(tempfile.mkdtemp(prefix="jobby_cv_"))
    try:
        (staging / name).write_bytes(content)
        try:
            chunks = [c for doc in load_documents(staging) for c in chunk_document(doc)]
        except Exception as e:  # noqa: BLE001
            raise HTTPException(422, f"Die Datei konnte nicht gelesen werden: {e}")
        if not chunks:
            raise HTTPException(422, "In der Datei wurde kein Text gefunden.")

        # Archive the old CV files, then activate the new one
        profile_dir = settings.profile_dir
        profile_dir.mkdir(parents=True, exist_ok=True)
        archive = settings.db_path.parent / "cv_archive" / datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        old_files = [p for p in profile_dir.iterdir() if p.is_file()]
        if old_files:
            archive.mkdir(parents=True, exist_ok=True)
            for path in old_files:
                shutil.move(str(path), archive / path.name)
        shutil.move(str(staging / name), profile_dir / name)
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    def work(progress) -> dict:
        result, indexed = apply_cv_switch(chunks, progress)
        return {
            "file": name,
            "chunks_indexed": indexed,
            "requirements_deleted": result.requirements_deleted,
            "jobs_deleted": result.jobs_deleted,
            "archived_to": str(archive) if old_files else None,
        }

    return _start_task("cv", work)


@app.post("/api/tasks/search")
def start_search(body: SearchRequest) -> dict:
    return _start_task(
        "search",
        lambda progress: fetch_new_jobs(body.query, body.location, body.seit, umkreis=body.umkreis, progress=progress),
    )


@app.post("/api/tasks/match")
def start_match() -> dict:
    return _start_task("match", lambda progress: match_new_jobs(progress=progress))


# ---------- Built frontend (optional) ----------

if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        candidate = FRONTEND_DIST / path
        if path and candidate.is_file() and FRONTEND_DIST in candidate.resolve().parents:
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
