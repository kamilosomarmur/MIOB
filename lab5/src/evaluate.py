"""Końcowa, jednorazowa ocena zapisanego modelu na zbiorze testowym.

- odmawia działania, jeśli config.json zmienił się po zamrożeniu (results/freeze.json),
- wczytuje model z dysku (models/model.joblib) - nie uczy niczego,
- przewiduje na podstawie samych obrazów; etykiety służą wyłącznie do porównania,
- zapisuje przewidywania, metryki, macierz pomyłek i galerię błędów.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import confusion_matrix

from .data import DATA_DIR, LAB_DIR, load_image, read_split
from .predict import DEFAULT_MODEL, load_model

RESULTS_DIR = LAB_DIR / "results"
SPLIT = "test"


def wilson_interval(k: int, n: int, z: float = 1.96):
    """95% przedział ufności dla trafności (k trafień na n)."""
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return centre - half, centre + half


def check_freeze():
    freeze = json.loads((RESULTS_DIR / "freeze.json").read_text(encoding="utf-8"))
    actual = hashlib.sha256((LAB_DIR / "config.json").read_bytes()).hexdigest()
    if actual != freeze["config_sha256"]:
        raise SystemExit("config.json zmienił się po zamrożeniu - ocena na teście wstrzymana.")
    meta = json.loads((LAB_DIR / "models" / "metadata.json").read_text(encoding="utf-8"))
    if meta["config_sha256"] != actual:
        raise SystemExit("Zapisany model nie pochodzi z zamrożonej konfiguracji - uruchom src.train.")
    if hashlib.sha256(DEFAULT_MODEL.read_bytes()).hexdigest() != meta["model_sha256"]:
        raise SystemExit("models/model.joblib różni się od zapisanego w metadata.json.")
    return freeze, meta


def plot_confusion(cm: np.ndarray, path):
    fig, ax = plt.subplots(figsize=(6.2, 5.4), dpi=150)
    ax.imshow(cm, cmap="Blues", vmin=0, vmax=cm.max())
    for i in range(10):
        for j in range(10):
            if cm[i, j]:
                light = cm[i, j] > cm.max() * 0.55
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=9,
                        color="white" if light else "#1f2328",
                        fontweight="bold" if i != j else "normal")
            if i != j and cm[i, j]:
                ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False,
                                           edgecolor="#b3261e", linewidth=1.6))
    ax.set_xticks(range(10)); ax.set_yticks(range(10))
    ax.set_xlabel("Przewidziana cyfra"); ax.set_ylabel("Prawdziwa cyfra")
    ax.set_title(f"Macierz pomyłek - zbiór testowy (n={cm.sum()})\n"
                 "czerwona ramka = pomyłka", fontsize=10)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_errors(errors: list[dict], train_examples: dict, path):
    """Każdy błąd: obraz testowy + typowy (średni) obraz klasy prawdziwej i przewidzianej."""
    n = max(len(errors), 1)
    fig, axes = plt.subplots(n, 3, figsize=(5.4, 1.9 * n), dpi=150, squeeze=False)
    for row, e in zip(axes, errors):
        panels = [(e["image"], f"{e['image_id'][-6:]}\nprawda {e['label']} → model {e['predicted']}"),
                  (train_examples[e["label"]], f"średnia klasy {e['label']}\n(uczenie)"),
                  (train_examples[e["predicted"]], f"średnia klasy {e['predicted']}\n(uczenie)")]
        for ax, (img, title) in zip(row, panels):
            ax.imshow(img, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
            ax.set_title(title, fontsize=7.5); ax.set_xticks([]); ax.set_yticks([])
    if not errors:
        for ax in axes[0]:
            ax.axis("off")
        axes[0][1].set_title("Brak błędów")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def main():
    freeze, meta = check_freeze()
    model = load_model(str(DEFAULT_MODEL))
    rows = read_split(SPLIT)

    images = np.stack([load_image(DATA_DIR / r["image_path"]) for r in rows])
    pred = model.predict(images).astype(int)
    scores = model.decision_function(images)  # ovr: większa wartość = silniejszy głos
    labels = np.array([r["label"] for r in rows])

    RESULTS_DIR.mkdir(exist_ok=True)
    with open(RESULTS_DIR / "test_predictions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image_id", "image_path", "predicted", "label", "correct"])
        for r, p in zip(rows, pred):
            w.writerow([r["image_id"], r["image_path"], p, r["label"], int(p == r["label"])])

    n = len(rows)
    correct = int((pred == labels).sum())
    cm = confusion_matrix(labels, pred, labels=list(range(10)))
    pairs = Counter((int(t), int(p)) for t, p in zip(labels, pred) if t != p)
    lo, hi = wilson_interval(correct, n)

    errors = []
    for i in np.where(pred != labels)[0]:
        order = np.argsort(scores[i])[::-1]
        errors.append({
            "image_id": rows[i]["image_id"], "image_path": rows[i]["image_path"],
            "label": int(labels[i]), "predicted": int(pred[i]),
            "second_choice": int(order[1]),
            "true_label_rank": int(np.where(order == labels[i])[0][0]) + 1,
            "margin_top1_top2": float(scores[i][order[0]] - scores[i][order[1]]),
            "image": images[i],
        })
    errors.sort(key=lambda e: (e["label"], e["predicted"]))

    selection = json.loads((RESULTS_DIR / "selection_report.json").read_text(encoding="utf-8"))
    chosen_val = selection["best_per_model"][meta["model"]]["validation_accuracy"]
    criterion = json.loads((LAB_DIR / "config.json").read_text(encoding="utf-8"))["acceptance_criterion"]

    metrics = {
        "evaluated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config_frozen_utc": freeze["frozen_utc"],
        "model": meta["model"], "params": meta["params"],
        "n_test": n, "correct": correct, "errors": n - correct,
        "accuracy": correct / n, "accuracy_95ci_wilson": [lo, hi],
        "validation_accuracy_same_setting_trained_on_train": chosen_val,
        "per_class": {str(d): {"n": int(cm[d].sum()), "correct": int(cm[d, d]),
                               "recall": float(cm[d, d] / cm[d].sum()),
                               "predicted_as_this": int(cm[:, d].sum()),
                               "precision": float(cm[d, d] / cm[:, d].sum()) if cm[:, d].sum() else None}
                      for d in range(10)},
        "most_confused_pairs": [{"true": t, "predicted": p, "count": c}
                                for (t, p), c in pairs.most_common()],
        "confusion_matrix": cm.tolist(),
        "acceptance_criterion": criterion,
        "meets_criterion": correct / n >= criterion["min_test_accuracy"],
        "misclassified": [{k: v for k, v in e.items() if k != "image"} for e in errors],
    }
    (RESULTS_DIR / "test_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    class_means = _train_means()
    plot_confusion(cm, RESULTS_DIR / "confusion_matrix.png")
    plot_errors(errors, class_means, RESULTS_DIR / "errors.png")

    print(f"Zbiór testowy: {correct}/{n} poprawnie, {n - correct} błędów, "
          f"trafność {correct / n:.3f} (95% CI {lo:.3f}-{hi:.3f})")
    print(f"Dla porównania walidacja (to samo ustawienie, uczone na train): {chosen_val:.3f}")
    print("Najczęściej mylone (prawda -> model):",
          ", ".join(f"{t}->{p} ×{c}" for (t, p), c in pairs.most_common(5)) or "brak")
    print("Recall per klasa:", " ".join(f"{d}:{cm[d, d]}/{cm[d].sum()}" for d in range(10)))
    print(f"Kryterium (≥ {criterion['min_test_accuracy']:.2f}): "
          f"{'SPEŁNIONE' if metrics['meets_criterion'] else 'NIESPEŁNIONE'}")
    print("Zapisano: results/test_predictions.csv, test_metrics.json, confusion_matrix.png, errors.png")


def _train_means():
    """Średni obraz każdej cyfry w zbiorze uczącym - tylko do ilustracji błędów."""
    from .data import load_split
    _, X, y = load_split("train")
    return {d: X[y == d].mean(axis=0) for d in range(10)}


if __name__ == "__main__":
    main()
