from dataclasses import dataclass, field
from datetime import date
from typing import Optional, Literal

NOT_SATISFIED = 0
PARTIALLY_SATISFIED = 1
SATISFIED = 2

@dataclass
class Job:
    ref_nr : str
    titel: str
    unternehmen: str
    ort: str
    plz: Optional
    datum: date
    beschreibung: Optional = None
    url: Optional = None
    home_office: bool | None = None

@dataclass
class Document:
    text: str
    source: str               # Dateiname, z. B. "lebenslauf.pdf"
    page: int | None = None   # Seitenzahl bei PDFs, sonst None

@dataclass
class Chunk:
    text: str
    source: str
    id: str
    page: int | None = None

@dataclass
class ProfileMatch:
    id: str
    score: float
    text: str
    source: str
    page: int | None = None

@dataclass
class StoredRequirement:
    id: int
    job_id: str
    text: str
    category: str
    importance: str
    satisfied: int | None = None
    llm_reason: str | None = None
    evidence_chunks: list[str] = field(default_factory=list)

@dataclass
class ResetResult:
    requirements_reset: int
    jobs_reset: int

@dataclass
class DeleteResult:
    jobs_deleted: int
    requirements_deleted: int

@dataclass
class ProgressEvent:
    phase: str                 # "search", "details", "extract", "check", "index", ...
    done: int
    total: int
    message: str = ""
    job_id: str | None = None
    satisfied: int | None = None