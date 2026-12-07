"""Definicja modelu: przekształcenie obrazu w cechy + klasyfikator.

Przekształcenie jest częścią Pipeline, więc zapisuje się razem z modelem
i przy przewidywaniu działa dokładnie tak jak przy uczeniu.
"""
from __future__ import annotations

import numpy as np
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.svm import SVC


def flatten_and_scale(X):
    """(n, 8, 8) lub (n, 64) z wartościami 0-255 -> (n, 64) z wartościami 0-1."""
    X = np.asarray(X, dtype=np.float64)
    return X.reshape(len(X), -1) / 255.0


def make_pipeline(model: str, params: dict, random_state: int = 0) -> Pipeline:
    if model == "svm_rbf":
        clf = SVC(kernel="rbf", random_state=random_state, **params)
    elif model == "knn":
        clf = KNeighborsClassifier(**params)
    else:
        raise ValueError(f"Nieznany model: {model}")
    return Pipeline([
        ("features", FunctionTransformer(flatten_and_scale)),
        ("clf", clf),
    ])
