from jobby.rag.retrieval import search_profile
from jobby.storage.db import _connect
from evaluate import load_labels, load_baseline


def load_model_results() -> dict[int, dict]:
    # Urteile aus der eingefrorenen Baseline, Anforderungstext aus der DB (bleibt beim CV-Wechsel erhalten)
    baseline = load_baseline()
    conn = _connect()
    rows = conn.execute("SELECT id, text FROM requirements").fetchall()
    conn.close()
    texts = dict(rows)

    return {
        req_id: {"text": texts.get(req_id, ""), "satisfied": j["satisfied"], "reason": j["llm_reason"]}
        for req_id, j in baseline.items()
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

