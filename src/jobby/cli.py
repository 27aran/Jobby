import time
from typing import Callable

from jobby.config import settings
from jobby.matching.check import check_requirement
from jobby.matching.extraction import extract_requirements
from jobby.matching.score import compute_score
from jobby.models import Chunk, DeleteResult, Job, ProgressEvent
from jobby.rag.store import reset_collection, load_profile_chunks, index_chunks, count_chunks
from jobby.sources.arbeitsagentur import search, fetch_details
from jobby.storage.db import (
    init_db,
    save_job,
    job_exists,
    get_jobs_by_status,
    exist_requirements,
    save_requirements, get_requirements, update_requirement, update_job, _connect,
    backup_db, delete_all_jobs, delete_jobs_not_in,
)

ProgressCallback = Callable[[ProgressEvent], None]
INDEX_BATCH_SIZE = 4


def _report(progress: ProgressCallback | None, event: ProgressEvent) -> None:
    if progress is not None:
        progress(event)


def fetch_new_jobs(query, location, seit, umkreis = 25, progress: ProgressCallback | None = None,
                   replace: bool = True) -> dict:
    """Fetches jobs for one search. With replace=True (default) the job list is replaced by this
    search: jobs from earlier searches are deleted, bookmarked jobs stay. Nothing is deleted if
    the search itself fails."""
    init_db()
    alr_exists_count, saved_count = 0, 0
    _report(progress, ProgressEvent("search", 0, 0, f"Suche „{query}“ in {location}"))
    jobs = search(query, location, umkreis = umkreis, published_since = seit)
    found_count = len(jobs)
    for i, job in enumerate(jobs, start=1):
        if not job_exists(job.ref_nr):
            try:
                updated_job = fetch_details(job)
                save_job(updated_job)
                saved_count += 1
            except Exception as e:
                print(e, job.ref_nr)
            time.sleep(1)
        else:
            alr_exists_count += 1
            print("Job already exists")
        _report(progress, ProgressEvent("details", i, found_count, job.titel, job_id=job.ref_nr))
    removed = delete_jobs_not_in([job.ref_nr for job in jobs]) if replace else DeleteResult(0, 0)
    print(f"Found {found_count} jobs, {alr_exists_count} of them already existed, {saved_count} of them are new, "
          f"{removed.jobs_deleted} from earlier searches removed")
    return {"found": found_count, "existing": alr_exists_count, "saved": saved_count, "removed": removed.jobs_deleted}

def match_new_jobs(progress: ProgressCallback | None = None) -> dict:
    jobs = get_jobs_by_status("new")
    job_count = 0

    for job_index, job in enumerate(jobs, start=1):
        try:
            _report(progress, ProgressEvent("job_start", job_index - 1, len(jobs), job.titel, job_id=job.ref_nr))
            if not exist_requirements(job.ref_nr):
                _report(progress, ProgressEvent("extract", job_index - 1, len(jobs), job.titel, job_id=job.ref_nr))
                reqs = extract_requirements(job.beschreibung)
                save_requirements(job.ref_nr, reqs)

            reqs = get_requirements(job.ref_nr)

            new_reqs = []
            for req_index, req in enumerate(reqs, start=1):
                try:
                    new_req = check_requirement(req)
                    update_requirement(new_req)
                    new_reqs.append(new_req)
                    _report(progress, ProgressEvent(
                        "check", req_index, len(reqs), new_req.text,
                        job_id=job.ref_nr, satisfied=new_req.satisfied,
                    ))
                except Exception as e:
                    print(e, req.id)

            #Score computing and updating the job
            score = compute_score(new_reqs)
            update_job(job.ref_nr, "matched", score)
            print(job.titel, score)
            job_count += 1
            _report(progress, ProgressEvent("job_done", job_index, len(jobs), job.titel, job_id=job.ref_nr))
        except Exception as e:
            print(e, "Oops")

    print(f"{job_count} Jobs gemacht, {len(jobs) - job_count} Fehler")
    return {"matched": job_count, "failed": len(jobs) - job_count}

def apply_cv_switch(chunks: list[Chunk], progress: ProgressCallback | None = None) -> tuple[DeleteResult, int]:
    """Non-interactive core of switch_cv: backup, delete all jobs, rebuild the vector index.
    A new CV belongs to a new person, so jobs, requirements, scores and bookmarks are all removed.
    The caller is responsible for asking the user for confirmation first."""
    if not chunks:
        raise ValueError("Keine Chunks zum Indexieren")

    _report(progress, ProgressEvent("backup", 0, len(chunks), "Datenbank wird gesichert"))
    backup_path = backup_db()
    print(f"Backup erstellt: {backup_path}")

    _report(progress, ProgressEvent("reset", 0, len(chunks), "Stellen werden gelöscht"))
    result = delete_all_jobs()

    reset_collection()
    for start in range(0, len(chunks), INDEX_BATCH_SIZE):
        batch = chunks[start:start + INDEX_BATCH_SIZE]
        index_chunks(batch)
        _report(progress, ProgressEvent("index", start + len(batch), len(chunks), batch[-1].text.split("\n")[0]))

    # Identical sections share one id, so compare against the unique ids
    expected = len({chunk.id for chunk in chunks})
    indexed = count_chunks()
    if indexed != expected:
        raise RuntimeError(f"{expected} Chunks erwartet, aber {indexed} in der Vektordatenbank")
    return result, indexed

def switch_cv() -> None:
    # 1. Load and chunk the new CV first, so an empty/broken profile folder stops us before anything is deleted
    chunks = load_profile_chunks()
    if not chunks:
        print(f"Keine Chunks aus {settings.profile_dir} erzeugt. Abbruch, nichts wurde geändert.")
        return

    sources = sorted({chunk.source for chunk in chunks})
    print(f"Profilordner: {settings.profile_dir}")
    for source in sources:
        print(f"  - {source}")
    print(f"{len(chunks)} Chunks werden indexiert.")

    # 2. Confirmation
    answer = input("This deletes all jobs and match results. Continue? [y/N] ").strip().lower()
    if answer not in {"y", "yes", "j", "ja"}:
        print("Abgebrochen, nichts wurde geändert.")
        return

    # 3.-5. Backup, delete all jobs, rebuild the vector index
    result, indexed = apply_cv_switch(chunks)

    # 6. Summary
    print(f"Chunks indexiert:       {indexed}")
    print(f"Jobs gelöscht:          {result.jobs_deleted}")
    print(f"Requirements gelöscht:  {result.requirements_deleted}")
    print("Jetzt mit fetch_new_jobs() eine neue Suche für diesen Lebenslauf starten.")
