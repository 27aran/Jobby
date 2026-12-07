import csv
from pathlib import Path

from jobby.rag.retrieval import search_profile
from jobby.storage.db import get_jobs_by_status, get_requirements, _connect

OUTPUT_FILE = Path(__file__).parent / "labeling.csv"

FIELDNAMES = [
    "req_id",
    "job_titel",
    "anforderung",
    "importance",
    "chunk_1",
    "chunk_2",
    "chunk_3",
    "mein_urteil",
    "mein_beleg",
    "notiz",
]

def build_rows() -> list[dict]:
    rows = []
    for job in get_jobs_by_status("matched"):
        for req in get_requirements(job.ref_nr):
            if req.satisfied is None:
                continue

            matches = search_profile(req.text, limit=3)
            chunk_texts = [m.text for m in matches]
            chunk_texts += [""] * (3 - len(chunk_texts))

            rows.append({
                "req_id": req.id,
                "job_titel": job.titel,
                "anforderung": req.text,
                "importance": req.importance,
                "chunk_1": chunk_texts[0],
                "chunk_2": chunk_texts[1],
                "chunk_3": chunk_texts[2],
                "mein_urteil": "",
                "mein_beleg": "",
                "notiz": "",
            })
    return rows


def export(rows: list[dict]) -> None:
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, delimiter=";")
        writer.writeheader()
        writer.writerows(rows)

if __name__ == "__main__":
    rows = build_rows()
    export(rows)
    print(f"{len(rows)} Anforderungen exportiert nach {OUTPUT_FILE}")