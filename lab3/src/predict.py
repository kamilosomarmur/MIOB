"""Etap 4a: przewidywanie z zapisanego modelu (bez uczenia).

Użycie:
  python -m src.predict                 -> results/predictions.csv dla validation.csv
  python -m src.predict --text "..."    -> etykieta dla pojedynczej wiadomości
"""
import argparse
import csv
from pathlib import Path

import joblib

from src.data import ROOT, load_validation
from src.train import MODEL_FILE, MODELS_DIR, VECTORIZER_FILE

RESULTS_DIR = ROOT / "results"
PREDICTIONS_PATH = RESULTS_DIR / "predictions.csv"


def load_artifacts(models_dir: Path = MODELS_DIR):
    models_dir = Path(models_dir)
    for name in (VECTORIZER_FILE, MODEL_FILE):
        if not (models_dir / name).exists():
            raise FileNotFoundError(f"Brak {models_dir / name} - najpierw uruchom: python run_all.py")
    return joblib.load(models_dir / VECTORIZER_FILE), joblib.load(models_dir / MODEL_FILE)


def predict_texts(texts, vectorizer, model) -> list[str]:
    return [str(p) for p in model.predict(vectorizer.transform(texts))]


def predict_validation(models_dir: Path = MODELS_DIR, out_path: Path = PREDICTIONS_PATH) -> Path:
    vectorizer, model = load_artifacts(models_dir)
    rows = load_validation()
    preds = predict_texts([r["text"] for r in rows], vectorizer, model)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["message_id", "label", "predicted"])
        for r, p in zip(rows, preds):
            w.writerow([r["message_id"], r["label"], p])
    return out_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", help="treść pojedynczej wiadomości do sklasyfikowania")
    args = ap.parse_args()
    if args.text is not None:
        v, m = load_artifacts()
        print(predict_texts([args.text], v, m)[0])
    else:
        print(f"Zapisano {predict_validation()}")
