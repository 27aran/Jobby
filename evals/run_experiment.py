import json
import time
from pathlib import Path

from evaluate import compute_metrics, create_true_pred_lists, load_labels
from jobby.generation.prompting import build_confirm_prompt_v3
from jobby.matching.check import check_requirement_v2
from jobby.models import StoredRequirement
from jobby.storage.db import _connect

RESULTS_FILE = Path(__file__).parent / "results_v2.json"

VERSION = "v3"
BUILD_PROMPT = build_confirm_prompt_v3
RESULTS_FILE = Path(__file__).parent / f"results_{VERSION}.json"


def load_requirement(req_id: int) -> StoredRequirement:
    conn = _connect()
    row = conn.execute(
        "SELECT id, job_id, text, category, importance FROM requirements WHERE id = ?",
        (req_id,),
    ).fetchone()
    conn.close()
    req_id, job_id, text, category, importance = row
    return StoredRequirement(id=req_id, job_id=job_id, text=text, category=category, importance=importance)


def run_variant(labels: list[dict]) -> tuple[list[int], list[int], list[dict]]:
    y_true, y_pred, details = [], [], []
    for i, label in enumerate(labels, start=1):
        req = load_requirement(label["req_id"])
        checked = check_requirement_v2(req, build_prompt=BUILD_PROMPT)

        y_true.append(label["urteil"])
        y_pred.append(checked.satisfied)
        details.append({
            "req_id": req.id,
            "text": req.text,
            "du": label["urteil"],
            "modell": checked.satisfied,
            "grund": checked.llm_reason,
        })
        print(f"{i}/{len(labels)}  du: {label['urteil']}  v2: {checked.satisfied}  {req.text[:60]}")
    return y_true, y_pred, details


def print_comparison(baseline: dict, v2: dict) -> None:
    print(f"\n{'Metrik':<20}{'Baseline':>10}{'v2':>10}")
    for key in ["accuracy", "accuracy_binary", "cohen_kappa"]:
        print(f"{key:<20}{baseline[key]:>10.3f}{v2[key]:>10.3f}")
    print("\nKonfusionsmatrix Baseline:\n", baseline["confusion_matrix"])
    print("\nKonfusionsmatrix v2:\n", v2["confusion_matrix"])


if __name__ == "__main__":
    labels = load_labels()

    y_true_base, y_pred_base = create_true_pred_lists(labels)
    baseline = compute_metrics(y_true_base, y_pred_base)

    start = time.time()
    y_true, y_pred, details = run_variant(labels)
    duration = time.time() - start

    variant = compute_metrics(y_true, y_pred)
    print_comparison(baseline, variant)
    print(f"\nDauer {VERSION}: {duration / 60:.1f} Minuten für {len(labels)} Anforderungen")

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(details, f, ensure_ascii=False, indent=2)
    print(f"Details gespeichert in {RESULTS_FILE}")