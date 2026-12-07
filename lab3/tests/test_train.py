"""Etap 3: uczenie bez wycieku walidacji, zapis plików, zachowanie na oczywistych przykładach."""
import tempfile
import unittest
from pathlib import Path

from src.data import load_train, load_validation
from src.train import MODEL_FILE, VECTORIZER_FILE, build_vectorizer, train


class TestTraining(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        train(cls.dir)  # osobny folder, nie nadpisuje models/
        import joblib
        cls.vectorizer = joblib.load(cls.dir / VECTORIZER_FILE)
        cls.model = joblib.load(cls.dir / MODEL_FILE)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_artifacts_saved(self):
        self.assertTrue((self.dir / VECTORIZER_FILE).is_file())
        self.assertTrue((self.dir / MODEL_FILE).is_file())

    def test_vocabulary_comes_only_from_train(self):
        reference = build_vectorizer().fit([r["text"] for r in load_train()])
        self.assertEqual(self.vectorizer.vocabulary_, reference.vocabulary_)

    def test_validation_only_words_not_in_vocabulary(self):
        analyze = self.vectorizer.build_analyzer()
        train_tokens = {t for r in load_train() for t in analyze(r["text"])}
        val_only = {t for r in load_validation() for t in analyze(r["text"])} - train_tokens
        self.assertTrue(val_only, "brak słów występujących tylko w walidacji - test nic nie sprawdza")
        leaked = val_only & set(self.vectorizer.vocabulary_)
        self.assertFalse(leaked, f"słowa z walidacji w słowniku: {sorted(leaked)[:10]}")

    def test_obvious_spam_is_spam(self):
        X = self.vectorizer.transform(["FREE money!!! Click here to win a cash prize, "
                                       "limited offer, order now http://win.example.com"])
        self.assertEqual(self.model.predict(X)[0], "spam")

    def test_typical_list_message_is_ham(self):
        ham_text = next(r["text"] for r in load_train() if r["label"] == "ham")
        self.assertEqual(self.model.predict(self.vectorizer.transform([ham_text]))[0], "ham")
