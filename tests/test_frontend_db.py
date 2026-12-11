import sqlite3
from dataclasses import replace
from datetime import date

import pytest

from jobby.config import settings
from jobby.models import Job
from jobby.storage import db


class _Req:
    def __init__(self, text: str, category: str, importance: str):
        self.text = text
        self.category = category
        self.importance = importance


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    test_settings = replace(settings, db_path=tmp_path / "test.db")
    monkeypatch.setattr(db, "settings", test_settings)
    db.init_db()
    for ref_nr in ["job-a", "job-b"]:
        db.save_job(Job(ref_nr=ref_nr, titel="AI Engineer", unternehmen="Firma", ort="Stuttgart", plz="70173", datum=date(2026, 11, 1)))
    db.save_requirements("job-a", [_Req("Python", "technical", "must"), _Req("Docker", "technical", "nice_to_have")])
    req = db.get_requirements("job-a")[0]
    db.update_requirement(replace(req, satisfied=2, llm_reason="passt"))
    db.update_job("job-a", "matched", 75.0)
    return test_settings.db_path


def test_init_db_adds_saved_column_to_old_database(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE Jobs (id TEXT PRIMARY KEY, titel TEXT, unternehmen TEXT, ort TEXT, plz TEXT, datum TEXT, "
                 "beschreibung TEXT, url TEXT, home_office INTEGER, status TEXT NOT NULL DEFAULT 'new', "
                 "gefunden_am TEXT DEFAULT CURRENT_DATE, match_score REAL)")
    conn.execute("INSERT INTO Jobs (id, titel) VALUES ('x', 'Alt')")
    conn.commit()
    conn.close()
    monkeypatch.setattr(db, "settings", replace(settings, db_path=path))

    db.init_db()
    db.init_db()  # idempotent

    assert db.get_job("x")["saved"] is False


def test_list_jobs_orders_by_score_and_summarises_requirements(temp_db):
    jobs = db.list_jobs()

    assert [j["id"] for j in jobs] == ["job-a", "job-b"]
    assert jobs[0]["match_score"] == 75.0
    assert jobs[0]["requirements"] == [
        {"category": "technical", "importance": "must", "satisfied": 2},
        {"category": "technical", "importance": "nice_to_have", "satisfied": None},
    ]
    assert jobs[1]["requirements"] == []


def test_set_saved_toggles_and_rejects_unknown_job(temp_db):
    db.set_saved("job-b", True)
    assert db.get_job("job-b")["saved"] is True
    db.set_saved("job-b", False)
    assert db.get_job("job-b")["saved"] is False

    with pytest.raises(ValueError):
        db.set_saved("does-not-exist", True)


def test_get_counts(temp_db):
    assert db.get_counts() == {
        "jobs_total": 2,
        "jobs_matched": 1,
        "jobs_unmatched": 1,
        "requirements_total": 2,
        "requirements_judged": 1,
    }
