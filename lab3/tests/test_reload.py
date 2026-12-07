"""Etap 5: model wczytany w NOWYM procesie przewiduje bez uczenia to samo, co zapisano."""
import csv
import json
import subprocess
import sys
import unittest

from src.data import ROOT
from src.predict import PREDICTIONS_PATH
from src.train import MODEL_FILE, MODELS_DIR, VECTORIZER_FILE

CHILD = """
import json
from src.data import load_validation
from src.predict import load_artifacts, predict_texts
v, m = load_artifacts()
print(json.dumps(predict_texts([r["text"] for r in load_validation()], v, m)))
"""


class TestReloadWithoutTraining(unittest.TestCase):
    def test_reloaded_model_reproduces_saved_predictions(self):
        if not PREDICTIONS_PATH.exists():
            self.skipTest("brak results/ - uruchom najpierw: python run_all.py")
        artifacts = [MODELS_DIR / VECTORIZER_FILE, MODELS_DIR / MODEL_FILE]
        mtimes = [p.stat().st_mtime_ns for p in artifacts]

        out = subprocess.run([sys.executable, "-c", CHILD], cwd=ROOT,
                             capture_output=True, text=True, check=True)
        reloaded = json.loads(out.stdout.strip().splitlines()[-1])

        with open(PREDICTIONS_PATH, encoding="utf-8", newline="") as f:
            saved = [r["predicted"] for r in csv.DictReader(f)]
        self.assertEqual(reloaded, saved)
        self.assertEqual([p.stat().st_mtime_ns for p in artifacts], mtimes,
                         "pliki modelu zmieniły się - przewidywanie nie powinno uczyć")
