import time

from jobby.config import settings
from jobby.matching.check import check_requirement
from jobby.matching.extraction import extract_requirements
from jobby.matching.score import compute_score
from jobby.models import Job
from jobby.sources.arbeitsagentur import search, fetch_details
from jobby.storage.db import (
    init_db,
    save_job,
    job_exists,
    get_jobs_by_status,
    exist_requirements,
    save_requirements, get_requirements, update_requirement, update_job, _connect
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

if __name__ == "__main__":
    #fetch_new_jobs("AI Engineer", "Stuttgart", 30, 25)
    match_new_jobs()