import csv
import json
from pathlib import Path

from sklearn.metrics import cohen_kappa_score, accuracy_score, confusion_matrix
LABELS_FILE = Path(__file__).parent / "labels.csv"
BASELINE_FILE = Path(__file__).parent / "results_baseline.json"


def load_baseline() -> dict[int, dict]:
    with open(BASELINE_FILE, encoding="utf-8") as f:
        judgments = json.load(f)
    return {j["id"]: j for j in judgments}


def load_labels() -> list[dict]:
    labels = []
    with open(LABELS_FILE, newline="", encoding="utf-8-sig") as csvfile:
        reader = csv.DictReader(csvfile, delimiter=";")
        for row in reader:
            if not row["mein_urteil"].strip():
                continue
            labels.append({
                "req_id": int(row["req_id"]),
                "urteil": int(row["mein_urteil"]),
                "beleg": row["mein_beleg"].strip().lower(),
            })
    return labels

def create_true_pred_lists(labels: list[dict]) -> tuple[list, list]:
    y_true = []
    y_pred = []
    baseline = load_baseline()
    for label in labels:
        y_true.append(label["urteil"])
        y_pred.append(baseline[label["req_id"]]["satisfied"])
    return y_true, y_pred

def compute_metrics(y_true, y_pred):
    y_true_bin = [v > 0 for v in y_true]
    y_pred_bin = [v > 0 for v in y_pred]

    metrics = {
        "accuracy": accuracy_score(y_true, y_pred),
        "accuracy_binary": accuracy_score(y_true_bin, y_pred_bin),
        "cohen_kappa": cohen_kappa_score(y_true, y_pred),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1, 2]),
    }
    return metrics

if __name__ == "__main__":
    labels = load_labels()
    y_true, y_pred = create_true_pred_lists(labels)
    metrics = compute_metrics(y_true, y_pred)
    print(metrics)