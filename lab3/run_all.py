"""Cały przebieg: dane -> uczenie -> przewidywanie -> miary. Uruchamiać z folderu lab3/."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.evaluate import METRICS_PATH, evaluate  # noqa: E402
from src.predict import predict_validation  # noqa: E402
from src.train import MODELS_DIR, train  # noqa: E402

if __name__ == "__main__":
    print("[1/3] Uczenie (train.csv) ...")
    print(json.dumps(train(), indent=2))
    print(f"      model i wektoryzator -> {MODELS_DIR}")
    print("[2/3] Przewidywanie (validation.csv) ...")
    print(f"      -> {predict_validation()}")
    print("[3/3] Miary ...")
    m = evaluate()
    for k in ("accuracy", "precision_spam", "recall_spam", "f1_spam"):
        print(f"      {k:15s} {m[k]:.3f}")
    print(f"      macierz pomyłek: {m['confusion_matrix']}")
    print(f"      -> {METRICS_PATH}")
