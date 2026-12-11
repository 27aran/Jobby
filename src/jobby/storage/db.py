import datetime
import sqlite3

import json
from pathlib import Path

from jobby.config import settings
from jobby.models import StoredRequirement, Job, ResetResult

def _connect():
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)  # data/ anlegen, falls er fehlt
    conn = sqlite3.connect(settings.db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = _connect()

    conn.execute(
        """CREATE TABLE IF NOT EXISTS Jobs (
            id TEXT PRIMARY KEY,
            titel TEXT,
            unternehmen TEXT,
            ort TEXT,
            plz TEXT,
            datum TEXT,
            beschreibung TEXT,
            url TEXT,
            home_office INTEGER,
            status TEXT NOT NULL DEFAULT 'new',
            gefunden_am TEXT DEFAULT CURRENT_DATE,
            match_score REAL
        )"""
    )

    conn.execute(
        """CREATE TABLE IF NOT EXISTS requirements (
            id INTEGER PRIMARY KEY,
            job_id TEXT NOT NULL,
            text TEXT NOT NULL,
            category TEXT NOT NULL CHECK (category IN ('technical', 'experience', 'education', 'language', 'soft_skill')),
            importance TEXT NOT NULL CHECK (importance IN ('must', 'nice_to_have')),
            satisfied INTEGER CHECK (satisfied IN (0, 1, 2)),
            llm_reason TEXT,
            evidence_chunks TEXT,
            FOREIGN KEY (job_id) REFERENCES Jobs(id)
        )"""
    )

    conn.commit()
    conn.close()

def save_job(job):
    conn = _connect()

    datum = job.datum
    datum = datum.strftime("%Y-%m-%d")

    if job.home_office is True:
        home_office = 1
    elif job.home_office is False:
        home_office = 0
    else:
        home_office = None

    conn.execute("INSERT INTO Jobs (id, titel, unternehmen, ort, plz, datum, beschreibung, url, home_office) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING", (job.ref_nr, job.titel, job.unternehmen, job.ort, job.plz, datum, job.beschreibung, job.url, home_office))
    conn.commit()
    conn.close()

def job_exists(ref_nr) -> bool:
    conn = _connect()

    job_id = conn.execute("SELECT id FROM Jobs WHERE id = ?", (ref_nr,)).fetchone()

    conn.close()
    return job_id is not None

def save_requirements(job_id, requirements):
    conn = _connect()
    requirements_list =[]

    for requirement in requirements:
        requirements_list.append((job_id, requirement.text, requirement.category, requirement.importance))

    conn.executemany("""
    INSERT INTO requirements(
    job_id,
    text,
    category,
    importance
    ) Values (?, ?, ?, ?)""", requirements_list)
    conn.commit()
    conn.close()

def get_requirements(job_id) -> list[StoredRequirement]:
    conn = _connect()
    rows = conn.execute(
        """SELECT id, text, category, importance, satisfied, llm_reason, evidence_chunks
           FROM requirements
           WHERE job_id = ?
           ORDER BY id""",
        (job_id,),
    ).fetchall()
    conn.close()

    stored_requirements = []
    for row in rows:
        req_id, text, category, importance, satisfied, llm_reason, evidence_json = row

        evidence_chunks = json.loads(evidence_json) if evidence_json else []

        stored_requirements.append(
            StoredRequirement(
                id=req_id,
                job_id=job_id,
                text=text,
                category=category,
                importance=importance,
                satisfied=satisfied,
                llm_reason=llm_reason,
                evidence_chunks=evidence_chunks,
            )
        )
    return stored_requirements

def exist_requirements(job_id):
    conn = _connect()

    requirements_id = conn.execute("SELECT id FROM requirements WHERE job_id = ? LIMIT 1", (job_id,)).fetchone()

    conn.close()
    return requirements_id is not None

def get_jobs_by_status(status: str) -> list[Job]:
    jobs = []
    conn = _connect()
    job_rows = conn.execute(
        """
        SELECT id, titel, unternehmen, ort, plz, datum, beschreibung, url, home_office 
        FROM jobs
        WHERE status = ?
        ORDER BY id
        """, (status,),
    ).fetchall()
    conn.close()

    for row in job_rows:
        ref_nr, titel, unternehmen, ort, plz, datum, beschreibung, url, home_office = row

        datum = datetime.datetime.strptime(datum, "%Y-%m-%d").date()

        home_office_bool = home_office == 1

        job = Job(
            ref_nr=ref_nr,
            titel=titel,
            unternehmen=unternehmen,
            ort=ort,
            plz=plz,
            datum=datum,
            beschreibung=beschreibung,
            url=url,
            home_office=home_office_bool,
        )
        jobs.append(job)
    return jobs

def update_requirement(req: StoredRequirement):
    conn = _connect()
    cursor = conn.execute("UPDATE requirements SET satisfied = ?, llm_reason = ?, evidence_chunks = ? WHERE id = ?", (req.satisfied, req.llm_reason, json.dumps(req.evidence_chunks), req.id))
    if cursor.rowcount != 1:
        conn.close()
        raise ValueError(f"Requirement {req.id} nicht gefunden ({cursor.rowcount} Zeilen betroffen)")
    conn.commit()
    conn.close()

def update_job(job_id: str, status: str, score: float):
    conn = _connect()
    cursor = conn.execute("UPDATE jobs SET status = ?, match_score = ? WHERE id = ?", (status, score, job_id))
    if cursor.rowcount != 1:
        conn.close()
        raise ValueError(f"Job {job_id} nicht gefunden ({cursor.rowcount} Zeilen betroffen)")
    conn.commit()
    conn.close()

# Copies the database to data/backups/jobby_<timestamp>.db and returns the backup path
def backup_db() -> Path:
    backup_dir = settings.db_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{settings.db_path.stem}_{timestamp}.db"

    source = _connect()
    target = sqlite3.connect(backup_path)
    source.backup(target)
    target.close()
    source.close()
    return backup_path

# Deletes all match results (requirements judgments, scores, matched status), keeps jobs and requirements
def reset_match_results() -> ResetResult:
    conn = _connect()
    try:
        req_cursor = conn.execute(
            """UPDATE requirements
               SET satisfied = NULL, llm_reason = NULL, evidence_chunks = NULL
               WHERE satisfied IS NOT NULL OR llm_reason IS NOT NULL OR evidence_chunks IS NOT NULL"""
        )
        job_cursor = conn.execute(
            """UPDATE Jobs
               SET match_score = NULL,
                   status = CASE WHEN status = 'matched' THEN 'new' ELSE status END
               WHERE match_score IS NOT NULL OR status = 'matched'"""
        )

        result = ResetResult(requirements_reset=req_cursor.rowcount, jobs_reset=job_cursor.rowcount)

        remaining_matched = conn.execute("SELECT COUNT(*) FROM Jobs WHERE status = 'matched'").fetchone()[0]
        if remaining_matched != 0:
            raise RuntimeError(f"{remaining_matched} Jobs stehen nach dem Reset noch auf 'matched'")

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return result

# Sorts jobs descending by score and return jobs
def get_sorted_jobs():
    conn = _connect()
    mini_table = conn.execute("SELECT match_score, titel, unternehmen, id FROM Jobs WHERE match_score IS NOT NULL ORDER BY match_score DESC").fetchall()
    conn.close()
    return mini_table