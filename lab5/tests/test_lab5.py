"""Sprawdzenia oddawanego kodu i zapisanego modelu.

Uruchomienie (z katalogu lab5/): python -m pytest -q
Wymaga wcześniejszego uruchomienia: src.select_model, src.train, src.evaluate.
"""
from __future__ import annotations

import ast
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from src.data import DATA_DIR, LAB_DIR, InvalidImageError, load_image, load_split, read_split, verify_data
from src.model import make_pipeline
from src.predict import DEFAULT_MODEL, load_model, predict_digit

RESULTS = LAB_DIR / "results"


# --- dane -----------------------------------------------------------------

def test_data_matches_manifest_and_splits_are_disjoint():
    report = verify_data()
    assert report["ok"], report["problems"]
    assert report["images_checked"] == 1000
    assert {s: c["rows"] for s, c in report["counts"].items()} == \
        {"train": 600, "validation": 200, "test": 200}


def test_load_image_rejects_wrong_size_and_mode(tmp_path):
    Image.new("L", (16, 16)).save(tmp_path / "big.png")
    Image.new("RGB", (8, 8)).save(tmp_path / "rgb.png")
    with pytest.raises(InvalidImageError):
        load_image(tmp_path / "big.png")
    with pytest.raises(InvalidImageError):
        load_image(tmp_path / "rgb.png")
    with pytest.raises(FileNotFoundError):
        load_image(tmp_path / "missing.png")


# --- brak przecieku zbioru testowego -------------------------------------

def _string_constants(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


@pytest.mark.parametrize("script", ["select_model.py", "predict.py", "analyze_validation.py"])
def test_selection_and_training_code_never_names_test_split(script):
    consts = _string_constants(LAB_DIR / "src" / script)
    assert "test" not in consts and "test.csv" not in consts


def test_train_refuses_test_split():
    from src.train import check_training_splits
    with pytest.raises(SystemExit):
        check_training_splits(["train", "test"])
    check_training_splits(["train", "validation"])  # dozwolone


def test_config_frozen_before_test_evaluation_and_unchanged():
    freeze = json.loads((RESULTS / "freeze.json").read_text())
    metrics = json.loads((RESULTS / "test_metrics.json").read_text())
    config_hash = hashlib.sha256((LAB_DIR / "config.json").read_bytes()).hexdigest()
    assert config_hash == freeze["config_sha256"]
    assert freeze["frozen_utc"] < metrics["evaluated_utc"]
    config = json.loads((LAB_DIR / "config.json").read_text())
    assert "test" not in config["final_training_data"]


# --- zapisany model ------------------------------------------------------

def test_saved_model_matches_metadata():
    meta = json.loads((LAB_DIR / "models" / "metadata.json").read_text())
    assert hashlib.sha256(DEFAULT_MODEL.read_bytes()).hexdigest() == meta["model_sha256"]
    assert meta["classes"] == list(range(10))


def test_loaded_model_equals_freshly_trained_model():
    """Model z dysku daje te same przewidywania co model uczony od nowa z config.json."""
    config = json.loads((LAB_DIR / "config.json").read_text())
    parts = [load_split(s) for s in config["final_training_data"]]
    X = np.concatenate([p[1] for p in parts]); y = np.concatenate([p[2] for p in parts])
    fresh = make_pipeline(config["model"], config["params"], config["random_state"]).fit(X, y)
    _, X_va, _ = load_split("validation")
    saved = load_model(str(DEFAULT_MODEL))
    assert np.array_equal(saved.predict(X_va), fresh.predict(X_va))
    assert np.allclose(saved.decision_function(X_va), fresh.decision_function(X_va))


# --- użycie bez etykiety -------------------------------------------------

def test_predict_cli_works_on_lone_png_without_labels(tmp_path):
    """Kopiuje jeden obraz do pustego katalogu i wywołuje predict.py jako osobny proces."""
    row = read_split("validation")[0]
    lone = tmp_path / "unknown.png"
    shutil.copy(DATA_DIR / row["image_path"], lone)
    out = subprocess.run([sys.executable, "-m", "src.predict", str(lone)], cwd=LAB_DIR,
                         capture_output=True, text=True, check=True)
    assert out.stdout.strip() in {str(d) for d in range(10)}
    assert int(out.stdout.strip()) == predict_digit(lone)


def test_predict_cli_reports_invalid_image(tmp_path):
    Image.new("L", (28, 28)).save(tmp_path / "mnist_like.png")
    out = subprocess.run([sys.executable, "-m", "src.predict", str(tmp_path / "mnist_like.png")],
                         cwd=LAB_DIR, capture_output=True, text=True)
    assert out.returncode == 2 and "8x8" in out.stderr


# --- przewidywania i ocena ----------------------------------------------

def test_test_predictions_complete_and_consistent_with_saved_model():
    with open(RESULTS / "test_predictions.csv", newline="", encoding="utf-8") as f:
        preds = list(csv.DictReader(f))
    rows = read_split("test")
    assert len(preds) == 200
    assert [p["image_id"] for p in preds] == [r["image_id"] for r in rows]
    assert len({p["image_id"] for p in preds}) == 200
    model = load_model(str(DEFAULT_MODEL))
    X = np.stack([load_image(DATA_DIR / r["image_path"]) for r in rows])
    assert [int(p["predicted"]) for p in preds] == [int(v) for v in model.predict(X)]


def test_metrics_agree_with_predictions_file():
    with open(RESULTS / "test_predictions.csv", newline="", encoding="utf-8") as f:
        preds = list(csv.DictReader(f))
    m = json.loads((RESULTS / "test_metrics.json").read_text())
    correct = sum(p["predicted"] == p["label"] for p in preds)
    assert m["correct"] == correct and m["errors"] == 200 - correct
    assert np.array(m["confusion_matrix"]).sum() == 200
    assert len(m["misclassified"]) == m["errors"]
    for f in ("confusion_matrix.png", "errors.png"):
        assert (RESULTS / f).stat().st_size > 0


def test_model_beats_trivial_baseline_by_wide_margin():
    m = json.loads((RESULTS / "test_metrics.json").read_text())
    sel = json.loads((RESULTS / "selection_report.json").read_text())
    assert m["accuracy"] > sel["baselines"]["dummy_most_frequent"]["validation_accuracy"] + 0.5
