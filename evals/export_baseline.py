import json
import sys
from pathlib import Path

from jobby.storage.db import _connect

BASELINE_FILE = Path(__file__).parent / "results_baseline.json"


def load_judgments() -> list[dict]:
    conn = _connect()
    rows = conn.execute(
        "SELECT id, satisfied, llm_reason FROM requirements WHERE satisfied IS NOT NULL ORDER BY id"
    ).fetchall()
    conn.close()
    return [
        {"id": req_id, "satisfied": satisfied, "llm_reason": llm_reason}
        for req_id, satisfied, llm_reason in rows
    ]


def export(judgments: list[dict]) -> None:
    with open(BASELINE_FILE, "w", encoding="utf-8") as f:
        json.dump(judgments, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    force = "--force" in sys.argv

    if BASELINE_FILE.exists() and not force:
        print(f"{BASELINE_FILE} existiert bereits. Nicht überschrieben (mit --force erzwingen).")
        sys.exit(1)

    judgments = load_judgments()
    if not judgments:
        print("Keine Modellurteile in der Datenbank gefunden. Nichts exportiert.")
        sys.exit(1)

    export(judgments)
    print(f"{len(judgments)} Modellurteile exportiert nach {BASELINE_FILE}")
