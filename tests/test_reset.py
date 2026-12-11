import sqlite3
from dataclasses import replace
from datetime import date

import pytest

from jobby.config import settings
from jobby.models import Job, StoredRequirement
from jobby.storage import db


class _Req:
    def __init__(self, text: str, category: str, importance: str):
        self.text = text
        self.category = category
        self.importance = importance


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    # Point the db module at a fresh database in tmp_path, never at data/jobby.db
    test_settings = replace(settings, db_path=tmp_path / "test.db")
    monkeypatch.setattr(db, "settings", test_settings)
    db.init_db()

    for ref_nr in ["job-1", "job-2"]:
        db.save_job(Job(ref_nr=ref_nr, titel="AI Engineer", unternehmen="Firma", ort="Stuttgart", plz="70173", datum=date(2026, 11, 1)))

    db.save_requirements("job-1", [
        _Req("Python", "technical", "must"),
        _Req("Teamfähigkeit", "soft_skill", "nice_to_have"),
    ])
    db.save_requirements("job-2", [_Req("Docker", "technical", "must")])

    # Simulate a finished matching run for job-1 only, job-2 stays 'new'
    for req in db.get_requirements("job-1"):
        db.update_requirement(replace(req, satisfied=2, llm_reason="passt", evidence_chunks=["chunk-a"]))
    db.update_job("job-1", "matched", 100.0)

    return test_settings.db_path


def _rows(db_path, query):
    conn = sqlite3.connect(db_path)
    rows = conn.execute(query).fetchall()
    conn.close()
    return rows


def test_reset_clears_requirement_results(temp_db):
    db.reset_match_results()

    rows = _rows(temp_db, "SELECT satisfied, llm_reason, evidence_chunks FROM requirements")
    assert rows == [(None, None, None)] * 3


def test_reset_resets_jobs(temp_db):
    db.reset_match_results()

    rows = _rows(temp_db, "SELECT id, status, match_score FROM Jobs ORDER BY id")
    assert rows == [("job-1", "new", None), ("job-2", "new", None)]


def test_reset_keeps_jobs_and_requirements(temp_db):
    db.reset_match_results()

    assert _rows(temp_db, "SELECT COUNT(*) FROM Jobs") == [(2,)]
    texts = _rows(temp_db, "SELECT job_id, text, category, importance FROM requirements ORDER BY id")
    assert texts == [
        ("job-1", "Python", "technical", "must"),
        ("job-1", "Teamfähigkeit", "soft_skill", "nice_to_have"),
        ("job-2", "Docker", "technical", "must"),
    ]


def test_reset_returns_rowcounts_and_is_idempotent(temp_db):
    first = db.reset_match_results()
    assert first.requirements_reset == 2
    assert first.jobs_reset == 1

    second = db.reset_match_results()
    assert second.requirements_reset == 0
    assert second.jobs_reset == 0


def test_reset_jobs_are_picked_up_again_for_matching(temp_db):
    db.reset_match_results()

    assert [job.ref_nr for job in db.get_jobs_by_status("new")] == ["job-1", "job-2"]
    assert db.exist_requirements("job-1")


def test_backup_db_creates_copy(temp_db):
    backup_path = db.backup_db()

    assert backup_path.exists()
    assert backup_path.parent == temp_db.parent / "backups"
    assert _rows(backup_path, "SELECT COUNT(*) FROM requirements") == [(3,)]


def test_update_requirement_raises_for_unknown_id(temp_db):
    unknown = StoredRequirement(id=999, job_id="job-1", text="x", category="technical", importance="must")
    with pytest.raises(ValueError):
        db.update_requirement(unknown)


def test_update_job_raises_for_unknown_id(temp_db):
    with pytest.raises(ValueError):
        db.update_job("does-not-exist", "matched", 50.0)
