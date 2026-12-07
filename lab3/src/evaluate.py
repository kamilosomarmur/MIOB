"""Etap 4b: miary na podstawie results/predictions.csv -> results/metrics.json."""
import csv
import json
from pathlib import Path

from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

from src.predict import PREDICTIONS_PATH, RESULTS_DIR

METRICS_PATH = RESULTS_DIR / "metrics.json"


def evaluate(pred_path: Path = PREDICTIONS_PATH, out_path: Path = METRICS_PATH) -> dict:
    with open(pred_path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    y_true = [r["label"] for r in rows]
    y_pred = [r["predicted"] for r in rows]
    (tn, fp), (fn, tp) = confusion_matrix(y_true, y_pred, labels=["ham", "spam"]).tolist()
    metrics = {
        "messages": len(rows),
        "positive_class": "spam",
        "accuracy": accuracy_score(y_true, y_pred),
        "precision_spam": precision_score(y_true, y_pred, pos_label="spam", zero_division=0),
        "recall_spam": recall_score(y_true, y_pred, pos_label="spam", zero_division=0),
        "f1_spam": f1_score(y_true, y_pred, pos_label="spam", zero_division=0),
        "confusion_matrix": {"tn_ham_as_ham": tn, "fp_ham_as_spam": fp,
                             "fn_spam_as_ham": fn, "tp_spam_as_spam": tp},
        "missed_spam_ids": [r["message_id"] for r in rows if r["label"] == "spam" and r["predicted"] == "ham"],
        "ham_flagged_as_spam_ids": [r["message_id"] for r in rows if r["label"] == "ham" and r["predicted"] == "spam"],
    }
    out_path = Path(out_path)
    out_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
