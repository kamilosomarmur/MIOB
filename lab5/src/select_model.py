"""Wybór modelu i ustawień. Używa WYŁĄCZNIE zbiorów train i validation.

Procedura (ustalona przed uruchomieniem):
1. Modele bazowe (dummy, regresja logistyczna, las losowy) - tylko punkt odniesienia.
2. Kandydaci: SVM RBF (siatka C x gamma) i kNN (siatka k x wagi).
   Każde ustawienie oceniane 5-krotną stratyfikowaną walidacją krzyżową na train.
3. Reguła wyboru: najwyższa średnia trafność w CV. Remis (różnica < 0.001)
   rozstrzyga prostszy model: kNN przed SVM, mniejsze C przed większym.
4. Zwycięzca uczony na całym train i sprawdzany na validation (potwierdzenie,
   nie ponowny wybór).
5. Zapis config.json (model końcowy uczony na train+validation) oraz
   results/freeze.json z sumą kontrolną config.json - przed oceną na teście.
"""
from __future__ import annotations

import hashlib
import json
import platform
from datetime import datetime, timezone

import numpy as np
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer

from .data import LAB_DIR, load_split, verify_data
from .model import flatten_and_scale, make_pipeline

SEED = 0
CONFIG_PATH = LAB_DIR / "config.json"
RESULTS_DIR = LAB_DIR / "results"

SVM_GRID = [{"C": C, "gamma": g} for C in (1, 3, 10, 30, 100) for g in ("scale", 0.01, 0.03, 0.1)]
KNN_GRID = [{"n_neighbors": k, "weights": w} for k in (1, 3, 5, 7) for w in ("uniform", "distance")]
COMPLEXITY = {"knn": 0, "svm_rbf": 1}


def _baseline(clf):
    return Pipeline([("features", FunctionTransformer(flatten_and_scale)), ("clf", clf)])


def main():
    report_data = verify_data()
    if not report_data["ok"]:
        raise SystemExit(f"Dane niezgodne z manifestem: {report_data['problems']}")

    _, X_tr, y_tr = load_split("train")
    _, X_va, y_va = load_split("validation")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    baselines = {}
    for name, clf in [
        ("dummy_most_frequent", DummyClassifier(strategy="most_frequent")),
        ("logistic_regression", LogisticRegression(max_iter=5000)),
        ("random_forest", RandomForestClassifier(n_estimators=300, random_state=SEED)),
    ]:
        scores = cross_val_score(_baseline(clf), X_tr, y_tr, cv=cv)
        pipe = _baseline(clf).fit(X_tr, y_tr)
        baselines[name] = {"cv_mean": float(scores.mean()), "cv_std": float(scores.std()),
                           "validation_accuracy": float(accuracy_score(y_va, pipe.predict(X_va)))}

    candidates = []
    for model, grid in (("svm_rbf", SVM_GRID), ("knn", KNN_GRID)):
        for params in grid:
            scores = cross_val_score(make_pipeline(model, params, SEED), X_tr, y_tr, cv=cv)
            candidates.append({"model": model, "params": params,
                               "cv_mean": float(scores.mean()), "cv_std": float(scores.std()),
                               "cv_folds": [float(s) for s in scores]})

    def sort_key(c):
        return (-round(c["cv_mean"], 3), COMPLEXITY[c["model"]], c["params"].get("C", 0))

    candidates.sort(key=sort_key)
    best = candidates[0]
    best_per_model = {m: next(c for c in candidates if c["model"] == m) for m in COMPLEXITY}

    # Potwierdzenie na validation: najlepsze ustawienie każdego modelu
    for m, c in best_per_model.items():
        pipe = make_pipeline(c["model"], c["params"], SEED).fit(X_tr, y_tr)
        pred = pipe.predict(X_va)
        c["validation_accuracy"] = float(accuracy_score(y_va, pred))
        c["validation_errors"] = int((pred != y_va).sum())

    config = {
        "model": best["model"],
        "params": best["params"],
        "preprocessing": "obraz 8x8 -> wektor 64 wartości, podzielony przez 255 (zakres 0-1)",
        "final_training_data": ["train", "validation"],
        "random_state": SEED,
        "selection_rule": "najwyższa średnia trafność 5-krotnej CV na train; remis -> prostszy model / mniejsze C",
        "acceptance_criterion": {
            "min_test_accuracy": 0.95,
            "note": "Ustalone przed oceną na teście. Test pochodzi od innych autorów pisma "
                    "(optdigits.tes), więc spodziewany jest spadek względem walidacji."},
    }
    RESULTS_DIR.mkdir(exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    selection = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "environment": {"python": platform.python_version(), "sklearn": sklearn.__version__,
                        "numpy": np.__version__},
        "data_check": {"ok": report_data["ok"], "images_checked": report_data["images_checked"]},
        "baselines": baselines,
        "best_per_model": best_per_model,
        "chosen": {"model": best["model"], "params": best["params"]},
        "top10_candidates": candidates[:10],
        "all_candidates": candidates,
    }
    (RESULTS_DIR / "selection_report.json").write_text(
        json.dumps(selection, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    freeze = {"config_sha256": hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest(),
              "frozen_utc": selection["created_utc"],
              "note": "evaluate.py odmawia oceny na teście, jeśli config.json zmienił się po zamrożeniu."}
    (RESULTS_DIR / "freeze.json").write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")

    print("Modele bazowe (CV na train / validation):")
    for n, b in baselines.items():
        print(f"  {n:22s} CV {b['cv_mean']:.3f} ± {b['cv_std']:.3f}   val {b['validation_accuracy']:.3f}")
    print("\nNajlepsze ustawienia (5-krotna CV na train):")
    for c in candidates[:8]:
        print(f"  {c['model']:8s} {str(c['params']):40s} CV {c['cv_mean']:.4f} ± {c['cv_std']:.4f}")
    print("\nPotwierdzenie na validation:")
    for m, c in best_per_model.items():
        print(f"  {m:8s} {str(c['params']):40s} val {c['validation_accuracy']:.3f} "
              f"({c['validation_errors']} błędów / {len(y_va)})")
    print(f"\nWybrano: {best['model']} {best['params']} -> config.json (zamrożone w results/freeze.json)")


if __name__ == "__main__":
    main()
