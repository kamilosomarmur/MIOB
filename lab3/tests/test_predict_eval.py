"""Etap 4: przewidywania dla całej walidacji i zgodność miar z przewidywaniami.

Wymaga wcześniejszego uruchomienia: python run_all.py
"""
import csv
import json
import unittest

from src.data import LABELS, load_validation
from src.evaluate import METRICS_PATH
from src.predict import PREDICTIONS_PATH


class TestPredictionsAndMetrics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not PREDICTIONS_PATH.exists() or not METRICS_PATH.exists():
            raise unittest.SkipTest("brak results/ - uruchom najpierw: python run_all.py")
        with open(PREDICTIONS_PATH, encoding="utf-8", newline="") as f:
            cls.preds = list(csv.DictReader(f))
        cls.metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    def test_one_prediction_per_validation_message(self):
        val = load_validation()
        self.assertEqual(len(self.preds), 60)
        self.assertEqual([p["message_id"] for p in self.preds], [r["message_id"] for r in val])
        self.assertEqual([p["label"] for p in self.preds], [r["label"] for r in val])

    def test_predicted_values_are_labels(self):
        for p in self.preds:
            self.assertIn(p["predicted"], LABELS)

    def test_metrics_match_independent_computation(self):
        tp = sum(p["label"] == "spam" and p["predicted"] == "spam" for p in self.preds)
        fp = sum(p["label"] == "ham" and p["predicted"] == "spam" for p in self.preds)
        fn = sum(p["label"] == "spam" and p["predicted"] == "ham" for p in self.preds)
        tn = sum(p["label"] == "ham" and p["predicted"] == "ham" for p in self.preds)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        m = self.metrics
        self.assertEqual(m["confusion_matrix"], {"tn_ham_as_ham": tn, "fp_ham_as_spam": fp,
                                                 "fn_spam_as_ham": fn, "tp_spam_as_spam": tp})
        self.assertAlmostEqual(m["accuracy"], (tp + tn) / len(self.preds))
        self.assertAlmostEqual(m["precision_spam"], precision)
        self.assertAlmostEqual(m["recall_spam"], recall)
        self.assertAlmostEqual(m["f1_spam"], f1)
