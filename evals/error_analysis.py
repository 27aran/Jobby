from jobby.rag.retrieval import search_profile
from jobby.storage.db import _connect
from evaluate import load_labels


def load_model_results() -> dict[int, dict]:
    conn = _connect()
    rows = conn.execute(
        "SELECT id, text, satisfied, llm_reason FROM requirements WHERE satisfied IS NOT NULL"
    ).fetchall()
    conn.close()

    return {
        req_id: {"text": text, "satisfied": satisfied, "reason": reason}
        for req_id, text, satisfied, reason in rows
    }


def find_lenient_cases(labels: list[dict]) -> list[dict]:
    results = load_model_results()
    cases = []
    for label in labels:
        model = results[label["req_id"]]
        if model["satisfied"] > label["urteil"]:
            cases.append({
                "req_id": label["req_id"],
                "du": label["urteil"],
                "modell": model["satisfied"],
                "text": model["text"],
                "grund": model["reason"],
            })
    return cases

if __name__ == "__main__":
    import json

    with open("results_v2.json", encoding="utf-8") as f:
        details = json.load(f)

    flagged = [d for d in details if d["grund"].startswith("[Beleg nicht verifiziert]")]
    print(len(flagged), "von", len(details), "als nicht verifiziert markiert")

    for d in flagged:
        print(f"du: {d['du']} | v2: {d['modell']} | {d['text'][:60]}")




"""
if __name__ == "__main__":
    cases = find_lenient_cases(load_labels())
    print(f"{len(cases)} zu großzügige Urteile\n")
    for c in cases:
        print(f"[#{c['req_id']} | du: {c['du']} | Modell: {c['modell']}] {c['text']}")
        print(f"   Begründung: {c['grund']}")
        print()"""