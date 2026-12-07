"""Analiza pomyłek na zbiorze walidacyjnym (uzupełnienie oceny, NIE wybór ustawień).

Uczy model z zamrożonego config.json tylko na train i opisuje błędy na
validation. Daje więcej przykładów pomyłek niż test (gdzie błędów jest mało).
Nie zmienia config.json ani zapisanego modelu.
"""
from __future__ import annotations

import json
from collections import Counter

import numpy as np

from .data import LAB_DIR, load_split
from .evaluate import RESULTS_DIR, plot_errors
from .model import make_pipeline


def main():
    config = json.loads((LAB_DIR / "config.json").read_text(encoding="utf-8"))
    _, X_tr, y_tr = load_split("train")
    ids, X_va, y_va = load_split("validation")
    pipe = make_pipeline(config["model"], config["params"], config["random_state"]).fit(X_tr, y_tr)
    pred = pipe.predict(X_va)
    scores = pipe.decision_function(X_va)

    errors = []
    for i in np.where(pred != y_va)[0]:
        order = np.argsort(scores[i])[::-1]
        errors.append({"image_id": ids[i], "label": int(y_va[i]), "predicted": int(pred[i]),
                       "true_label_rank": int(np.where(order == y_va[i])[0][0]) + 1,
                       "image": X_va[i]})
    errors.sort(key=lambda e: (e["label"], e["predicted"]))
    pairs = Counter((e["label"], e["predicted"]) for e in errors)

    report = {"note": "Model uczony tylko na train, ustawienia z config.json; tylko do analizy błędów.",
              "n": len(y_va), "correct": int((pred == y_va).sum()), "errors": len(errors),
              "most_confused_pairs": [{"true": t, "predicted": p, "count": c}
                                      for (t, p), c in pairs.most_common()],
              "misclassified": [{k: v for k, v in e.items() if k != "image"} for e in errors]}
    (RESULTS_DIR / "validation_errors.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    means = {d: X_tr[y_tr == d].mean(axis=0) for d in range(10)}
    plot_errors(errors, means, RESULTS_DIR / "validation_errors.png")
    print(f"Walidacja: {report['correct']}/{report['n']} poprawnie, {len(errors)} błędów")
    print("Pary (prawda -> model):", ", ".join(f"{t}->{p} ×{c}" for (t, p), c in pairs.most_common()))


if __name__ == "__main__":
    main()
