"""Uczy model końcowy według zamrożonego config.json i zapisuje go na dysk.

Nie czyta zbioru testowego.
"""
from __future__ import annotations

import hashlib
import json
import platform
from datetime import datetime, timezone

import joblib
import numpy as np
import PIL
import sklearn

from .data import LAB_DIR, load_split
from .model import make_pipeline

MODEL_DIR = LAB_DIR / "models"
MODEL_PATH = MODEL_DIR / "model.joblib"
METADATA_PATH = MODEL_DIR / "metadata.json"


FORBIDDEN_SPLITS = {"test"}


def check_training_splits(splits):
    """Zbiór testowy nie może być użyty do uczenia."""
    if FORBIDDEN_SPLITS & set(splits):
        raise SystemExit("Zbiór testowy nie może być użyty do uczenia.")


def main():
    config_path = LAB_DIR / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    splits = config["final_training_data"]
    check_training_splits(splits)

    parts = [load_split(s) for s in splits]
    X = np.concatenate([p[1] for p in parts])
    y = np.concatenate([p[2] for p in parts])

    pipe = make_pipeline(config["model"], config["params"], config["random_state"]).fit(X, y)
    train_acc = float((pipe.predict(X) == y).mean())

    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(pipe, MODEL_PATH)

    metadata = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": config["model"],
        "params": config["params"],
        "preprocessing": config["preprocessing"],
        "classes": [int(c) for c in pipe.classes_],
        "input": "PNG 8x8, tryb L (jeden kanał szarości), 0 = tło, 255 = znak",
        "trained_on": {s: len(p[0]) for s, p in zip(splits, parts)},
        "training_accuracy": train_acc,
        "n_support_vectors": int(pipe.named_steps["clf"].n_support_.sum())
        if config["model"] == "svm_rbf" else None,
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "model_sha256": hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest(),
        "environment": {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                        "numpy": np.__version__, "pillow": PIL.__version__,
                        "joblib": joblib.__version__},
        "load_note": "Model wczytuj tą samą wersją scikit-learn (pickle/joblib nie gwarantuje zgodności między wersjami).",
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Model zapisany: {MODEL_PATH.relative_to(LAB_DIR)}")
    print(f"Uczono na: {metadata['trained_on']}, trafność na danych uczących: {train_acc:.3f}")
    if metadata["n_support_vectors"] is not None:
        print(f"Wektory nośne: {metadata['n_support_vectors']} z {len(y)}")


if __name__ == "__main__":
    main()
