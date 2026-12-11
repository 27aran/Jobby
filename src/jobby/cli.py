import time

from jobby.config import settings
from jobby.matching.check import check_requirement
from jobby.matching.extraction import extract_requirements
from jobby.matching.score import compute_score
from jobby.models import Job
from jobby.rag.store import reset_collection, load_profile_chunks, index_chunks, count_chunks
from jobby.sources.arbeitsagentur import search, fetch_details
from jobby.storage.db import (
    init_db,
    save_job,
    job_exists,
    get_jobs_by_status,
    exist_requirements,
    save_requirements, get_requirements, update_requirement, update_job, _connect,
    backup_db, reset_match_results,
)


def fetch_new_jobs(query, location, seit, umkreis = 25) -> None:
    init_db()
    alr_exists_count, saved_count = 0, 0
    jobs = search(query, location, umkreis = umkreis, published_since = seit)
    found_count = len(jobs)
    for job in jobs:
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
    print(f"Found {found_count} jobs, {alr_exists_count} of them already existed, {saved_count} of them are new")

def match_new_jobs():
    jobs = get_jobs_by_status("new")
    job_count = 0

    for job in jobs:
        try:
            if not exist_requirements(job.ref_nr):
                reqs = extract_requirements(job.beschreibung)
                save_requirements(job.ref_nr, reqs)

            reqs = get_requirements(job.ref_nr)

            new_reqs = []
            for req in reqs:
                try:
                    new_req = check_requirement(req)
                    update_requirement(new_req)
                    new_reqs.append(new_req)
                except Exception as e:
                    print(e, req.id)

            #Score computing and updating the job
            score = compute_score(new_reqs)
            update_job(job.ref_nr, "matched", score)
            print(job.titel, score)
            job_count += 1
        except Exception as e:
            print(e, "Oops")

    print(f"{job_count} Jobs gemacht, {len(jobs) - job_count} Fehler")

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
    answer = input("This deletes all match results. Continue? [y/N] ").strip().lower()
    if answer not in {"y", "yes", "j", "ja"}:
        print("Abgebrochen, nichts wurde geändert.")
        return

    # 3. Backup
    backup_path = backup_db()
    print(f"Backup erstellt: {backup_path}")

    # 4. Reset match results (jobs and requirements stay)
    result = reset_match_results()

    # 5. Rebuild the vector index from the new CV
    reset_collection()
    index_chunks(chunks)
    indexed = count_chunks()
    if indexed != len(chunks):
        print(f"Warnung: {len(chunks)} Chunks erzeugt, aber {indexed} in Qdrant")

    # 6. Summary
    print(f"Chunks indexiert:       {indexed}")
    print(f"Requirements reset:     {result.requirements_reset}")
    print(f"Jobs reset:             {result.jobs_reset}")
    print("Jetzt match_new_jobs() ausführen, um die Jobs gegen den neuen Lebenslauf zu matchen.")